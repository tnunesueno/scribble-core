# Scribble Core

Draw something, and a neural net running on a chip we designed guesses what it is.

Built for Georgia Tech's **Innovate ECE: Ultimate Thread Challenge** (2026-27), **Systems & Architecture** thread.

## Team
- TODO: name, name

## How it works (short version)
1. You draw with a mouse and press "guess".
2. The drawing is shrunk to a small grayscale image.
3. A small quantized CNN runs on our MAC array, a grid of multiply-accumulate units on the FPGA that work in parallel, like the AI chips in phones and data centers.
4. The guess (and how long it took) is shown on screen.

## Repo layout
| Folder | What's in it |
|---|---|
| `docs/` | Interface spec, design notes, decision log, user-guide drafts |
| `ml/` | Training, quantization, weight export, bit-exact golden model |
| `hw/` | RTL, testbenches, pin constraints, build scripts |
| `sw/cpu-baseline/` | Same net on a CPU, to measure a speed comparison |
| `data/` | Dataset download script (data itself is not committed) |
| `tests/` | Python tests (golden model vs. float model, etc.) |
| `media/` | Build photos, screenshots, demo clips |

## Status
- [ ] Interface spec agreed
- [ ] Model trained + quantized
- [ ] Golden model matches quantized model
- [ ] MAC array passes testbench
- [ ] End-to-end on board
- [ ] Measurements: guess time vs. MAC units, and vs. CPU
- [ ] Videos, user guide, summary sheet

## Credits
- Training data: Google's Quick, Draw! dataset. TODO: copy the exact attribution line from the dataset's license.

## License
MIT (see `LICENSE`).
