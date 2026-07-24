# OutputUI — Output and Interface Role

## Mission

Make the results understandable within one minute through an interactive map, comparison controls, and a small number of strong charts.

This person does not change the mathematical scores.

## Work independently

Create a placeholder `risk_results.csv` immediately using the exact columns specified in `MathML.md`. Build the interface against that file. Replace it with the final results during integration.

## Main interface

Create one map of the shared study grid.

Allow the user to switch among:

- Earthquake-only risk.
- Tsunami contribution.
- Landslide contribution.
- Road-isolation contribution.
- Combined cascading risk.
- Ranking change.
- Model confidence or uncertainty.

## Cell interaction

Selecting a cell should show:

- Cell ID.
- Earthquake-only risk.
- Combined risk.
- Original rank.
- Cascade-adjusted rank.
- Rank change.
- Main cascade driver.
- Uncertainty interval.
- Short plain-language explanation.

Example:

> Cell D07 rises from rank 42 to rank 8 because its moderate shaking risk overlaps with low coastal elevation, dense population, and limited evacuation roads.

## Visual standards

- Use one consistent `0–1` color scale for comparable risk layers.
- Use a separate diverging scale for ranking change.
- Show uncertainty rather than hiding it.
- Include a legend, scale, north arrow, source attribution, and model disclaimer.
- Avoid red everywhere; reserve it for the highest-risk cells.
- Ensure labels remain readable in screenshots.

## Required charts

1. Earthquake-only rank versus cascade-adjusted rank.
2. Top overlooked cells by `delta_rank`.
3. Risk-component breakdown for two or three case-study cells.
4. Uncertainty intervals for the highest-priority cells.
5. Pareto frontier only if the mathematics role completes it.

## Presentation structure

1. Problem and research question.
2. Study area and input layers.
3. Earthquake-only model.
4. Cascading-hazard model.
5. Map comparison.
6. Overlooked hotspots.
7. Uncertainty and limitations.
8. Preparedness implications.

## Required disclaimer

Display:

> This is a screening-level research prototype based on simplified models and incomplete public data. It is not an operational hazard forecast, evacuation map, or engineering assessment.

## Deliverables

- Interactive or static layered map.
- Exported screenshots.
- Final charts.
- Final presentation.
- One-minute explanation.
- Complete data and map attribution.

