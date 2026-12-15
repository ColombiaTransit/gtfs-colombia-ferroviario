# Seasonal tourist rail

The Bogotá and Boyacá December 2026 release uses a reviewed OpenStreetMap snapshot from [validation run 49589711698](https://github.com/ColombiaTransit/gtfs-colombia-ferroviario/actions/runs/49589711698). Both feeds were generated along connected railway geometry. The release builder can reproduce these shapes without a live Overpass query. Geometry attribution: OpenStreetMap contributors, ODbL 1.0.

## Tren de la Vida y la Esperanza (Acerías Paz del Río)

The [official ticket listing](https://www.ticketsgyp.com/events/tren-de-la-vida-y-la-esperanza-boyaca-magica-navidad-sobre-rieles-2026-12-08-16-30-00-0500) confirms boarding at Estación Nazareth, Carrera 3, Nobsa, the three operating patterns and no service on December 25 or January 1.

| Pattern | Season and days | Depart–return |
| --- | --- | --- |
| Luz de Boyacá, via Corrales | Dec 8–Jan 10, Mon/Wed/Thu/Sat/Sun | 19:45–22:45 |
| Circuito completo, via Paz de Río and Corrales | Dec 8–Jan 10, Tue/Fri | 16:30–22:15 |
| Se ilumina Corrales | Dec 16–Jan 10, Mon/Wed/Thu/Sat/Sun | 16:30–19:15 |

The [operator's portfolio](https://www.pazdelrio.com.co/wp-content/uploads/2025/10/portafolio_tren.pdf) names Nazareth and Belencito separately. UPIT infrastructure [review artifact 16878511521](https://github.com/ColombiaTransit/gtfs-colombia-ferroviario/actions/artifacts/16878511521) contains track object 889, Belencito–Paz del Río, but the UPIT station layer has no name match for Nazareth, Corrales or Paz del Río. The [regional itinerary](https://situr.boyaca.gov.co/wp-content/uploads/2025/04/Minuto-a-Minuto-Tren-turistico-de-Boyaca-Semana-santa.pdf) identifies Corrales and Paz del Río as railway stops. The [seasonal feed](../../feeds/pazdelrio/) now uses the identified Nazareth boarding point and connected OSM shapes. Intermediate times remain unpublished. See the [seasonal release](https://github.com/ColombiaTransit/gtfs-colombia-ferroviario/releases/tag/pazdelrio-navidad-2026).
