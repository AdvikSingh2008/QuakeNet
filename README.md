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

## Current status

The Person 2 pipeline uses one stable file handoff:

- Person 1 writes `CalculationInput.csv` in the project folder.
- `MathML.py` reads that file automatically when run from the project folder.
- `MathML.py` calculates component risks, combined rankings, and Monte Carlo uncertainty.
- Person 2 writes `CalculatedRisks.csv` in the same folder for Person 3.
- Proxy-derived variables and modelling limitations must remain visible in the final presentation.

Person 1's original committed `data/grid_inputs.csv` is preserved unchanged as a
legacy/source file. Future handoffs use the standardized filename above.

## Shared data contract

The team freezes the study boundary, grid, and column names before working independently.

| Handoff | Uniform filename |
| --- | --- |
| Person 1 to Person 2 | `CalculationInput.csv` |
| Person 2 to Person 3 | `CalculatedRisks.csv` |

The output person builds against a placeholder file with the same result columns, then replaces it with the real results at integration time.

Each hazard is exported as three separate values:

```text
relative hazard × potential impact = raw risk
```

The exported risk is the raw risk normalized against the highest-risk cell for
that hazard. Hazard and impact remain separate `0–1` screening scores, allowing
the interface to distinguish places where an event is more plausible from
places where its consequences could be greater.

## Verification

The checks are built into `MathML.py`. Every normal run validates row counts,
cell IDs, risk ranges, rankings, and uncertainty intervals before saving the
CSV. An explicit self-test also checks Monte Carlo reproducibility without
creating or replacing an output file.

Run the self-test with:

```powershell
python .\MathML.py --self-test
```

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
