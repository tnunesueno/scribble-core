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
