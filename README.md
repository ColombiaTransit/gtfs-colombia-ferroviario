# Colombia Ferroviario

Research and reproducible GTFS for Colombian public passenger rail. Initial focus: COOPSERCOL (Magdalena Medio). Urban metro/tram systems belong to their existing city feeds.

- [COOPSERCOL research](research/coopsercol/README.md)
- [Source register](research/sources.csv)
- [Route evidence](research/coopsercol/routes.csv), [station candidates](research/coopsercol/stations.csv), [timetable evidence](research/coopsercol/departures.csv)
- `scripts/import_upit.py`: downloads complete national station and track layers as WGS84 GeoJSON, checks counts, writes source metadata.
- `.github/workflows/rail-research.yml`: tests and downloads UPIT data to a review artifact (no publication of raw data until terms reviewed).

## GTFS downloads

| Service | Source | Current download |
| --- | --- | --- |
| Turistren / Tren de la Sabana | [Bogotá–Usaquén–Zipaquirá](feeds/bogota-turistren/) | [turistren-gtfs.zip](https://github.com/ColombiaTransit/gtfs-colombia-ferroviario/releases/latest/download/turistren-gtfs.zip) |
| Tren Las Flores | [Las Flores–Puerto Mocho](feeds/barranquilla-tren-las-flores/) | [gtfs-tren-las-flores.zip](https://github.com/ColombiaTransit/gtfs-colombia-ferroviario/releases/latest/download/gtfs-tren-las-flores.zip) |

The [rail release workflow](.github/workflows/rail-release.yml) builds and validates both feeds. For subsequent releases, run it on `main` with a new version tag. The service calendar and source review policies remain documented with each feed.

### Seasonal GTFS 2026

- [Tren Navideño Boyacá](https://github.com/ColombiaTransit/gtfs-colombia-ferroviario/releases/download/navidad-2026/navidad-boyaca.gtfs.zip): Paipa–Duitama–Sogamoso, 12–30 December 2026, excluding 24 December.
- [Tren de la Navidad Bogotá](https://github.com/ColombiaTransit/gtfs-colombia-ferroviario/releases/download/navidad-2026/navidad-bogota.gtfs.zip): Gran Estación–Usaquén–La Caro, 27 November 2026–10 January 2027, excluding 24 and 31 December and 1 January.
- [Tren de la Vida y la Esperanza](https://github.com/ColombiaTransit/gtfs-colombia-ferroviario/releases/download/pazdelrio-navidad-2026/pazdelrio-navidad.gtfs.zip): three ticketed Christmas round trips from Nazareth, Nobsa, via Corrales and Paz de Río through 10 January 2027. [Sources and geometry](feeds/pazdelrio/).

COOPSERCOL is a research candidate. Infrastructure, permits, operation evidence, and actual passenger stops must be distinguished. First candidate: Barrancabermeja–Puerto Berrío, subject to current service evidence. GTFS route_type=2.

## Current research workflows
- `two-route-scenario.yml`: repeatable two-route hypothesis with reviewed geometry, quality checks and MobilityData validation. No official release.
- `rail-operations.yml`: monthly Supertransporte reporting analysis, including holidays and coordinate comparison. No automatic GTFS changes.
- `tourist-rail.yml`: independent tourist rail schedules and geometry.
