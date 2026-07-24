# InputML — Input and Data Role

## Mission

Convert maps and official hazard information into one clean row of input features for every grid cell.

This person does not calculate the final combined risk.

## Setup

1. Help freeze the study boundary and `10 x 10` grid.
2. Preserve the same `cell_id` values throughout the project.
3. Record the source and reasoning for every feature.
4. Normalize numerical features to the range `0–1`.

## Data to collect

For each grid cell, estimate:

- `latitude`
- `longitude`
- `earthquake_hazard`
- `population_exposure`
- `building_vulnerability`
- `distance_to_coast`
- `low_elevation`
- `coastal_connection`
- `slope`
- `terrain_instability`
- `rainfall_proxy` if readily available
- `road_density`
- `single_access_road`
- `critical_facilities`
- `dependent_population`

## Recommended sources

- Google Maps for visual reference and manual checking.
- OpenStreetMap for roads and facilities used analytically.
- Indonesia DEMNAS for elevation and slope.
- BMKG for earthquake information.
- BNPB InaRISK for existing earthquake, tsunami, landslide, population, facility, and evacuation-route layers.

Do not scrape Google Maps. Record attribution for every source used.

## Scoring guidance

Every subjective score needs a written rule. Example:

| Low elevation | Score |
| --- | ---: |
| Clearly high ground | 0.0 |
| Moderate elevation | 0.5 |
| Very low coastal terrain | 1.0 |

Use the same rule for every grid cell.

## Required output

Create `data/grid_inputs.csv` with this header:

```csv
cell_id,latitude,longitude,earthquake_hazard,population_exposure,building_vulnerability,distance_to_coast,low_elevation,coastal_connection,slope,terrain_instability,rainfall_proxy,road_density,single_access_road,critical_facilities,dependent_population,data_confidence,source_notes
```

## Quality checks

- Exactly one row exists for every grid cell.
- No duplicate `cell_id` values exist.
- All model features are between `0` and `1`.
- Missing values are marked explicitly, not silently replaced with zero.
- `source_notes` explains where the important values came from.
- A second team member manually checks at least five cells.

## Deliverables

- `data/grid_inputs.csv`
- Blank/grid reference map.
- Short data-method paragraph.
- Complete source list.
- List of important missing data and assumptions.

