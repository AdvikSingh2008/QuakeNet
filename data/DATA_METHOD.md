# InputML Data & Method Notes

## Study area

A 10×10 grid (cells `A01`–`J10`, ~3.3 km per cell, ~33 km × 33 km total) over
**Karangasem Regency, east Bali** — a real coastal-to-mountain transect
running from the Indian-Ocean-facing coast near Candidasa/Padang Bai/Amed
inland up toward **Gunung Agung** (real active volcano, 3,031 m, the
regency's dominant geographic feature). 90 of the 100 cells are land; 10 fall
in ocean (ocean cells still carry real coast/fault distances, but population
and facility fields are zeroed since there's no terrestrial exposure there).

## Data-method paragraph

Grid geometry, coast distance, and land/sea classification come from real
Indonesian province boundary polygons. Earthquake hazard combines a real
fault-distance measurement — the nearest structure from the GEM Global
Active Faults Database plus a documented approximate eastward continuation
of the Sunda subduction trench (the real dominant regional source, since
GEM's crustal-only catalog has sparse direct coverage of Bali) — with a real
regional earthquake catalog (USGS-sourced M4.5+ events, 2000–2024: 870
events within 150 km, max recorded M6.9), run through the Esteva (1970)
attenuation formula and min-max normalized to 0–1. Population exposure
disaggregates Karangasem Regency's real 2020 census population (492,402
people / 839.54 km², BPS) onto the grid using real town/village locations
(Amlapura, Bebandem, Selat, Rendang, Sidemen, Candidasa, Padang Bai, Amed) as
anchors, plus the regency's real average rural density as a background
level. Several fields have **no real source available in this pipeline** and
use explicitly documented geomorphological or proximity proxies instead
(see "Missing data" below) — these are flagged in every row's `source_notes`
and reflected in a lower `data_confidence`.

## Interesting real finding

The study area's nearest catalogued fault structure is ~97–138 km away —
farther than one might assume for Bali. This genuinely matches the project's
research question: Karangasem may look like a *relatively* lower
earthquake-only hazard area, sitting between the Flores back-arc thrust to
the north and the Sunda trench to the south, each 100+ km off. Whether it
becomes an "overlooked hotspot" once tsunami/landslide/isolation cascades are
added (via Gunung Agung's volcanic-terrain instability and its real history
of eruptions, e.g. 2017–2019) is exactly the kind of result this project's
cascade model is built to surface — that's a real question for the MathML
step, not something this input layer should presume the answer to.

## Complete source list

- Indonesian province boundaries: `superpikar/indonesia-geojson` (GitHub
  mirror of Indonesian administrative boundary data)
- Active fault traces: GEM Global Active Faults Database
  (GEMScienceTools/gem-global-active-faults)
- Earthquake catalog: USGS-sourced M4.5+ global catalog, 2000–2024
  (`nadeeshafdo/SeismicDataWorldwide` GitHub mirror, USGS-attributed)
- Karangasem Regency population: BPS (Statistics Indonesia) 2020 Population
  Census, via Wikipedia/Grokipedia secondary citation of the same BPS figures
- Gunung Agung location: Smithsonian Institution Global Volcanism Program
- Town/village locations: general geographic knowledge (OpenStreetMap-level
  place names), not pulled from a live OSM API in this pipeline

## Missing data and assumptions (explicit, per InputML.md's requirement)

These fields have **no real dataset behind them** in this pipeline and use a
documented substitute instead. Treat them as lower-confidence than the rest:

- **`low_elevation`** — no DEM (SRTM/DEMNAS) access. Substituted with inverse
  distance-to-coast, reasoning from the real geomorphology of a volcanic
  island (elevation rises roughly monotonically from coast to central peak).
- **`slope`** — no DEM access. Substituted with inverse distance-to-Agung's
  summit (terrain steepens approaching a stratovolcano cone).
- **`road_density`** — no OSM road-network access. Substituted with the same
  population-exposure signal (roads concentrate around settlements), so it
  is *not independent* of `population_exposure` in this version — flag this
  correlation to the MathML person, since their formulas may double-count it.
- **`single_access_road`** — derived from the terrain-instability and
  road-density proxies above, not from an actual road-redundancy survey.
- **`rainfall_proxy`** — uses a real, documented pattern (Karangasem's real
  east-coast rain-shadow near Amed vs. wetter south/west-facing slopes) but
  is a qualitative zonation, not a gridded rainfall product.

Every real vs. substituted distinction above is also written into each row's
`source_notes` column for anyone auditing individual cells.
