# MathML — Mathematics and Model Role

## Mission

Turn the grid inputs into earthquake-only risk, cascade-adjusted risk, uncertainty ranges, and overlooked-hotspot rankings.

The model should remain interpretable. Do not train a black-box machine-learning model unless sufficient labelled data unexpectedly becomes available.

## Current runnable prototype

No model training is required. `MathML.py` implements the documented formulas, deterministic rankings, and Monte Carlo uncertainty. It reads Person 1's standardized `CalculationInput.csv` handoff automatically from the project folder.

Run the model:

```powershell
python .\MathML.py --simulations 500
```

Run the built-in checks without replacing the output:

```powershell
python .\MathML.py --self-test
```

## Work independently

Build the calculations using `CalculationInput.csv`. Person 1 can replace that file with a new dataset without changing the command or formulas.

## Step 1: validate inputs

Check:

- Every required column exists.
- Every `cell_id` is unique.
- Scores fall between `0` and `1`.
- Missing values are reported.
- `row` and `column` are accepted when supplied. For Person 1's `A01`–`J10` identifiers, missing positions are derived as zero-based row/column coordinates.

## Step 2: earthquake-only risk

For cell `i`:

```text
R_E(i) = H_E(i) * E(i) * V(i)
```

Where:

- `H_E` is earthquake hazard.
- `E` is population and facility exposure.
- `V` is building vulnerability.

One simple exposure definition is:

```text
E = 0.8 * population_exposure + 0.2 * critical_facilities
```

## Step 3: tsunami contribution

Use a screening-level conditional probability:

```text
P_T = P(tsunami impact | earthquake, coast, elevation)
```

Initial interpretable proxy:

```text
P_T = earthquake_hazard
      * coastal_connection
      * (0.5 * low_elevation + 0.5 * inverse_coast_distance)
```

Then:

```text
R_T = P_T * population_exposure * building_vulnerability
```

This estimates exposure; it is not a fluid simulation.

## Step 4: landslide contribution

```text
P_L = earthquake_hazard
      * (0.55 * slope
         + 0.30 * terrain_instability
         + 0.15 * rainfall_proxy)
```

Clamp the result to `0–1`.

Then:

```text
R_L = P_L * population_exposure
```

## Step 5: road-isolation contribution

```text
P_A = P_L
      * (0.7 * single_access_road
         + 0.3 * road_fragility_proxy)
```

If no separate road-fragility input exists, use terrain instability at road locations and document the substitution.

Then:

```text
R_A = P_A
      * (0.7 * dependent_population
         + 0.3 * critical_facilities)
```

## Step 6: combine components

Normalize `R_E`, `R_T`, `R_L`, and `R_A` separately before combining:

```text
R_C = w_E * R_E
    + w_T * R_T
    + w_L * R_L
    + w_A * R_A
```

Begin with equal weights:

```text
w_E = w_T = w_L = w_A = 0.25
```

Also test at least three alternative weight combinations. Conclusions that disappear after small weight changes must be labelled unstable.

## Step 7: find overlooked hotspots

Rank cells from highest to lowest risk:

```text
delta_rank = earthquake_only_rank - cascade_rank
```

A large positive value means the cell rose toward the top after cascading hazards were included.

Report:

- Five largest positive rank changes.
- Five highest combined-risk cells.
- Cells that are high-risk in most weighting scenarios.

## Step 8: Monte Carlo uncertainty

Run approximately `1,000` simulations.

For each uncertain input:

1. Treat the supplied score as the central estimate.
2. Construct a reasonable low and high value from `data_confidence`.
3. Sample within that range.
4. Recalculate all scores and rankings.

For each cell, report:

- Median combined risk.
- 5th percentile.
- 95th percentile.
- Mean combined rank.
- Probability of appearing in the top ten.

## Step 9: optional Pareto analysis

Only do this after the core risk analysis works.

For possible preparedness actions, compare:

- Relative cost.
- Expected risk reduction.
- Population protected.
- Benefit to isolated communities.

Do not invent exact monetary costs. Low, medium, and high relative-cost categories are acceptable if clearly labelled.

## Required output

Create `CalculatedRisks.csv` in the project folder:

```csv
cell_id,row,column,latitude,longitude,earthquake_hazard,earthquake_impact,earthquake_risk,tsunami_hazard,tsunami_impact,tsunami_risk,landslide_hazard,landslide_impact,landslide_risk,isolation_hazard,isolation_impact,isolation_risk,combined_risk,earthquake_rank,cascade_rank,delta_rank,risk_p05,risk_median,risk_p95,mean_cascade_rank,top_ten_probability,model_confidence,main_driver,summary
```

For every hazard:

```text
raw risk = relative hazard × potential impact
```

The exported risk column is normalized against the largest raw risk for that
hazard so that cells can be ranked on a common `0–1` scale. These are relative
screening scores, not calibrated event probabilities or predicted losses.

## Deliverables

- Finished risk-results CSV.
- Formula sheet.
- Weight-sensitivity table.
- Monte Carlo summary.
- List of overlooked hotspots.
- Honest limitations.
