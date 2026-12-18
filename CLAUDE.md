# Scribble Core: project context for Claude Code

## What this is
A doodle-recognition project for the Georgia Tech Innovate ECE Thread Challenge
(Systems & Architecture thread). A user draws something, presses "guess", and a
small quantized CNN running on a MAC array we designed on an FPGA says what it is.

One idea carries the project: the MAC array (many multiply-accumulate units
working in parallel), which is how real AI chips (NPUs/TPUs) work.

## Scope: keep it simple
The project is deliberately small and coherent. In scope:
- Drawing input (mouse), the CNN on our MAC array, a screen showing drawing + guess.
- Optional: one dial setting how many MAC units are active, with guess time on screen.
Out of scope (do not add or suggest unless we ask): live CPU-vs-FPGA race,
precision switch, hardware visualization screen, leaderboard/timed game mode,
guessing after every stroke.
Technical depth comes from explaining and measuring the design (MAC array design,
quantization accuracy cost, guess time vs. MAC units and vs. a CPU), not from more features.

## Team and stage
- Two students, early in the project. The repo is a skeleton: most files only
  contain a header comment describing their purpose.
- We are learning as we go. Explain hardware and ML choices briefly when making them.

## Hard constraints (from the competition rules; see docs/project-brief.md)
- Final submission due 2027-03-26. Demo Day in person, April 2027.
- Must be feasible for a 2nd-year ECE student to rebuild from our user guide,
  using commonly available parts. Prefer simple, well-documented designs over clever ones.
- Judged on innovation, technical depth, documentation, presentation.

## Architecture
- `ml/` (Python): train CNN -> quantize to fixed point -> export weights for the FPGA.
- `ml/golden_model.py`: integer-only reference that must match the hardware
  bit-for-bit (same rounding, saturation, layer order). It is the source of truth
  for hardware debugging.
- `hw/rtl/` (SystemVerilog): MAC array accelerator, controller, weight ROM,
  drawing input capture, VGA/HDMI output (drawing + guess, and guess time).
- `sw/cpu-baseline/` (C): same integer net on a CPU. Used only to measure a
  comparison for the video and summary sheet; it is not part of the live demo.
- `docs/interface-spec.md`: the contract between ml/ and hw/ (number formats,
  shapes, file formats). Any change to it must be made in that file first.

## FPGA board and toolchain
- Board: TODO
- Toolchain: TODO (Quartus or Vivado), version TODO
- Build command: TODO
- Simulation: TODO (e.g. Verilator or Icarus + cocotb)

## Conventions
- HDL: SystemVerilog, one module per file, file name = module name.
  Every module gets a testbench in `hw/tb/`.
- Python: 3.11+, dependencies in requirements.txt, tests in `tests/` with pytest.
- Never commit datasets, build outputs, or large checkpoints (see .gitignore).
- Log significant design choices in `docs/decisions.md` (date, choice, why,
  alternatives). These feed our summary sheet.
- Keep user-guide notes in `docs/user-guide/` as features are built, so the
  final guide is not written from memory.

## How to work with us
- Before large changes, propose a plan and wait for a go-ahead.
- Keep hardware and golden model in sync: if you change one, update the other
  and the interface spec in the same change.
