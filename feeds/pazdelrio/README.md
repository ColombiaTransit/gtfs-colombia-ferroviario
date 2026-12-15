# Tren de la Vida y la Esperanza

Seasonal GTFS for the Christmas 2026–27 excursions operated by Acerías Paz del Río. The [ticket seller](https://www.ticketsgyp.com/events/tren-de-la-vida-y-la-esperanza-boyaca-magica-navidad-sobre-rieles-2026-12-08-16-30-00-0500) publishes three round trips from Estación Nazareth, Carrera 3, Nobsa. There is no service on December 25 or January 1.

| Circuit | Excursion stops | Operating days | Depart–return in Nazareth |
| --- | --- | --- | --- |
| Luz de Boyacá | Corrales | Mon, Wed, Thu, Sat, Sun from Dec 8 through Jan 10 | 19:45–22:45 |
| Circuito completo | Paz de Río, Corrales | Tue, Fri from Dec 8 through Jan 10 | 16:30–22:15 |
| Se ilumina Corrales | Corrales | Mon, Wed, Thu, Sat, Sun from Dec 16 through Jan 10 | 16:30–19:15 |

The GTFS models a reservation-based round trip. Excursion stops have no independent pickup or drop-off. Exact intermediate stop times are unpublished and left blank. The longer trip passes Corrales on the outward journey and includes the advertised excursion stop there on the return.

## Geometry

- [Nazareth](https://www.google.com/maps/@5.76465,-72.89203,19z): ticket seller's Carrera 3 boarding point matched to the named map pin and access visible in satellite imagery. The stop position is approximately 9 m from [OSM rail way 946578966](https://www.openstreetmap.org/way/946578966).
- [Corrales](https://www.openstreetmap.org/way/1017227981): named station building; coordinates use the nearby railway station point in the [ANLA reference inventory](https://www.anla.gov.co/documentos/ciudadania/03_partic_ciudadana/aud-pub/EIA/cor15/Capitulo-5/5.3.1%20Medio%20Socioeconomico/Capitulo%205.3.3%20Componente%20Espacial_Vo.pdf#page=13).
- [Paz de Río](https://www.google.com/maps/@5.98624,-72.74669,19z): map pin named Estación del Tren de Paz del Río and the station building immediately west of the rail, near the [Peña Blanca station node](https://www.openstreetmap.org/node/1193619909). The location is used only as an excursion stop.

The two connected OpenStreetMap segments total about 12.6 km from Nazareth to Corrales and 36.6 km from Nazareth to Paz de Río. They are stored in `rail_shapes.geojson` with their OSM way IDs. OpenStreetMap contributors, ODbL 1.0.

Run `python build_gtfs.py` to rebuild from the snapshots. [Download the validated GTFS](https://github.com/ColombiaTransit/gtfs-colombia-ferroviario/releases/download/pazdelrio-navidad-2026/pazdelrio-navidad.gtfs.zip).
