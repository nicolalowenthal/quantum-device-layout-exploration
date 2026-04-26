# Quantum Device Layout Exploration

A Python project for early-stage exploration of planar superconducting-circuit layouts.

The code generates parameterized unit cells, checks basic layout constraints, computes theory-informed surrogate metrics, and ranks candidates from a sweep. The geometry is a **structured layout abstraction**: more chip-like than toy rectangles, but still intentionally lighter than realistic chip CAD or EM-ready layouts. It is meant for **layout exploration before EM or device-level simulation**, not as a full superconducting-qubit simulator.

## Scope

The repository focuses on four questions:

1. How do pad dimensions move a design in a more transmon-like direction?
2. How does resonator length set the readout-frequency scale?
3. How does coupler spacing change interaction strength and geometric margin?
4. Which layouts remain reasonable after small fabrication perturbations?
5. What changes when a promising unit cell is repeated into a small 2×2 tiled architecture?

## What the code does

- generates Xmon-like islands, a claw-style coupler, a multi-section meandered resonator, and a feedline in **µm**
- applies basic geometric checks: width, spacing, overlap, keepout
- estimates **CPW impedance** and **quarter-wave resonator frequency**
- computes a **shunt-capacitance trend**, **charging-energy proxy**, and a light **transmon-frequency proxy**
- evaluates **qubit–resonator detuning** in a lightweight circuit-QED sense
- runs parameter sweeps and perturbation tests
- builds a small **2×2 tiled scaling view** with simple row/column buses and reports routing pressure, density, spacing, and crowding indices
- exports figures, CSV tables, and a GDS/SVG for the best candidate

## What it does not do

This is **not**:

- an EM solver
- a circuit-QED package
- a Josephson-junction design flow
- a loss / participation / coherence model
- a fabrication-ready superconducting-chip flow

The outputs should be read as **layout-level comparisons**, not as device predictions.

## Design principles represented here

| Geometry change | Main effect | Design principle |
|---|---|---|
| Larger shunt pads | Higher shunt-capacitance trend, lower charging-energy trend | Transmon |
| Smaller pad gap | Higher shunt-capacitance trend | Transmon |
| Longer resonator | Lower quarter-wave resonator frequency | Readout resonator |
| Smaller coupler gap | Stronger interaction trend, lower clearance | Coupler |
| Wider CPW trace / different CPW gap | Different characteristic impedance | Microwave layout |
| Positive moderate qubit–resonator detuning | More plausible readout point | Light circuit QED |

A short note on transmons, resonators, couplers, and the circuit-QED interpretation is in `docs/qubit_design_principles.md`.

## Repository structure

- `src/` core geometry, metrics, rule checks, ranking, plotting
- `config/` sweep definitions
- `docs/` methodology and design-principle notes
- `results/` generated figures, tables, and exported layout files

## Main outputs

After a run, the repository writes the files listed below. The committed `results/` directory was generated from `config/sweep_small.yaml` and is included only as an example snapshot.


- `results/tables/design_results.csv`
- `results/tables/top_designs.csv`
- `results/tables/summary.csv`
- `results/tables/sanity_checks.csv`
- `results/figures/layout_examples.png`
- `results/figures/frequency_vs_length.png`
- `results/figures/impedance_vs_geometry.png`
- `results/figures/coupling_vs_gap.png`
- `results/figures/shunt_and_ec_vs_geometry.png`
- `results/figures/cqed_design_map.png`
- `results/figures/robustness_histogram.png`
- `results/figures/score_breakdown_top10.png`
- `results/figures/scaling_overview.png`
- `results/figures/scaling_metrics.png`
- `results/gds/best_design.gds` or `best_design.svg`

## How to read the results

The useful question is not “which layout is the true best chip?”.

The useful questions are:
- which layouts stay valid under simple design rules,
- which ones sit near 50 Ω,
- which resonator lengths land in a sensible readout band,
- which geometries look more transmon-like,
- which coupler choices are too weak or too aggressive,
- and which candidates remain stable under perturbations.

## Quick start

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python run.py
```

The default run uses `config/sweep_quick.yaml`: a very small smoke-test sweep that finishes quickly and still includes both valid and invalid candidates.

For a slightly richer local rerun, use:

```bash
python run.py --config config/sweep_small.yaml
```

The committed `results/` directory comes from the completed `sweep_small.yaml` run. For a broader inspection of the design space, use `config/sweep_full.yaml`.

## Open these first

- `docs/qubit_design_principles.md`
- `results/tables/summary.csv`
- `results/tables/sanity_checks.csv`
- `results/tables/top_designs.csv`
- `results/figures/layout_examples.png`
- `results/figures/cqed_design_map.png`



## Validation

A minimal `tests/` suite is included. It checks:
- that the quick sweep produces both valid and invalid candidates,
- that the main theory-driven monotonic trends are preserved,
- that the best candidate remains geometrically valid,
- and that larger tile spacing reduces crowding in the scaling abstraction.

Run it with:

```bash
python check_repo.py
```

## Scaling note

The 2×2 scaling block is still a simplified abstraction, but it is intended to show something more useful than pure duplication of the unit cell: a tiled architecture with shared routing resources, reduced spacing, and higher crowding pressure. This is closer to the kind of early-stage scaling questions that appear before a realistic multi-qubit chip enters a full CAD / EM workflow.
