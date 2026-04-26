# Qubit design principles used in this repository

This repository is not a full superconducting-qubit simulator. It is a layout-exploration tool built around a few geometry-to-function links that matter in planar superconducting circuits.

## 1. Transmon-like shunt control

A transmon is a Josephson junction shunted by a relatively large capacitance.

In planar layouts, that capacitance is strongly affected by pad geometry:
- larger pads increase the shunt-capacitance trend
- smaller pad gaps increase the shunt-capacitance trend
- higher shunt capacitance lowers the charging-energy trend
- lower charging energy moves the design in a more transmon-like direction

In this repository, that behaviour is represented with a simple capacitance trend, an `E_C` proxy, and a light transmon-frequency proxy.

## 2. Readout resonator

A planar readout resonator is often designed as a quarter-wave structure. Its frequency mainly follows its effective electrical length.

In this repository:
- longer resonator -> lower readout frequency
- shorter resonator -> higher readout frequency

This is the main idea behind `frequency_vs_length.png`.

## 3. Coupler

The coupler region sets how strongly two elements interact.

In simplified layout terms:
- smaller coupler gap -> stronger interaction trend
- larger coupler gap -> weaker interaction trend

That same change also affects geometric margin. Stronger coupling is usually obtained by pushing geometry harder, not for free.

## 4. Light circuit-QED interpretation

In circuit QED, a qubit mode and a resonator mode are coupled but detuned. A full treatment would require Hamiltonians, extracted coupling rates, dispersive shifts, loss, and calibration against a real device.

This repository does not compute those quantities.

What it does include is a lightweight layout-level interpretation:
- a transmon-frequency proxy from pad geometry
- a quarter-wave resonator frequency from resonator length
- a detuning score that rewards moderate positive resonator-above-qubit spacing

That is enough to compare candidates at an early stage without claiming device-level prediction.

## 5. How to read the key figures

### `shunt_and_ec_vs_geometry.png`
Larger pads push the layout toward higher shunt capacitance and lower charging-energy proxy.

### `frequency_vs_length.png`
Longer resonators move the readout frequency down.

### `coupling_vs_gap.png`
Smaller coupler gaps increase the coupling trend.

### `cqed_design_map.png`
Shows qubit-frequency proxy vs resonator frequency. The highlighted region marks moderate positive detuning, which is a more plausible readout operating region than near-resonance or very large detuning.
