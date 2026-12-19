"""Build the CNN firmware and prepare a self-checking UART simulation."""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys

import numpy as np

BUILD = Path("sim_build")
SHAPES = [(8, 1, 3, 3), (16, 8, 3, 3), (24, 16, 3, 3), (64, 216), (345, 64)]


def random_model(seed):
    """A deterministic test fixture. Predictions have no semantic meaning."""
    rng = np.random.default_rng(seed)
    model = {"names": np.array([f"Test {i}" for i in range(345)])}
    for i, shape in enumerate(SHAPES):
        model[f"w{i}"] = rng.integers(-32, 33, shape, dtype=np.int8)
        model[f"b{i}"] = rng.integers(-500, 501, shape[0], dtype=np.int32)
        model[f"s{i}"] = [6, 8, 8, 8, 0][i]
    return model


def reference(model, pixels):
    """Independent integer implementation using NumPy, channels first."""
    x = pixels.astype(np.int32).reshape(1, 28, 28)
    for i in range(5):
        w, b = model[f"w{i}"], model[f"b{i}"]
        if i < 3:
            padded = np.pad(x, ((0, 0), (1, 1), (1, 1)))
            patches = np.lib.stride_tricks.sliding_window_view(padded, (3, 3), axis=(1, 2))
            x = np.einsum("cyxij,fcij->fyx", patches, w, dtype=np.int32) + b[:, None, None]
        else:
            x = w @ x.flatten() + b
        if i == 4:
            return x  # compare raw scores before rounding
        shift = int(model[f"s{i}"])
        x = ((x + (1 << shift)//2) >> shift).clip(0, 127)
        if i < 3:
            size = x.shape[1] // 2
            x = x[:, :2*size, :2*size].reshape(len(w), size, 2, size, 2).max((2, 4))


def write_engine_weights(model, lanes):
    """Pack weights for mac_engine.sv. Returns each layer's first word address."""
    words, bases = [], []
    for i in range(5):
        w = model[f"w{i}"]
        rows = w.reshape(len(w), -1)
        if rows.shape[1] > 2048 or len(rows) > 512:
            raise ValueError(f"Layer {i} exceeds the MAC engine limits")
        rows = np.pad(rows, ((0, 0), (0, -rows.shape[1] % lanes)))
        bases.append(len(words))
        # Lane 0 is the lowest byte, so it goes last in the hex number.
        words += [row[::-1].tobytes().hex() for row in rows.reshape(-1, lanes)]
    depth = 163840 // lanes
    if len(words) > depth:
        raise ValueError("Weights exceed the engine's 160 KiB")
    words += ["00"*lanes] * (depth - len(words))
    (BUILD / "weights.hex").write_text("\n".join(words) + "\n")
    return bases


def write_weights(model, mode, lanes):
    if len(model["names"]) != 345:
        raise ValueError("Expected 345 class names")
    bases = write_engine_weights(model, lanes)
    with (BUILD / "weights.h").open("w") as out:
        a, b, c, h = [len(model[f"w{i}"]) for i in range(4)]
        if min(a,b,c,h) < 1 or max(a,b) > 128:
            raise ValueError("Check channel counts (first two must be 1-128)")
        shapes = [(a,1,3,3), (b,a,3,3), (c,b,3,3), (h,c*9), (345,h)]
        sizes = dict(C1=a, C2=b, C3=c, HIDDEN=h, FLAT=c*9, MAX_CHANNELS=max(a,b),
                     BUFFER_A=max(a*196,c*9), BUFFER_B=max(b*49,h), LANES=lanes)
        for key, value in sizes.items():
            print(f"#define {key} {value}", file=out)
        for i, shape in enumerate(shapes):
            w, b, shift = model[f"w{i}"], model[f"b{i}"], int(model[f"s{i}"])
            if (w.shape != shape or w.dtype != np.int8 or b.shape != (shape[0],)
                    or b.dtype != np.int32 or not 0 <= shift <= 16):
                raise ValueError(f"Check the CNN export at layer {i}")
            print(f"#define s{i} {shift}", file=out)
            arrays = [(f"w{i}", "signed char", w), (f"b{i}", "int", b)]
            if mode == "MAC":
                print(f"#define w{i} {bases[i]}u", file=out)
                arrays = arrays[1:]
            for name, kind, array in arrays:
                print(f"static const {kind} {name}[] = {{", file=out)
                for row in array.reshape(shape[0], -1):
                    print(",".join(map(str, row)) + ",", file=out)
                print("};", file=out)


def build(mode):
    def zig(*args):
        subprocess.run([sys.executable, "-m", "ziglang", *args], cwd=BUILD, check=True)
    (BUILD / "link.ld").write_text("""
    ENTRY(_start)
    SECTIONS {
        . = 0;
        .text : { KEEP(*(.boot)) *(.text*) }
        .rodata : { *(.rodata*) *(.srodata*) }
        .data : { *(.data*) *(.sdata*) }
        .bss : { *(.bss*) *(.sbss*) }
        ASSERT(. < 192512, "reserve 4 KiB stack")
    }""")
    for unit in ("runtime", "inference"):
        zig("clang", "-cc1", "-triple", "riscv32-unknown-elf", "-emit-obj",
            "-O2", "-ffreestanding", "-I.", "-D"+mode,
            f"../{unit}.c", "-o", unit+".o")
    zig("ld.lld", "-T", "link.ld", "--no-relax", "--oformat=binary",
        "runtime.o", "inference.o", "-o", "firmware.bin")
    binary = (BUILD / "firmware.bin").read_bytes()
    words = np.frombuffer(binary.ljust(196608, b"\0"), dtype="<u4")
    np.savetxt(BUILD / "firmware.hex", words, fmt="%08x")


def top_three(model, pixels):
    return np.argsort(-reference(model, pixels), kind="stable")[:3]


def prepare(model, mode, seed, lanes):
    BUILD.mkdir(exist_ok=True)
    write_weights(model, mode, lanes)
    build(mode)
    pixels = np.random.default_rng(seed).integers(0, 128, 784, dtype=np.int8)
    labels = top_three(model, pixels)
    np.savetxt(BUILD / "pixels.hex", pixels, fmt="%02x")
    np.savetxt(BUILD / "expected.hex", labels, fmt="%04x")
    sums = (reference(model, pixels) - model["b4"]).astype(np.uint32)
    np.savetxt(BUILD / "sums.hex", sums, fmt="%08x")  # last layer before bias
    print("Expected IDs", labels, model["names"][labels])


def simulate(lanes, top="tb", mode=None):
    plus = ["+mac"] if mode == "MAC" else []
    rtl = ["cpu.sv", "isa.sv", "memory.sv", "io.sv", "accelerator.sv", "mac_engine.sv"]
    if top == "mac_tb":
        rtl = ["mac_engine.sv", "mac_engine_tb.sv"]
    if shutil.which("iverilog"):
        subprocess.run(["iverilog", "-g2012", "-DSIM", "-s", top,
                        f"-P{top}.LANES={lanes}", "-o", BUILD / "tb.vvp", *rtl], check=True)
        subprocess.run(["vvp", "tb.vvp", *plus], cwd=BUILD, check=True)
    else:
        subprocess.run(["verilator", "--binary", "--timing", "-DSIM",
                        "--top-module", top, f"-GLANES={lanes}", *rtl], check=True)
        subprocess.run([Path(f"obj_dir/V{top}").resolve(), *plus], cwd=BUILD, check=True)


def stroke(image, a, b):
    points = np.linspace(a, b, 64).round().astype(int)
    for dx, dy in ((0, 0), (1, 0), (0, 1), (1, 1)):
        x, y = (points + (dx, dy)).clip(0, 27).T
        image[y, x] = 127



def draw(model, port):
    import tkinter as tk
    import serial
    names = model["names"]
    board = serial.Serial(port, 115200, timeout=15) if port else None
    root = tk.Tk()
    root.title("Scribble Core")
    canvas = tk.Canvas(root, width=336, height=336, bg="#162039")
    canvas.pack()
    image = np.zeros((28, 28), np.int8)
    label = tk.StringVar(value="Draw a large, centered shape")
    last = None

    def paint(event):
        nonlocal last
        point = (event.x/12, event.y/12)
        if event.type == tk.EventType.ButtonPress:
            last = point
        stroke(image, last, point)
        canvas.create_line(*(v*12 for v in (*last, *point)), width=24,
                           fill="#65f1cb", capstyle=tk.ROUND)
        last = point

    def guess():
        if not image.any():
            return
        guesses = top_three(model, image)
        result = "Local guesses" + "".join(
            f"\n{rank}. {names[i]}" for rank, i in enumerate(guesses, 1))
        if board:
            board.write(image.tobytes())
            ids = np.frombuffer(board.read(6), dtype=np.uint8)
            if len(ids) == 6 and np.all(ids.view("<u2") < 345):
                result += "\nFPGA guesses" + "".join(
                    f"\n{rank}. {names[i]}" for rank, i in enumerate(ids.view("<u2"), 1))
            else:
                result += "\nReset board and try again"
        label.set(result)

    canvas.bind("<Button-1>", paint)
    canvas.bind("<B1-Motion>", paint)
    tk.Label(root, textvariable=label, justify="left").pack()
    tk.Button(root, text="Guess", command=guess).pack(side="left")
    tk.Button(root, text="Clear", command=lambda: (canvas.delete("all"), image.fill(0),
                                                   label.set("Draw again"))).pack(side="right")
    root.mainloop()
    if board:
        board.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["build", "sim", "draw", "test"])
    parser.add_argument("--model", type=Path, help="model.npz from the CNN exporter")
    parser.add_argument("--seed", type=int, default=0)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--scalar", dest="mode", action="store_const", const="SCALAR",
                      default="ACCEL", help="disable packed dot products")
    mode.add_argument("--mac", dest="mode", action="store_const", const="MAC",
                      help="use the MAC engine")
    parser.add_argument("--lanes", type=int, choices=[4, 8, 16, 32], default=16,
                        help="multipliers in the MAC engine")
    parser.add_argument("--port", help="optional UART for the drawing window")
    args = parser.parse_args()
    if args.model:
        with np.load(args.model, allow_pickle=False) as data:
            model = dict(data)
    else:
        print("Random weights for testing only")
        model = random_model(args.seed)
    if args.action == "test":
        BUILD.mkdir(exist_ok=True)
        write_engine_weights(model, args.lanes)
        simulate(args.lanes, "mac_tb")
    elif args.action == "draw":
        draw(model, args.port)
    else:
        prepare(model, args.mode, args.seed, args.lanes)
        if args.action == "sim":
            simulate(args.lanes, mode=args.mode)
