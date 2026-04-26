# Methodology

## Geometry model
The unit cell is a simplified planar layout built from axis-aligned rectangles. It contains two shunt pads, a Josephson-junction placeholder, a resonator trace, a coupling finger, a parallel feedline, and a keepout region.

## Rule checks
Each candidate is checked for:
- minimum feature width
- minimum spacing between different nets
- forbidden overlap between different nets
- enclosure inside the keepout window

## Theory-informed surrogate metrics
The metrics are deliberately simple and intended for comparison, not prediction:
- quarter-wave resonator frequency from `f ~ v_p / (4L)`
- CPW impedance from width, gap, and effective permittivity
- shunt-capacitance trend from pad area and pad spacing
- charging-energy proxy from the inverse capacitance trend
- light transmon-frequency proxy from a first-order approximation
- coupling and crosstalk trends from geometry
- detuning score from the relative position of qubit and resonator frequencies

## Robustness
A Monte Carlo stage applies small perturbations to geometric parameters to emulate fabrication scatter. The robustness score rewards designs that stay valid and keep reasonable rule margin under those perturbations.

## Intended use
This workflow is meant for early design-space exploration. It helps reduce a large set of layouts to a smaller set of candidates worth deeper EM, circuit-QED, or experimental follow-up.
