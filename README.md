# Scribble Core

Draw a doodle and a neural net running on our own FPGA hardware guesses it live, racing a CPU running the same net.

Built for Georgia Tech's **Innovate ECE: Ultimate Thread Challenge** (2026-27), **Systems & Architecture** thread.

## Team
- TODO: name, name

## How it works (short version)
1. You draw on a <TODO: mouse / touchscreen>.
2. The drawing is shrunk to a small grayscale image.
3. A small quantized CNN runs on our custom FPGA accelerator and, in parallel, on a CPU.
4. Both guesses and their speed are shown on screen.

## Repo layout
| Folder | What's in it |
|---|---|
| `docs/` | Interface spec, design notes, decision log, user-guide drafts |
| `ml/` | Training, quantization, weight export, bit-exact golden model |
| `hw/` | RTL, testbenches, pin constraints, build scripts |
| `sw/cpu-baseline/` | Same net on a CPU, for the speed race |
| `data/` | Dataset download script (data itself is not committed) |
| `tests/` | Python tests (golden model vs. float model, etc.) |
| `media/` | Build photos, screenshots, demo clips |

## Status
- [ ] Interface spec agreed
- [ ] Model trained + quantized
- [ ] Golden model matches quantized model
- [ ] MAC array passes testbench
- [ ] End-to-end on board
- [ ] CPU baseline + speed comparison
- [ ] Videos, user guide, summary sheet

## Credits
- Training data: Google's Quick, Draw! dataset. TODO: copy the exact attribution line from the dataset's license.

## License
MIT (see `LICENSE`).

Try the [eight-file soft CPU lab](softcore/README.md) for a desktop drawing demo and RISC-V firmware builds.
