# Scribble Core · soft CPU lab

Draw a circle, square, triangle or X. Run the same classifier with scalar
instructions and a four-lane instruction. Check predictions before comparing cycles.

## Try the desktop version

From this directory, use Python 3.12 with Tk support.

```sh
python -m pip install numpy pyserial ziglang==0.13.0
python host.py train
python host.py draw
```

Draw a large centered shape and press Guess. Use Clear between drawings.
Training uses 800 generated shapes and tests on 200 more. Both sets come
from the same generator. Accuracy here says little about real handwriting.

## Follow one drawing through eight files

| Source | Architecture question |
|---|---|
| host.py | How do strokes become 784 bytes and a trained network become constants? |
| io.sv | How does UART expose bytes through memory-mapped registers? |
| runtime.c | How does bare-metal code poll a device and time a call? |
| memory.sv | Where do instructions, weights, input and stack live? |
| isa.sv | How are immediate fields reconstructed from instruction bits? |
| cpu.sv | How does a single-cycle datapath execute a program? |
| inference.c | How does a dense layer compile into scalar or packed operations? |
| accelerator.sv | How can four signed products be summed in one instruction? |

## Build and compare

```sh
python host.py build
python host.py build --accel
```

Each command retrains and replaces sim_build/firmware.hex. Save the first
image before building the second. The second enables custom opcode 0x0b.
The CPU supports the RV32I integer subset used here, without traps, system
instructions or misaligned accesses. Unknown primary opcodes stall.

Load all five SV files with cpu as top and firmware.hex in the simulator
working directory. Drive rx high while asserting reset for several clocks.
The default clock parameter is 50 MHz. Set HZ to your actual clock.
For a UART test send each row of host.examples(4, 3) as one 784-byte frame,
waiting for replies 0, 1, 2, 3 respectively. LED patterns are 001, 010,
100 and steady 111. Reset after a dropped byte. There is no framing recovery.

| Address | Meaning |
|---|---|
| 0x0000–0xffff | 64 KiB unified RAM, reset PC 0, stack grows down from 0x10000 |
| 0x10000 | Status bit 0 RX ready, bit 1 TX busy |
| 0x10004 | Read consumes a byte, write sends the label and sets LEDs |
| 0x10008 | Free-running cycle counter |

Compare the difference between the two counter reads around classify in
the waveform. Firmware also stores it in elapsed. The UART returns only
the prediction. After board integration run python host.py draw --port COM3
with your actual port and the model matching the loaded firmware.

## Hardware limits

This is a simulation-first prototype. The two asynchronous memory reads
can consume substantial distributed RAM. For synchronous block RAM add
fetch and load wait states. Board pin constraints, timing closure, RTL
simulation and physical tests are outstanding. No speedup is claimed.
