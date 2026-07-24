# Finding Overlooked Earthquake Hotspots

## Research question

> Which locations appear relatively safe in an earthquake-only model but become high-risk when earthquake-triggered tsunamis, landslides, and road isolation are included?

## One-day scope

- Study one small coastal-to-mountain area in Bali.
- Divide the study area into a shared `10 x 10` grid.
- Assign each cell a permanent ID from `A01` to `J10`.
- Score every risk component from `0` to `1`.
- Compare earthquake-only rankings with cascade-adjusted rankings.
- Present uncertainty honestly; this is a screening model, not an operational hazard forecast.

## Team roles

| File | Owner | Responsibility |
| --- | --- | --- |
| [InputML.md](InputML.md) | Input/Data | Prepare map-derived features for each grid cell. |
| [MathML.md](MathML.md) | Mathematics/Model | Calculate risk, uncertainty, and ranking changes. |
| [OutputUI.md](OutputUI.md) | Output/UI | Build the interactive map, charts, and final presentation. |

## Shared data contract

The team freezes the study boundary, grid, and column names before working independently.

The input person provides:

```text
data/grid_inputs.csv
```

The mathematics person provides:

```text
results/risk_results.csv
```

The output person builds against a placeholder file with the same result columns, then replaces it with the real results at integration time.

## Central definitions

Earthquake-only risk:

```text
R_E = earthquake_hazard * exposure * vulnerability
```

Cascade-adjusted risk:

```text
R_C = R_E + tsunami_contribution + landslide_contribution + isolation_contribution
```

Rank change:

```text
delta_rank = earthquake_only_rank - cascade_rank
```

A large positive `delta_rank` identifies a location whose danger was underestimated by the earthquake-only analysis.

## Final deliverables

1. Earthquake-only risk map.
2. Tsunami-exposure map.
3. Landslide and road-isolation map.
4. Cascade-adjusted risk map.
5. Ranking-change chart.
6. Uncertainty visualization.
7. Short explanation of the most overlooked cells.

## Ground rules

- Do not describe the model as predicting earthquakes.
- Do not describe simplified elevation screening as a physical tsunami simulation.
- Do not invent precise certainty from incomplete map data.
- Cite every external dataset and preserve map attribution.
- Freeze new features several hours before submission.

