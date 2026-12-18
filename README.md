# Scribble Core

How does a CPU turn a drawing into a label? Follow a 28 × 28 grayscale image
through a RISC-V teaching core and compare its answer with NumPy.
The first run uses random weights. A match tests the implementation.
Recognition accuracy needs a trained model and labeled drawings.

## Run one experiment

Use Python 3.12 and Icarus Verilog (iverilog and vvp on PATH), or Verilator
5 with a C++20 compiler and make. Run from this directory.

```sh
python -m pip install numpy ziglang==0.13.0 pyserial
python host.py sim
```

The host compiles bare-metal C, initializes RAM, and computes the expected
three highest-scoring labels independently. The testbench clocks 784 bytes
into RX, reads six bytes from TX and checks all three results in order.
Seed 0 should return **286, 287, 33**. The first ID is 0x1e followed by 0x01.
A one-byte receiver would silently report class 30.

Try a different seed or disable the custom instruction.

```sh
python host.py sim --seed 1
python host.py sim --scalar
```

Compare the reported total cycles for the same seed. The scalar build
uses software multiplication and can take much longer. Totals include
serial transfer with eight clocks per bit in simulation. For inference
alone, subtract the values read from the cycle counter around classify().
Watch the two reads of 0x30008 in the waveform. Cycle counts alone do
not predict board speed because the clock frequency can also change.

## Eight files, eight ideas

| Source | Concept | What to look for |
|---|---|---|
| host.py | Hardware/software interface | Exported arrays become firmware constants and a reference prediction. |
| io.sv | Serial I/O | A shift register converts timed bits into a byte. LEDs show TX activity. |
| runtime.c | Bare-metal software | Poll ready bits, collect one frame and time inference. |
| inference.c | Data locality | Reuse two buffers and pool directly into the smaller output. |
| memory.sv | Addressing | One 192 KiB RAM holds instructions, parameters, activations and stack. |
| isa.sv | Instruction encoding | Reconstruct immediates from different instruction layouts. |
| cpu.sv | Microarchitecture | Trace register reads, execution and writeback. The SIM guard isolates the testbench. |
| accelerator.sv | Parallelism | Opcode 0x0b computes four signed byte products and sums them. |

## Use the trained CNN

Run the [CNN notebook and exporter](https://github.com/alyfarghali/scribble-core-cnn)
and pass its model.npz to both firmware and host. The eight source files
stay the same. Rebuild whenever weights change.

```sh
python host.py sim --model model.npz
python host.py draw --model model.npz
```

The simulator still uses a generated image. Draw uses Tk and the NumPy
reference. Add --port COM3 to compare with a connected board running the
same firmware. Replace COM3 with your device. Send 784 row-major bytes
scaled to 0 through 127 at 115200 8N1. Wait for three little-endian 16-bit
labels in ranked order before the next drawing. Reset after an incomplete frame.

Three padded 3 × 3 convolutions each use ReLU and 2 × 2 max pooling.
The random fixture outputs are 8 × 14 × 14, 16 × 7 × 7 and 24 × 3 × 3.
The last pool drops the unpaired row and column. Flatten channel-first,
then compute 216 → 64 → 345. Accumulate in signed 32-bit integers.
Round positive halves up when shifting and clamp hidden results to 0–127.
Compare final scores directly. Lower IDs win ties.

With --model the host derives channel counts and hidden width from the
export. The larger notebook defaults use 16, 32 and 64 channels, followed by
576 → 128 → 345. Batch normalization is folded into the weights by export.py.
If the firmware exceeds RAM, reduce hidden neurons or filters. This simulation
uses a larger address space than the original 64 KiB design. Rebuild firmware
and hardware together because the UART addresses and reply format changed.

## Inside the simulator

Run `python host.py build` to generate files without launching a simulator.
Run the testbench from sim_build/ so it finds firmware.hex, pixels.hex and
expected.hex. Compile all five SV files with SIM defined and tb as top.
Generated files stay out of Git. The linker reserves 4 KiB for the stack.

| Address | Meaning |
|---|---|
| 0x0000–0x2ffff | Unified RAM, reset PC 0, stack grows down from 0x30000 |
| 0x30000 | Status bit 0 RX valid, bit 1 TX busy |
| 0x30004 | Read consumes a byte, write starts transmission |
| 0x30008 | Free-running cycle counter |

For hardware, omit SIM and choose cpu as top. The core implements an
integer subset without traps or misaligned accesses. Its asynchronous RAM
reads may use substantial distributed memory. Adapting to synchronous
block RAM would require wait states. Board constraints, timing closure,
resource usage and physical UART operation remain unverified.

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
