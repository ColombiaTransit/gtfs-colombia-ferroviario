# Colombia Ferroviario

Research and reproducible GTFS for Colombian public passenger rail. Initial focus: COOPSERCOL (Magdalena Medio). Urban metro/tram systems belong to their existing city feeds.

- [COOPSERCOL research](research/coopsercol/README.md)
- [Source register](research/sources.csv)
- [Route evidence](research/coopsercol/routes.csv), [station candidates](research/coopsercol/stations.csv), [timetable evidence](research/coopsercol/departures.csv)
- `scripts/import_upit.py`: downloads complete national station and track layers as WGS84 GeoJSON, checks counts, writes source metadata.
- `.github/workflows/rail-research.yml`: tests and downloads UPIT data to a review artifact (no publication of raw data until terms reviewed).

No GTFS published yet. Infrastructure, permits, operation evidence, and actual passenger stops must be distinguished. First candidate: Barrancabermeja–Puerto Berrío, subject to current service evidence. GTFS route_type=2.

## Current research workflows
- `two-route-scenario.yml`: repeatable two-route hypothesis with reviewed geometry, quality checks and MobilityData validation. No official release.
- `rail-operations.yml`: monthly Supertransporte reporting analysis, including holidays and coordinate comparison. No automatic GTFS changes.
- `tourist-rail.yml`: independent tourist rail schedules and geometry.
