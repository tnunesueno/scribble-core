# Interface spec: the contract between ml/ and hw/

Purpose: lets one person work on the model and the other on the hardware without
surprises. Change this file FIRST, then the code on both sides.

## Input image
- Size: TODO (e.g. 28x28)
- Pixel format: TODO (e.g. unsigned 8-bit, 0 = background)
- How the drawing is downscaled: TODO

## Network
| Layer | Type | Input shape | Output shape | Params |
|---|---|---|---|---|
| TODO | | | | |

## Number formats
- Weights: TODO (e.g. int8, symmetric, per-layer scale)
- Activations: TODO
- Accumulator width: TODO
- Rounding and saturation rules: TODO (golden_model.py must do exactly this)

## Weight file format
- File type: TODO (.mem / .mif / .coe)
- Order of values: TODO
- One file per layer or combined: TODO

## Output
- Number of classes: TODO
- Class list: TODO (file path)
- How the guess is reported to the display: TODO

## Soft CPU experiment (softcore/)

Independent of the proposed CNN above. Send 784 row-major bytes (0 or 1)
over 115200 8N1 UART. Wait for one byte (0 circle, 1 square, 2 triangle,
3 cross) before sending another image. Reset after a partial frame.
Two bias-free dense layers, 784 × 32 and 32 × 4, use signed byte weights
in output-major order. Clamp hidden sums to [0,127]. Compare signed
32-bit scores with ties going to the first class. Four signed byte pairs
per dot instruction, least significant byte first. See softcore/README.md.
