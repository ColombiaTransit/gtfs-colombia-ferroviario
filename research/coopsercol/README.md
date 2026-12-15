# COOPSERCOL — Magdalena Medio

Research as of 2026-12-15. No exact current schedule is established.

## Important operation evidence
ANI's 2023 audit identifies three routes: Barrancabermeja–Grecia, –Carare, and –San Rafael de Lebrija. It also records suspension of the track-use contract from 2023-04-15. A July 2023 video describes actual service and a 2024 report by La Silla Vacía describes passengers waiting for a Ferrobus to Puerto Berrío. MinTransporte lists a new permit, 20243040010355, dated 2024-08-15. Obtain the complete resolution and subsequent track-use agreement; an operating permit is not evidence that each route still runs.

Supertransporte's 2025 report lists COOPSERCOL on Puerto Berrío–San Juan; the same wording appears in its 2023 report. This may describe regulatory oversight rather than the full timetable. ANI's current project page mentions passenger transport between Puerto Berrío and Barrancabermeja. Treat the long route as the priority for research, not confirmed 2026 operation.

## Timetable
Caracol quotes the manager in January 2021: 05:00 outbound and 13:00 return; another article reports 06:00 and 14:00. July 2023 video descriptions favor 05:00 and 13:00. The 2009 operator blog is historical; its 05:00–18:00 window concerns the cafeteria, not train operation. Do not copy these as confirmed 2026 times. The 2021 article mentions 14 stations without naming all of them.

## Station inventory
The kilometer marks in stations.csv are prior research leads to verify with ANI/UPIT. They are infrastructure candidates, not an asserted stopping pattern. Puerto Berrío town stop and Grecia station must remain distinct until evidence shows the actual passenger boarding points.

## Next steps
1. Download national UPIT layers, examine IDs, fields and geometry, and match station names.
2. Compare the corridor with the organization Overpass server; identify actual track topology and branch to Puerto Berrío.
3. Obtain the 2024 permit and confirm active routes, days, departure times, boarding points and fares.
4. Construct candidate GTFS with route_type=2 and timepoint=0 for explicitly estimated times, after evidence review. School-only trains excluded unless publicly accessible.

Sources indexed in ../sources.csv.

## Corridor analysis
The workflow now matches UPIT and OSM station names and finds continuous OSM rail paths between named endpoints, separately for Grecia and Puerto Berrío. No straight-line gap repairs. The output includes all matched candidates, distance along path, distance to track, and UPIT median/p95 offsets for comparison. Ambiguous station candidates remain in the register for review. No GTFS is inferred merely from infrastructure.

A July 2023 recorded journey identifies the Puerto Berrío boarding location near COOPSERCOL's offices, before the Puente Monumental, separate from Grecia: https://www.youtube.com/watch?v=jiNKX4Sy6xY . This is a useful geolocation lead, not verified coordinates. ANI's 2019 report states 117 km and a historical COP 19,000 fare for the long route: https://www.ani.gov.co/ar/w/en-colombia-cada-a%C3%B1o-cerca-de-670-mil-personas-usan-el-tren-como-medio-de-transporte . Rome2Rio currently lists 4h08m but is an aggregator, not primary evidence: https://www.rome2rio.com/es/s/Barrancabermeja/Puerto-Berr%C3%ADo .

## December 2026 follow-up
Two May 2026 articles (Red+ and El Transporte, indexed in the sources register) describe the long route as operational; they do not establish its exact current timetable. The 2026 ministry report lists permit 20243040010355. The 2023 audit also identifies renewal 20233040009885 of 9 March 2023. The full 2024 permit remains outstanding.

First GIS run: Grecia 114.394 km, Carare 65.482 km; UPIT median offsets 2.0 and 2.8 m. A false match to the municipality of Puerto Berrío incorrectly duplicated Grecia. Corrected matching excludes administrative names; separate geographic references are available for the historic Puerto Berrío building and San Rafael town, both explicitly not confirmed boarding coordinates. Kilometer-post estimates are exported separately for field checking.

The 2023 recorded journey shows the vehicle reversing at Grecia before returning toward Puerto Berrío; a shortest path to the town would incorrectly bypass Grecia. The long-route geometry now explicitly passes Grecia. Where the OSM bridge is identified near the published location (6.4822222, -74.4003889; Wikimedia Commons, Puente Monumental), a point 100 m before its western end is used as an approximate terminal. Otherwise the track near the historic station building is a fallback. Neither is field-verified.

The new workflow additionally creates a **research-only endpoint GTFS** for the long route. It deliberately omits unverified intermediate boarding points and fares. Historical daily departures 05:00/13:00 and a secondary 248-minute duration are indicative, not a verified current timetable. This artifact is not a public release. Review actual boarding locations and stop pattern before publishing. Other historical routes are not included.

## Stop-pattern evidence from 2017 and operation evidence from October 2026

Gil Cáceres, *Mejoramiento de los procesos administrativos y comerciales de la empresa Coopsercol Ltda.*, Universidad Industrial de Santander (2017), printed pp. 25–26: source `uis_2017`. The workplace study supplies ordered historical passenger stop patterns for García Cadena (10 stops), Puerto Berrío (16), and Carare (10). These are now transcribed as facts in `historical_stop_patterns.csv` with stable station IDs. The 2021 opening article instead mentions 14 stations on the long route, so the 2017 pattern is not automatically the present-day pattern.

Historical scheduled running times: García Cadena 60 minutes; Puerto Berrío 210 minutes; Carare 180 minutes. Departures from Barrancabermeja: García Cadena 06:00, 11:30, 17:00; Puerto Berrío 05:00; Carare 14:00. Returns: 07:00, 12:30, 18:00; 13:00; and 05:00 on the following day respectively. They are registered as historical in departures.csv, not merged into a current service calendar.

Vanguardia, 7 October 2026, describes an observed passenger service and mentions three daily frequencies between Barrancabermeja, Puerto Parra and Puerto Berrío, with approximately 200 passengers daily. This is contemporary operation evidence, but does not state the individual departure times or all stops.

The station match process additionally searches named OSM settlements near the railway as lower-confidence geographic references. Such matches and chainage estimates are not equivalent to mapped or currently served stops. The workflow exports all historical stop occurrences with candidate coordinates where available and marks unresolved names explicitly. Kilometer-only labels require separate confirmation. The candidate GTFS remains endpoints-only pending the current stop-pattern review.

## Chainage-based stop research
ANI tables 4–5 identify García Cadena (472.225), Eloy Valenzuela (501.963) and other station/siding references. A separate ANI bridge inventory gives Opón (404.203), La Colorada (423.895) and Caño Jeringa (460.056). These are infrastructure PKs; a bridge reference is its first support, not a passenger boarding point. The table `rail_reference_pk.csv` distinguishes those kinds. The workflow locates them on OSM track paths calibrated against nearby independently mapped stations. It rejects large overall length differences and nonmonotone anchors.

KM19/KM28/KM32/KM38 are local kilometer labels. The 2017 sequence places KM28 before San Juan (PK 354.148) and KM19 after it in the decreasing-PK direction. If local KM labels increase with national PK at 1 km/km, this bounds the unknown local zero between PK 326.148 and 335.148. Export the entire resulting search intervals (not a single verified point); do not use their illustrative midpoints in GTFS. A 2017 article independently confirms the KM32 locality but is about a school motomesa, not the public train timetable.

Puerto Parra municipal historical documents mention COOSEMULFER at 07:00 toward Puerto Berrío and 16:00 toward Barrancabermeja; these are not confirmed current COOPSERCOL services. The document body is older than its Scribd title suggests. Keep separately for research. The municipal aqueduct announcement confirms Campo Gala, Pénjamo and El Rodeo as real localities, not actual boarding points.

## IGAC geographic names and municipality evidence
IGAC's national 1:25,000 toponym layer has over 342,000 points. The workflow downloads the corridor envelope by object IDs and matches only relevant names/aliases, including educational and recreational sites. Each result records its original coordinates, distance to rail, projected track coordinates and source ID. Local KM matches are checked against the previously computed search interval. No point is automatically promoted to a passenger stop.

Martelo Bolívar (2019), UDCA, Table 9 places KM28, KM32 and KM38 within Cimitarra (PK332.000–376.250), rather than the town of Puerto Berrío; this is consistent with the earlier intervals. The table also locates the Barrancabermeja–Puerto Wilches boundary at PK458.800. The CAFABA recreation site is on the road to El Llanito in San Silvestre, not the administrative headquarters. A Pénjamo locality point is available from Mapcarta/OSM but may be too far from the railway to use directly. These sources identify service-area names, not boarding points.

### Independent school-location check
DANE SISE provides georeferenced school records with names and addresses. The importer selects corridor municipalities, matches historical stop names, and reports original and projected coordinates, offsets and kilometer consistency. A school is only a locality clue; even a matching name does not establish a boarding point. IGAC queries are restricted by name to reduce download size. Both optional sources report failures independently, without blocking the established endpoint candidate validation.

## Follow-up: KM28 and passenger geometry
MinTIC Resolución 2752 (10 October 2019), annex locality 5135, gives La Carrilera-KM 28 (Cimitarra) at 6.564857959, -74.1782577. MinCIT lists DIVIPOLA 68190019. Municipal planning distinguishes the road KM28 from railway KM28 and KM32. The official settlement coordinate is projected onto the calibrated rail path and, only if within 500 m and consistent with the earlier bounds, used to narrow a conditional search scenario for the other local kilometer names. The +/-1 km local-zero scenario is not a statistical confidence interval or verified stop; keep the prior broad bounds if the test fails.

Correction to prior geometry interpretation: UIS 2017 printed page 25 explicitly describes the passenger corridor Barrancabermeja–Puerto Berrío as 110 km. The 2023 video RfoFZ0cnN00 describes a Puerto Berrío–Grecia–Puerto Berrío reversal in preparation for the return service, not confirmed passenger movement on the detour. The candidate now uses the direct route to the approximate bridge-area terminal; the Grecia detour remains a separate research geometry. The historical 117 km ANI report is retained as conflicting evidence. Do not treat either terminal position or schedule as verified.

The first IGAC and DANE SISE network queries returned non-JSON and HTTP 403 (Forbidden Bots) respectively in GitHub Actions. Those optional sources are not evidence of a successful import. No bypass attempted.

## Historical southern scenario and northern clues
UIS printed p.26 was checked against the page image. The 16-stop southern sequence, historical departure times and 210-minute duration are preserved in an explicitly archived 2017 reconstruction. Geographic evidence uses mapped stations, calibrated chainage, bridge/siding references and conditional kilometer estimates. The script refuses missing points or out-of-order candidates instead of inventing or reordering stops. Intermediate times are distance-proportional estimates. The historical calendar uses an illustrative full 2017 year, not an asserted exact operating period; there is no public release. The existing current research endpoint feed remains separate.

CAS Resolution DGL 345 (19 May 2023) gives a surveyed CAFABA property discharge point at 7°06'00.62"N, 73°50'49.30"W (the document's E notation is interpreted as west in Colombia). This is not the entrance or rail stop. Instituto Humboldt provides an ecological study bounding box covering Campo Gala and Campo Galán together. Mapcarta gives a Pénjamo locality point. These are projected only for assessing the proximity of the named areas to rail; no passenger stop is inferred. The municipal portal confirms Astilleros school in El Rodeo without coordinates.

## Additional primary evidence and archived Carare scenario
UPIT's first-semester 2026 presentation to the Mesa Estadística de Transporte (PDF page 173, checked against page image) explicitly maps Puerto Berrío–Barrancabermeja as an operating rail corridor. It supports the current existence of the corridor but not departure times, actual stopping pattern or service on other historical routes. ANI's 2019 announcement gives two daily frequencies to García Cadena versus three round trips in the 2017 study; do not silently assume either for 2026.

Barrancabermeja POT Acuerdo 033/2022 printed page 54 lists the protected railway station Pénjamo with cadastral reference 000100050002000; Cuatro Bocas has 000200010001000 / 000100010002000. The 2016 Ruta del Cacao EIA table 3-2 independently confirms both as railway heritage sites. These are stronger historical location leads than the village centroid, but the municipal geographic data portal currently returns a maintenance page. No station parcel geometry acquired. See `heritage_station_refs.csv`.

The archive builder now also reconstructs Carare (UIS-3), with its 10 historical stops on the separately reconstructed R02 shape, 14:00 outbound and 05:00 return on the next day, 180-minute travel duration, and an illustrative 2017 calendar. Both historical ZIPs receive their own MobilityData report; neither is an official public timetable. Archive validation warnings about past service dates should be distinguished from actual data errors.

## Northern corridor and remaining location search
The December 2020 railway technical study (document 45589-2-09-00-GEN-INF-001, Table 32, pp. 70–72, public secondary copy) places the Campo Gala paved road crossing at PK 448.490 and the El Llanito crossing at PK 453.530. The former is a better search anchor for Campo Gala than the ecological bounding box. The latter is not automatically Pénjamo station. The 2020 district development plan, table 10, locates the historical Pénjamo station on the road to El Llanito and describes its disrepair. A business named Rancho Nuevo is listed on the same road, but this alone does not establish a boarding location.

The northern review clips the continuous R03 track to García Cadena (historical 30 km corridor) and records seven approximate source points and three conditional intervals (Represa, Rancho Nuevo, El Rodeo). Pénjamo's locality projection is weak and any interval using it is conditional, not a confirmed geographic bound. No interval midpoint is inserted into a GTFS. The current schedule and permission still require confirmation. Rome2Rio currently lists one daily train in each direction and 248/249-minute estimated durations, but links the historic operator blog, so it is not independent proof of current departures or fare.

The checked southern stop snapshot in `southern_stop_snapshot.csv` preserves the derived candidate positions from successful GitHub Action 49498535369 (2026-12-15) including their source and uncertainty fields. These are historical/research positions, not surveyed or current stops. OSM-derived geometry attribution: OpenStreetMap contributors, ODbL.

Overpass failures are retried; if the live query remains unavailable, the workflow may reuse an unexpired corridor artifact from a previous successful run in this repository. The exact origin is recorded in `osm_source.txt`. A missing or invalid snapshot remains a build failure. This does not claim updated OSM data.

## Northern landmark survey
A May 2021 walking itinerary from Puente Sogamoso to El Llanito identifies the Y de Astilleros junction in vereda El Rodeo where the road diverges from its alignment alongside the railway. It also labels a separate waypoint PK458 and the Astilleros school. No waypoint coordinates were available in the retrieved text. This is a geographically useful lead but does not establish a railway stop or a specific chainage for El Rodeo.

A map link for a restaurant named Rancho Nuevo gives 7.096038, -73.8455478. The alternate Pénjamo gazetteer gives 7.14278, -73.84083. Neither is a passenger boarding point. The new survey projects both onto the northern route, reports whether they fall within the existing conditional intervals, and queries the organization Overpass for road/water intersections and named landmarks. Geometric intersections are not assumed to be accessible level crossings. The optional query records an explicit unavailable status if it fails. No new stops are inserted into the GTFS.

## Rural-area evidence and stop decision review
CNMH publishes DANE-reference polygons of veredas and points of centros poblados, with documented name and geographic fields. The new optional script intersects the northern track with the polygons and identifies mapped level crossings inside each area. It retains all intervals, rather than inventing a centroid boarding point. Dataset vintage is unspecified. GeoNames gives El Astillero at 7.19811, -73.81137; this is a settlement clue, not the Y de Astilleros waypoint. The 2021 walk lists PK458 before Y de Astilleros when travelling south from Puente Sogamoso; this suggests the junction is south of PK458, not a proven constraint on the passenger stop.

Review of run 49500728195: the crossing at route km 6.633 is only 75 m from the Campo Gala reference at km 6.558. It cannot safely be assigned to Rancho Nuevo merely because it falls inside that stop's conditional interval. The restaurant at km 3.516 is inconsistent with historical stop order. Pénjamo remains a locality hypothesis, not a surveyed station. Preserve alternative crossings and unresolved stops; do not generate fake coordinates. The three historical stop names Represa, Rancho Nuevo and El Rodeo remain unresolved.

Current timetable search: the 2023 journey descriptions independently reproduce historical 05:00/13:00 departures, while Rome2Rio still lists approximately 4h08m. Neither verifies December 2026 departures. The original 2024 permit remains outstanding; no additional current route or tariff assumed.

## Operational statistics (Supertransporte)
The public dataset 7atu-2b28 was updated 2026-11-01 and describes rail operations since 2018. A separate workflow queries the operator name COOPSERCOL, verifies the filtered count and exports the source schema, records and municipal origin/destination summaries by date, month and year. Record counts are not necessarily departures and municipal endpoints are not actual boarding positions. Distinct reported dates do not prove full operating calendars. The results are kept as research artifacts and do not automatically modify the GTFS. Direct API queries from the web research tool were unavailable; the GitHub workflow tests public access independently.

First download (run 49505503391): 5,691 records under the exact operator label COOPSERCOL, all load category GENERAL. The metadata also includes cantidad_pasajeros. Two municipal OD pairs (Barrancabermeja–Puerto Berrío and Barrancabermeja–Puerto Parra) each have a daily record throughout 2025 and January–June 2026; no reverse direction is separately reported in these summaries. Latest operation date 2026-06-30, despite the dataset-wide November update. Passenger counts, missing values and positive dates are now separately summarized. Administrative reporting may aggregate both directions; do not treat these rows as scheduled departure counts. 

## Two-route research hypothesis
The historical terminal design document (section 2.2.7, circa 2019; exact publication date not verified) lists a separate 14:00 departure for Puerto Parra and a 130-minute journey. Rome2Rio lists a daily connection with 141/142-minute duration but does not publish an actual departure. The 2020 La Silla Vacía article describes both destinations. These support the historical independent short-turn model, not its current timetable. The combined scenario preserves the coherent 2017 departure/duration assumptions, a provisional daily calendar and the 16 unique shared stops from the southern pattern. Carare is the tenth stop of both routes; the short geometry is clipped to the same point on the longer geometry (checked against the independent Carare archive length). The workflow explicitly downloads the previously validated historical archive, independent of GIS servers. If the artifact expires, the workflow fails until a new reviewed archive is selected. No automatic release or merger integration. Alternative travel times and remaining uncertainties are in two_route_scenario.json.

## Reproducible geometry and operations quality
The versioned southern geometry snapshot is extracted from validated historical archive run 49499203859, artifact 16858529740, with original ZIP SHA-256 values recorded. It retains the full outbound rail geometry and canonical stop positions/distances, plus independent Carare length. Quality checks assert shared stop order, reverse shapes, strictly increasing distances/times, projected stop proximity and daily hypothetical calendar. Stop source and stop-time quality CSVs are exported separately from GTFS. All positions/times remain estimates; passing a geometry check does not verify boarding or service.

Supertransporte quality analysis now includes lifetime OD direction/date, day-of-week and Colombian holiday grouping, zero-passenger dates, wagon records, municipal coordinate comparison and paired daily passenger correlation. A fixed December 2026 extraction baseline is used for comparison; the workflow runs monthly and produces a dated research artifact without changing GTFS automatically. Historical directional reporting changed, and counts are not trips. Zero passenger wagons on some positive-passenger records means the wagon field is not a reliable count of active vehicles. No current fare or confirmed new departure times were obtained in the latest search; keep historic assumptions and omit fares pending evidence.
