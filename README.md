# Scribble Core · soft CPU lab

Draw a circle, square, triangle or X. Run the same classifier with scalar
instructions and a four-lane instruction. Check predictions before comparing cycles.

## Try the desktop version

From the repository root, use Python 3.12 with Tk support.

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


## Data format

Send 784 row-major bytes (0 or 1)
over 115200 8N1 UART. Wait for one byte (0 circle, 1 square, 2 triangle,
3 cross) before sending another image. Reset after a partial frame.
Two bias-free dense layers, 784 × 32 and 32 × 4, use signed byte weights
in output-major order. Clamp hidden sums to [0,127]. Compare signed
32-bit scores with ties going to the first class. Four signed byte pairs
per dot instruction, least significant byte first. See softcore/README.md.

## Georgia Tech Systems & Architecture challenge

<details><summary>Competition brief and planned features (December 2026)</summary>

## Project brief: competition facts

Source: https://sewb.ece.gatech.edu/thread-challenge/ (checked Dec 2026; re-check for changes)

### Dates
- Registration: closed Dec 4, 2026 (we are registered)
- Final submission: March 26, 2027
- Demo Day: in person, April 2027 (date TBD)

### Project rules
- Feasible for a 2nd-year ECE student, minimal help from the Hive / Instructional Labs
- Clear connection to the chosen thread (Systems & Architecture)
- Commonly available parts
- Projects similar to course assignments are not accepted unless they add substantial new elements

### Submission
1. Thread Reflection Video (5 min): what the thread means to us, real-world relevance. No course numbers.
2. Project Demonstration Video (5 min)
3. User Guide: step-by-step instructions to recreate the project, with visuals
4. Summary Sheet (1-2 pages): problem, design approach, tools, thread connection, real-world impact

### Judging
- ECE faculty, staff, industry professionals
- Criteria: innovation, technical depth, documentation, presentation
- A structured rubric exists but is not public (TODO: ask Dr. Raju for it)
- Last year judges scored remotely from materials and videos before Demo Day
- Awards can be withheld if no entry meets the bar

### Prizes (split among team members)
- Best in Thread: $1,000
- Grand Prize: +$1,000 and a CREATE-X Golden Ticket
- Best Documentation: $500
- People's Choice: $500

### Our pitch
Draw a doodle; our FPGA neural-net accelerator guesses it live, racing a CPU.
Thread story: why companies build specialized AI chips.

### Planned standout features
- Live guessing after every stroke, with guesses/sec for CPU vs. FPGA
- Physical precision switch (8-bit vs 4-bit) showing the speed/accuracy trade-off
- Visualization of the accelerator working
- Timed game mode with a leaderboard

</details>
