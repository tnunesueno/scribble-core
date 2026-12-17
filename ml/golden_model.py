"""Bit-exact integer reference of the network, matching the hardware.

Same rounding, saturation, accumulator width and layer order as the RTL.
Used to debug hardware layer by layer: if the FPGA disagrees with this file,
the bug is in the hardware (or this file and the spec are out of sync).
"""
