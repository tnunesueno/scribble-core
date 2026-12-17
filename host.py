"""Drawing input, deterministic toy model and firmware build for Scribble Core."""
import argparse
from pathlib import Path
import subprocess
import sys
import numpy as np

BUILD = Path("sim_build")
NAMES = ("Circle", "Square", "Triangle", "Cross")


def stroke(image, a, b):
    points = np.linspace(a, b, 64).round().astype(int)
    for dx, dy in ((0, 0), (1, 0), (0, 1), (1, 1)):
        x, y = (points + (dx, dy)).clip(0, 27).T
        image[y, x] = 1


def examples(count, seed):
    rng = np.random.default_rng(seed)
    angle = np.linspace(0, 2*np.pi, 25)
    shapes = [np.stack([np.cos(angle), np.sin(angle)], axis=1),
              [[-1,-1],[1,-1],[1,1],[-1,1],[-1,-1]],
              [[0,-1],[1,1],[-1,1],[0,-1]],
              [[-1,-1],[1,1],[-1,1],[1,-1]]]
    images = np.zeros((count, 28, 28), dtype=np.int8)
    for i, image in enumerate(images):
        points = np.array(shapes[i % 4])*rng.uniform(8, 11, 2)
        points += rng.uniform(11.5, 14.5, 2)
        points += rng.normal(0, 0.45, points.shape)
        for j, pair in enumerate(zip(points, points[1:])):
            if i % 4 != 3 or j != 1:
                stroke(image, *pair)
    return images.reshape(count, 784)


def predict(x, w1, w2):
    hidden = (x.astype(np.int32) @ w1.T).clip(0, 127)
    return (hidden @ w2.T).argmax(axis=-1)


def train():
    x = examples(800, 1).astype(np.float32)
    target = np.eye(4, dtype=np.float32)[np.arange(len(x)) % 4]
    rng = np.random.default_rng(2)
    a = rng.normal(0, .05, (784, 32)).astype(np.float32)
    b = rng.normal(0, .15, (32, 4)).astype(np.float32)
    for _ in range(12):
        for ids in np.array_split(rng.permutation(len(x)), 25):
            h = np.maximum(x[ids] @ a, 0)
            z = h @ b
            p = np.exp(z - z.max(axis=1, keepdims=True))
            delta = (p / p.sum(axis=1, keepdims=True) - target[ids]) / len(ids)
            a -= .08 * x[ids].T @ ((delta @ b.T) * (h > 0))
            b -= .08 * h.T @ delta
    weights = [np.rint(w.T * scale).clip(-127, 127).astype(np.int8)
               for w, scale in [(a, 20), (b, 100)]]
    labels = predict(examples(200, 3), *weights)
    print("Synthetic holdout:", sum(labels == np.arange(200) % 4), "/ 200")
    BUILD.mkdir(exist_ok=True)
    np.savez(BUILD / "model.npz", w1=weights[0], w2=weights[1])
    with (BUILD / "weights.h").open("w") as out:
        for i, w in enumerate(weights, 1):
            print(f"static const signed char w{i}[] __attribute__((aligned(4))) = {{", file=out)
            for row in w:
                print(",".join(map(str, row)) + ",", file=out)
            print("};", file=out)


def build(accel):
    train()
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
        ASSERT(. < 61440, "reserve 4 KiB stack")
    }""")
    for unit in ("runtime", "inference"):
        zig("clang", "-cc1", "-triple", "riscv32-unknown-elf", "-emit-obj",
            "-O2", "-ffreestanding", "-I.", "-DACCEL" if accel else "-DSCALAR",
            f"../{unit}.c", "-o", unit+".o")
    zig("ld.lld", "-T", "link.ld", "--no-relax", "--oformat=binary",
        "runtime.o", "inference.o", "-o", "firmware.bin")
    binary = (BUILD / "firmware.bin").read_bytes()
    words = np.frombuffer(binary.ljust(65536, b"\0"), dtype="<u4")
    np.savetxt(BUILD / "firmware.hex", words, fmt="%08x")


def draw(port):
    import tkinter as tk
    import serial
    model = np.load(BUILD / "model.npz")
    board = serial.Serial(port, 115200, timeout=3) if port else None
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
        name = NAMES[predict(image.ravel(), model["w1"], model["w2"])]
        result = "Local: " + name
        if board:
            board.write(image.tobytes())
            reply = board.read(1)
            result += "   FPGA: " + (NAMES[reply[0]] if reply and reply[0]<4 else "Reset board")
        label.set(result)

    canvas.bind("<Button-1>", paint)
    canvas.bind("<B1-Motion>", paint)
    tk.Label(root, textvariable=label).pack()
    tk.Button(root, text="Guess", command=guess).pack(side="left")
    tk.Button(root, text="Clear", command=lambda: (canvas.delete("all"), image.fill(0),
                                                   label.set("Draw again"))).pack(side="right")
    root.mainloop()
    if board:
        board.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["build", "draw", "train"])
    parser.add_argument("--port")
    parser.add_argument("--accel", action="store_true")
    args = parser.parse_args()
    if args.action == "build":
        build(args.accel)
    elif args.action == "train":
        train()
    else:
        draw(args.port)
