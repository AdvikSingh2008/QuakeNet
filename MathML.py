"""QuakeNet cascading-hazard risk model.

This is an interpretable screening model, not a trained ML model or an
operational hazard forecast. It accepts one row per map grid cell and exports
one row of UI-ready results per cell.
"""

from __future__ import annotations

import argparse
import csv
import math
from pathlib import Path
import random
import re
from typing import Iterable


REQUIRED_COLUMNS = {
    "cell_id",
    "latitude",
    "longitude",
    "earthquake_hazard",
    "population_exposure",
    "building_vulnerability",
    "low_elevation",
    "coastal_connection",
    "slope",
    "terrain_instability",
    "rainfall_proxy",
    "single_access_road",
    "critical_facilities",
    "dependent_population",
    "data_confidence",
}

GRID_CELL_PATTERN = re.compile(r"^([A-Z])(\d{2})$")

INDONESIA_GRID_COLUMNS = {
    "Cell_ID",
    "Latitude",
    "Longitude",
    "PGA_g",
    "Distance_to_Fault_km",
    "Historical_Quake_Count",
    "Max_Historical_Magnitude",
    "Soil_Amplification",
    "Liquefaction_Index",
    "Distance_to_Coast_km",
    "Tsunami_Inundation_Zone",
    "Coastal_Exposure",
    "Landslide_Susceptibility",
    "Rock_Type",
    "Annual_Rainfall_mm",
    "Population",
    "Population_Density",
    "Building_Density",
    "Vulnerable_Population",
    "Hospital_Count",
    "School_Count",
    "Airport",
    "Port",
    "Isolation_Index",
    "Lahar_Susceptibility",
    "Data_Source",
    "Confidence",
}

MODEL_FEATURES = (
    "earthquake_hazard",
    "population_exposure",
    "building_vulnerability",
    "low_elevation",
    "coastal_connection",
    "slope",
    "terrain_instability",
    "rainfall_proxy",
    "single_access_road",
    "critical_facilities",
    "dependent_population",
)

DEFAULT_WEIGHTS = {
    "earthquake": 0.25,
    "tsunami": 0.25,
    "landslide": 0.25,
    "isolation": 0.25,
}

def clamp(value: float) -> float:
    return max(0.0, min(1.0, value))


def _as_float(row: dict[str, str], name: str) -> float:
    try:
        value = float(row[name])
    except (KeyError, TypeError, ValueError) as error:
        raise ValueError(
            f"Cell {row.get('cell_id', '<unknown>')} has invalid {name!r}"
        ) from error
    if not 0.0 <= value <= 1.0:
        raise ValueError(
            f"Cell {row.get('cell_id', '<unknown>')} has {name}={value}; "
            "expected a value from 0 to 1"
        )
    return value


def _grid_position(
    source_row: dict[str, str], cell_id: str
) -> tuple[int, int]:
    """Read row/column when supplied or derive them from IDs like A01.

    Person 1's committed grid uses the letter as the west-to-east column and
    the two-digit number as the north-to-south row. Existing test/mock inputs
    may still provide explicit zero-based row and column values; those remain
    authoritative when present.
    """

    supplied_row = source_row.get("row", "").strip()
    supplied_column = source_row.get("column", "").strip()
    if supplied_row and supplied_column:
        return int(supplied_row), int(supplied_column)

    match = GRID_CELL_PATTERN.fullmatch(cell_id)
    if match is None:
        raise ValueError(
            f"Cell {cell_id!r} needs explicit row and column values because "
            "its ID does not match the A01 grid format"
        )

    derived_column = ord(match.group(1)) - ord("A")
    derived_row = int(match.group(2)) - 1
    return (
        int(supplied_row) if supplied_row else derived_row,
        int(supplied_column) if supplied_column else derived_column,
    )


def _raw_number(source_row: dict[str, str], name: str) -> float:
    try:
        return float(source_row[name])
    except (KeyError, TypeError, ValueError) as error:
        raise ValueError(
            f"Cell {source_row.get('Cell_ID', '<unknown>')} has invalid "
            f"{name!r}"
        ) from error


def _minmax_values(
    source_rows: list[dict[str, str]],
    name: str,
    *,
    logarithmic: bool = False,
) -> dict[str, float]:
    values = [_raw_number(row, name) for row in source_rows]
    transformed = [math.log1p(max(value, 0.0)) for value in values] if logarithmic else values
    low = min(transformed)
    high = max(transformed)
    if math.isclose(low, high):
        return {
            str(row["Cell_ID"]): 0.5
            for row in source_rows
        }
    return {
        str(row["Cell_ID"]): clamp((value - low) / (high - low))
        for row, value in zip(source_rows, transformed)
    }


def _category_score(value: str, scores: dict[str, float], name: str) -> float:
    cleaned = value.strip()
    if cleaned not in scores:
        raise ValueError(f"Unexpected {name} category: {cleaned!r}")
    return scores[cleaned]


def _load_indonesia_grid(
    source_rows: list[dict[str, str]],
) -> list[dict[str, float | str | int]]:
    """Adapt the 38-column Indonesia grid schema to model-ready features."""

    ids = [str(row["Cell_ID"]).strip() for row in source_rows]
    if any(not cell_id for cell_id in ids):
        raise ValueError("Input contains an empty Cell_ID")
    if len(ids) != len(set(ids)):
        raise ValueError("Input contains duplicate Cell_ID values")

    latitudes = sorted(
        {_raw_number(row, "Latitude") for row in source_rows},
        reverse=True,
    )
    longitudes = sorted(
        {_raw_number(row, "Longitude") for row in source_rows}
    )
    row_by_latitude = {value: index for index, value in enumerate(latitudes)}
    column_by_longitude = {
        value: index for index, value in enumerate(longitudes)
    }

    pga = _minmax_values(source_rows, "PGA_g")
    fault_distance = _minmax_values(source_rows, "Distance_to_Fault_km")
    quake_count = _minmax_values(
        source_rows, "Historical_Quake_Count", logarithmic=True
    )
    magnitude = _minmax_values(source_rows, "Max_Historical_Magnitude")
    soil = _minmax_values(source_rows, "Soil_Amplification")
    liquefaction = _minmax_values(source_rows, "Liquefaction_Index")
    population = _minmax_values(
        source_rows, "Population", logarithmic=True
    )
    population_density = _minmax_values(
        source_rows, "Population_Density", logarithmic=True
    )
    building_density = _minmax_values(source_rows, "Building_Density")
    rainfall = _minmax_values(source_rows, "Annual_Rainfall_mm")
    schools = _minmax_values(
        source_rows, "School_Count", logarithmic=True
    )

    tsunami_scores = {"None/Low": 0.1, "Moderate": 0.6, "High": 1.0}
    coastal_scores = {"Low": 0.2, "Moderate": 0.6, "High": 1.0}
    rock_scores = {
        "Volcanic-plutonic (magmatic arc)": 0.35,
        "Sedimentary basin / residual": 0.65,
        "Recent alluvial/coastal sediment": 0.9,
    }
    confidence_scores = {"Low": 0.35, "Medium": 0.65, "High": 0.85}

    output: list[dict[str, float | str | int]] = []
    for source_row in source_rows:
        cell_id = str(source_row["Cell_ID"]).strip()
        latitude = _raw_number(source_row, "Latitude")
        longitude = _raw_number(source_row, "Longitude")
        coastal_proximity = 1.0 - clamp(
            _raw_number(source_row, "Distance_to_Coast_km") / 100.0
        )
        tsunami_zone = _category_score(
            source_row["Tsunami_Inundation_Zone"],
            tsunami_scores,
            "Tsunami_Inundation_Zone",
        )
        coastal_exposure = _category_score(
            source_row["Coastal_Exposure"],
            coastal_scores,
            "Coastal_Exposure",
        )
        rock_vulnerability = _category_score(
            source_row["Rock_Type"], rock_scores, "Rock_Type"
        )
        landslide = clamp(
            _raw_number(source_row, "Landslide_Susceptibility")
        )
        lahar = clamp(_raw_number(source_row, "Lahar_Susceptibility"))
        vulnerable_ratio = clamp(
            _raw_number(source_row, "Vulnerable_Population")
            / max(_raw_number(source_row, "Population"), 1.0)
        )
        facilities = clamp(
            0.35 * clamp(_raw_number(source_row, "Hospital_Count"))
            + 0.20 * schools[cell_id]
            + 0.225 * clamp(_raw_number(source_row, "Airport"))
            + 0.225 * clamp(_raw_number(source_row, "Port"))
        )

        output.append(
            {
                "cell_id": cell_id,
                "row": row_by_latitude[latitude],
                "column": column_by_longitude[longitude],
                "latitude": latitude,
                "longitude": longitude,
                "earthquake_hazard": clamp(
                    0.40 * pga[cell_id]
                    + 0.15 * (1.0 - fault_distance[cell_id])
                    + 0.15 * quake_count[cell_id]
                    + 0.10 * magnitude[cell_id]
                    + 0.10 * soil[cell_id]
                    + 0.10 * liquefaction[cell_id]
                ),
                "population_exposure": clamp(
                    0.60 * population[cell_id]
                    + 0.40 * population_density[cell_id]
                ),
                "building_vulnerability": clamp(
                    0.40 * building_density[cell_id]
                    + 0.25 * soil[cell_id]
                    + 0.20 * liquefaction[cell_id]
                    + 0.15 * rock_vulnerability
                ),
                "coastal_proximity": coastal_proximity,
                "low_elevation": clamp(
                    0.70 * coastal_proximity
                    + 0.30 * rock_vulnerability
                ),
                "coastal_connection": clamp(
                    0.60 * tsunami_zone + 0.40 * coastal_exposure
                ),
                "slope": landslide,
                "terrain_instability": clamp(
                    0.60 * landslide
                    + 0.25 * lahar
                    + 0.15 * liquefaction[cell_id]
                ),
                "rainfall_proxy": rainfall[cell_id],
                "road_density": clamp(
                    1.0
                    - _raw_number(source_row, "Isolation_Index")
                ),
                "single_access_road": clamp(
                    _raw_number(source_row, "Isolation_Index")
                ),
                "critical_facilities": facilities,
                "dependent_population": vulnerable_ratio,
                "data_confidence": _category_score(
                    source_row["Confidence"],
                    confidence_scores,
                    "Confidence",
                ),
                "source_notes": (
                    f"{source_row['Data_Source']}; adapted from the "
                    "38-column Indonesia grid using documented normalization "
                    "and proxy mappings in MathML.py"
                ),
            }
        )
    return output


def load_inputs(path: str | Path) -> list[dict[str, float | str | int]]:
    """Load and validate Person 1's long-form grid CSV."""

    with Path(path).open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            raise ValueError("Input CSV has no header")

        columns = set(reader.fieldnames)
        source_rows = list(reader)
        if INDONESIA_GRID_COLUMNS <= columns:
            if not source_rows:
                raise ValueError("Input CSV contains no grid cells")
            return _load_indonesia_grid(source_rows)

        missing = REQUIRED_COLUMNS - columns
        if missing:
            raise ValueError(
                "Input CSV is missing required columns: "
                + ", ".join(sorted(missing))
            )
        if (
            "coastal_proximity" not in columns
            and "distance_to_coast" not in columns
        ):
            raise ValueError(
                "Input CSV needs coastal_proximity or distance_to_coast"
            )

        output: list[dict[str, float | str | int]] = []
        seen: set[str] = set()
        for source_row in source_rows:
            cell_id = source_row["cell_id"].strip()
            if not cell_id:
                raise ValueError("Input contains an empty cell_id")
            if cell_id in seen:
                raise ValueError(f"Duplicate cell_id: {cell_id}")
            seen.add(cell_id)
            row_number, column_number = _grid_position(source_row, cell_id)

            row: dict[str, float | str | int] = {
                "cell_id": cell_id,
                "row": row_number,
                "column": column_number,
                "latitude": float(source_row["latitude"]),
                "longitude": float(source_row["longitude"]),
            }
            for feature in MODEL_FEATURES:
                row[feature] = _as_float(source_row, feature)

            if "coastal_proximity" in columns:
                row["coastal_proximity"] = _as_float(
                    source_row, "coastal_proximity"
                )
            else:
                # Contract: distance_to_coast=0 is the coast and 1 is far inland.
                row["coastal_proximity"] = 1.0 - _as_float(
                    source_row, "distance_to_coast"
                )
            row["data_confidence"] = _as_float(
                source_row, "data_confidence"
            )
            row["source_notes"] = source_row.get("source_notes", "").strip()
            output.append(row)

    if not output:
        raise ValueError("Input CSV contains no grid cells")
    return output


def calculate_raw_factors(
    row: dict[str, float | str | int],
) -> dict[str, float]:
    """Separate relative hazard and potential impact for one cell."""

    earthquake = float(row["earthquake_hazard"])
    population = float(row["population_exposure"])
    vulnerability = float(row["building_vulnerability"])
    facilities = float(row["critical_facilities"])

    exposure = 0.8 * population + 0.2 * facilities
    earthquake_impact = exposure * vulnerability

    tsunami_hazard = clamp(
        earthquake
        * float(row["coastal_connection"])
        * (
            0.5 * float(row["low_elevation"])
            + 0.5 * float(row["coastal_proximity"])
        )
    )
    tsunami_impact = population * vulnerability

    landslide_hazard = clamp(
        earthquake
        * (
            0.55 * float(row["slope"])
            + 0.30 * float(row["terrain_instability"])
            + 0.15 * float(row["rainfall_proxy"])
        )
    )
    landslide_impact = population

    road_fragility = clamp(
        0.6 * float(row["terrain_instability"])
        + 0.4 * float(row["slope"])
    )
    isolation_hazard = clamp(
        landslide_hazard
        * (
            0.7 * float(row["single_access_road"])
            + 0.3 * road_fragility
        )
    )
    isolation_impact = (
        0.7 * float(row["dependent_population"]) + 0.3 * facilities
    )

    return {
        "earthquake_hazard": earthquake,
        "earthquake_impact": earthquake_impact,
        "tsunami_hazard": tsunami_hazard,
        "tsunami_impact": tsunami_impact,
        "landslide_hazard": landslide_hazard,
        "landslide_impact": landslide_impact,
        "isolation_hazard": isolation_hazard,
        "isolation_impact": isolation_impact,
    }


def calculate_raw_components(
    row: dict[str, float | str | int],
) -> dict[str, float]:
    """Calculate risk as relative hazard multiplied by potential impact."""

    factors = calculate_raw_factors(row)
    return {
        hazard: (
            factors[f"{hazard}_hazard"] * factors[f"{hazard}_impact"]
        )
        for hazard in DEFAULT_WEIGHTS
    }


def _normalise_components(
    raw_by_cell: dict[str, dict[str, float]],
) -> dict[str, dict[str, float]]:
    maxima = {
        component: max(values[component] for values in raw_by_cell.values())
        for component in DEFAULT_WEIGHTS
    }
    return {
        cell_id: {
            component: (
                values[component] / maxima[component]
                if maxima[component] > 0
                else 0.0
            )
            for component in DEFAULT_WEIGHTS
        }
        for cell_id, values in raw_by_cell.items()
    }


def calculate_scores(
    rows: Iterable[dict[str, float | str | int]],
    weights: dict[str, float] | None = None,
) -> dict[str, dict[str, float]]:
    """Calculate normalised components and combined risk for all cells."""

    selected_weights = weights or DEFAULT_WEIGHTS
    if not math.isclose(sum(selected_weights.values()), 1.0, abs_tol=1e-9):
        raise ValueError("Risk weights must sum to 1")

    row_list = list(rows)
    factors = {
        str(row["cell_id"]): calculate_raw_factors(row)
        for row in row_list
    }
    raw = {
        cell_id: {
            hazard: (
                cell_factors[f"{hazard}_hazard"]
                * cell_factors[f"{hazard}_impact"]
            )
            for hazard in DEFAULT_WEIGHTS
        }
        for cell_id, cell_factors in factors.items()
    }
    normalised = _normalise_components(raw)
    return {
        cell_id: {
            **components,
            **factors[cell_id],
            "combined": sum(
                selected_weights[name] * components[name]
                for name in selected_weights
            ),
        }
        for cell_id, components in normalised.items()
    }


def rank_scores(values: dict[str, float]) -> dict[str, int]:
    """Return deterministic ordinal ranks, where 1 means highest risk."""

    ordered = sorted(values, key=lambda cell: (-values[cell], cell))
    return {cell_id: index + 1 for index, cell_id in enumerate(ordered)}


def _percentile(values: list[float], probability: float) -> float:
    ordered = sorted(values)
    position = probability * (len(ordered) - 1)
    lower_index = math.floor(position)
    upper_index = math.ceil(position)
    if lower_index == upper_index:
        return ordered[lower_index]
    fraction = position - lower_index
    return (
        ordered[lower_index] * (1.0 - fraction)
        + ordered[upper_index] * fraction
    )


def _sample_row(
    row: dict[str, float | str | int], rng: random.Random
) -> dict[str, float | str | int]:
    sampled = dict(row)
    confidence = float(row["data_confidence"])
    half_width = 0.04 + 0.20 * (1.0 - confidence)
    for feature in (*MODEL_FEATURES, "coastal_proximity"):
        center = float(row[feature])
        low = clamp(center - half_width)
        high = clamp(center + half_width)
        sampled[feature] = rng.triangular(low, high, center)
    return sampled


def run_monte_carlo(
    rows: list[dict[str, float | str | int]],
    *,
    simulations: int = 1000,
    seed: int = 2026,
) -> dict[str, dict[str, float]]:
    if simulations < 1:
        raise ValueError("simulations must be positive")

    rng = random.Random(seed)
    score_samples = {str(row["cell_id"]): [] for row in rows}
    rank_samples = {str(row["cell_id"]): [] for row in rows}
    top_ten_counts = {str(row["cell_id"]): 0 for row in rows}
    top_count = min(10, len(rows))

    for _ in range(simulations):
        sampled_rows = [_sample_row(row, rng) for row in rows]
        scores = calculate_scores(sampled_rows)
        combined = {
            cell_id: values["combined"]
            for cell_id, values in scores.items()
        }
        ranks = rank_scores(combined)
        for cell_id in combined:
            score_samples[cell_id].append(combined[cell_id])
            rank_samples[cell_id].append(float(ranks[cell_id]))
            if ranks[cell_id] <= top_count:
                top_ten_counts[cell_id] += 1

    return {
        cell_id: {
            "p05": _percentile(score_samples[cell_id], 0.05),
            "median": _percentile(score_samples[cell_id], 0.50),
            "p95": _percentile(score_samples[cell_id], 0.95),
            "mean_rank": sum(rank_samples[cell_id]) / simulations,
            "top_ten_probability": top_ten_counts[cell_id] / simulations,
        }
        for cell_id in score_samples
    }


def _summary(main_driver: str, delta_rank: int) -> str:
    descriptions = {
        "earthquake": "Direct shaking and exposed development dominate",
        "tsunami": "Coastal proximity and low elevation increase risk",
        "landslide": "Steep or unstable terrain increases cascade risk",
        "isolation": "Road failure could isolate exposed communities",
    }
    direction = (
        f"rises {delta_rank} places after cascades are included"
        if delta_rank > 0
        else (
            f"falls {abs(delta_rank)} places after cascades are included"
            if delta_rank < 0
            else "keeps the same rank after cascades are included"
        )
    )
    return f"{descriptions[main_driver]}; {direction}"


def build_results(
    rows: list[dict[str, float | str | int]],
    *,
    simulations: int = 1000,
    seed: int = 2026,
) -> list[dict[str, float | str | int]]:
    central = calculate_scores(rows)
    earthquake_ranks = rank_scores(
        {
            cell_id: values["earthquake"]
            for cell_id, values in central.items()
        }
    )
    cascade_ranks = rank_scores(
        {
            cell_id: values["combined"]
            for cell_id, values in central.items()
        }
    )
    uncertainty = run_monte_carlo(
        rows, simulations=simulations, seed=seed
    )

    output: list[dict[str, float | str | int]] = []
    for row in rows:
        cell_id = str(row["cell_id"])
        scores = central[cell_id]
        delta_rank = earthquake_ranks[cell_id] - cascade_ranks[cell_id]
        contributions = {
            name: DEFAULT_WEIGHTS[name] * scores[name]
            for name in DEFAULT_WEIGHTS
        }
        main_driver = max(contributions, key=contributions.get)
        interval_width = uncertainty[cell_id]["p95"] - uncertainty[cell_id]["p05"]
        model_confidence = clamp(
            0.7 * float(row["data_confidence"])
            + 0.3 * (1.0 - interval_width)
        )
        output.append(
            {
                "cell_id": cell_id,
                "row": int(row["row"]),
                "column": int(row["column"]),
                "latitude": float(row["latitude"]),
                "longitude": float(row["longitude"]),
                "earthquake_hazard": scores["earthquake_hazard"],
                "earthquake_impact": scores["earthquake_impact"],
                "earthquake_risk": scores["earthquake"],
                "tsunami_hazard": scores["tsunami_hazard"],
                "tsunami_impact": scores["tsunami_impact"],
                "tsunami_risk": scores["tsunami"],
                "landslide_hazard": scores["landslide_hazard"],
                "landslide_impact": scores["landslide_impact"],
                "landslide_risk": scores["landslide"],
                "isolation_hazard": scores["isolation_hazard"],
                "isolation_impact": scores["isolation_impact"],
                "isolation_risk": scores["isolation"],
                "combined_risk": scores["combined"],
                "earthquake_rank": earthquake_ranks[cell_id],
                "cascade_rank": cascade_ranks[cell_id],
                "delta_rank": delta_rank,
                "risk_p05": uncertainty[cell_id]["p05"],
                "risk_median": uncertainty[cell_id]["median"],
                "risk_p95": uncertainty[cell_id]["p95"],
                "mean_cascade_rank": uncertainty[cell_id]["mean_rank"],
                "top_ten_probability": uncertainty[cell_id][
                    "top_ten_probability"
                ],
                "model_confidence": model_confidence,
                "main_driver": main_driver,
                "summary": _summary(main_driver, delta_rank),
            }
        )
    return sorted(output, key=lambda item: int(item["cascade_rank"]))


def validate_results(
    input_rows: list[dict[str, float | str | int]],
    results: list[dict[str, float | str | int]],
) -> None:
    """Fail before export if the Person 3 handoff is internally inconsistent."""

    if not results:
        raise ValueError("The model produced no result rows")
    if len(results) != len(input_rows):
        raise ValueError(
            f"Result count mismatch: {len(input_rows)} inputs and "
            f"{len(results)} outputs"
        )

    input_ids = {str(row["cell_id"]) for row in input_rows}
    output_ids = {str(row["cell_id"]) for row in results}
    if input_ids != output_ids:
        raise ValueError("Input and output cell IDs do not match")

    expected_ranks = set(range(1, len(results) + 1))
    for rank_column in ("earthquake_rank", "cascade_rank"):
        actual_ranks = {int(row[rank_column]) for row in results}
        if actual_ranks != expected_ranks:
            raise ValueError(f"{rank_column} is not a complete ranking")

    bounded_columns = (
        "earthquake_hazard",
        "earthquake_impact",
        "earthquake_risk",
        "tsunami_hazard",
        "tsunami_impact",
        "tsunami_risk",
        "landslide_hazard",
        "landslide_impact",
        "landslide_risk",
        "isolation_hazard",
        "isolation_impact",
        "isolation_risk",
        "combined_risk",
        "risk_p05",
        "risk_median",
        "risk_p95",
        "top_ten_probability",
        "model_confidence",
    )
    for row in results:
        cell_id = str(row["cell_id"])
        for column in bounded_columns:
            value = float(row[column])
            if not 0.0 <= value <= 1.0:
                raise ValueError(
                    f"{cell_id}: {column} must be between 0 and 1"
                )
        if not (
            float(row["risk_p05"])
            <= float(row["risk_median"])
            <= float(row["risk_p95"])
        ):
            raise ValueError(f"{cell_id}: uncertainty percentiles are unordered")


def run_self_test(input_path: str | Path, seed: int = 2026) -> None:
    """Run quick in-file checks without creating or replacing output files."""

    rows = load_inputs(input_path)
    first = build_results(rows, simulations=30, seed=seed)
    validate_results(rows, first)
    second = build_results(rows, simulations=30, seed=seed)
    if first != second:
        raise RuntimeError("Monte Carlo results are not reproducible")
    if rank_scores({"lower": 0.3, "higher": 0.9}) != {
        "higher": 1,
        "lower": 2,
    }:
        raise RuntimeError("Ranking self-test failed")


def _write_csv(path: Path, rows: list[dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        for row in rows:
            formatted = {
                key: f"{value:.6f}" if isinstance(value, float) else value
                for key, value in row.items()
            }
            writer.writerow(formatted)


def write_outputs(
    input_path: str | Path,
    output_directory: str | Path,
    *,
    simulations: int = 1000,
    seed: int = 2026,
) -> list[dict[str, float | str | int]]:
    rows = load_inputs(input_path)
    output_dir = Path(output_directory)
    results = build_results(rows, simulations=simulations, seed=seed)
    validate_results(rows, results)
    _write_csv(output_dir / "CalculatedRisks.csv", results)

    return results


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Calculate QuakeNet cascading-hazard risk scores."
    )
    parser.add_argument(
        "--input",
        type=Path,
        default=Path("CalculationInput.csv"),
        help="Person 1 handoff CSV (default: CalculationInput.csv).",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("."),
        help="Directory for Person 2's CalculatedRisks.csv (default: project folder).",
    )
    parser.add_argument(
        "--simulations",
        type=int,
        default=1000,
        help="Number of Monte Carlo simulations.",
    )
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument(
        "--self-test",
        action="store_true",
        help="Check the input, calculations, rankings, and reproducibility without writing output.",
    )
    return parser


def main() -> None:
    args = build_parser().parse_args()
    if args.self_test:
        run_self_test(args.input, seed=args.seed)
        print(f"Self-test passed for {args.input}.")
        return

    results = write_outputs(
        args.input,
        args.output,
        simulations=args.simulations,
        seed=args.seed,
    )
    print(f"Processed {len(results)} grid cells.")
    print(f"Wrote {args.output / 'CalculatedRisks.csv'}")
    print("Top overlooked hotspots:")
    for row in sorted(
        results, key=lambda item: int(item["delta_rank"]), reverse=True
    )[:5]:
        print(
            f"  {row['cell_id']}: delta={row['delta_rank']:+d}, "
            f"combined={float(row['combined_risk']):.3f}, "
            f"driver={row['main_driver']}"
        )


if __name__ == "__main__":
    main()
