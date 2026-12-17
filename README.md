# Dual-Band Wilkinson Power Divider (1 GHz / 2 GHz)

Reproduction of M.-J. Park and B. Lee, "A Dual-Band Wilkinson Power Divider," *IEEE Microwave and Wireless Components Letters*, vol. 18, no. 2, pp. 85-87, Feb. 2008.

Each arm of a conventional Wilkinson divider gets a stub at its midpoint, so it works at two frequencies with a single 100 Ω resistor.

## What we did
- Even-odd mode analysis and design equations
- Lossless MATLAB model, cross-checked by 3-port nodal analysis
- Microstrip short-stub design on RO4003C, simulated in Ansys HFSS

## Results (HFSS, lossless materials)
| Frequency | S11 (dB) | S21 (dB) | S22 (dB) | S23 (dB) |
|---|---|---|---|---|
| 1 GHz | -19.1 | -3.08 | -26.4 | -24.0 |
| 2 GHz | -26.0 | -3.04 | -44.3 | -25.4 |

![HFSS vs MATLAB](report/figs/hfss_vs_matlab.png)

## Folders
- `matlab/`: design and validation scripts, HFSS export (CSV)
- `hfss/`: model-building script and AEDT project
- `report/`: full report

## How to run
1. In MATLAB, open the `matlab` folder and run `dual_band_wilkinson.m`, then `validate_hfss.m`.
2. In Ansys Electronics Desktop, use Tools > Run Script on `hfss/build_wilkinson_hfss.py`.

## Authors
Sri Sai Mani Venkata Reddy, IIIT Sri City