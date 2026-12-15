# Tren Turístico Las Flores – Barranquilla

Experimental, assumption-based static GTFS feed for the Las Flores–Puerto Mocho tourist tram.

**Important:** departure times are modeled, not an official published timetable. The 20-minute headway is based on a visitor report, and the 10-minute travel time is based on Quilla Life. Two concurrently operating trains are assumed. The modeled feed includes the TaQui-reported 17:30 return from Puerto Mocho.

## Build

```sh
pip install -r requirements.txt
python scripts/build_gtfs.py
```

The [central rail workflow](../../.github/workflows/rail-release.yml) validates and publishes [gtfs-tren-las-flores.zip](https://github.com/ColombiaTransit/gtfs-colombia-ferroviario/releases/latest/download/gtfs-tren-las-flores.zip). The original project and release history are at [Gtfs-Barranquilla-tren-las-flores](https://github.com/ColombiaTransit/Gtfs-Barranquilla-tren-las-flores).

See [research register](docs/research-register.md) for sources, verification status and open issues. Review the mostly static source data a few times per year.

## Sources

- [Municipality](https://barranquilla.gov.co/mi-barranquilla/listo-el-tren-de-las-flores-pronto-rodara-hasta-la-playa-de-puerto-mocho-alcalde-char)
- [TaQui](https://www.taqui-co.com/trenpuertomocho)
- [Quilla Life](https://quillalife.com/experiencias/tren-turistico-las-flores/)
- [Visitor video](https://www.tiktok.com/@viajandosinbarreras/video/7570492238229277973)
- OSM geometry (ODbL), retrieved 2026-11-06.
