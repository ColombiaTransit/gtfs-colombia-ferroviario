"""Build the 2026–27 PazdelRío Christmas excursions using reviewed OSM geometry."""
import argparse
import csv
import io
import json
import math
from datetime import date
from itertools import accumulate, pairwise
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


ROOT = Path(__file__).resolve().parent
VERSION = "navidad-2026"
AGENCY = "pazdelrio"


def meters(a, b):
    lon_a, lat_a = a
    lon_b, lat_b = b
    latitude = math.radians((lat_a + lat_b) / 2)
    return 111_195 * math.hypot((lon_b - lon_a) * math.cos(latitude), lat_b - lat_a)


def read_shapes():
    snapshot = json.loads((ROOT / "rail_shapes.geojson").read_text(encoding="utf-8"))
    segments = {
        feature["properties"]["segment_id"]: feature["geometry"]["coordinates"]
        for feature in snapshot["features"]
    }
    first = segments["nazareth_corrales"]
    second = segments["corrales_paz-de-rio"]
    if first[-1] != second[0]:
        raise ValueError("The reviewed rail segments must connect at Corrales.")

    outbound = first + second[1:]
    return {
        "corrales": (first + first[-2::-1], {"corrales": len(first) - 1}),
        "paz-de-rio": (
            outbound + outbound[-2::-1],
            {"paz-de-rio": len(outbound) - 1, "corrales": 2 * len(outbound) - len(first) - 1},
        ),
    }


def build(output):
    data = json.loads((ROOT / "services.json").read_text(encoding="utf-8"))
    dates = [date.fromisoformat(day) for day in data["closed_dates"]]
    end = date.fromisoformat(data["end_date"])
    start = min(date.fromisoformat(circuit["start_date"]) for circuit in data["circuits"])
    booking_note = "Excursión de ida y vuelta con reserva. Embarque en Nazareth."
    tables = {
        "agency.txt": [["agency_id", "agency_name", "agency_url", "agency_timezone", "agency_lang"],
                       [AGENCY, "Acerías Paz del Río", data["operator_url"], "America/Bogota", "es"]],
        "routes.txt": [["route_id", "agency_id", "route_short_name", "route_long_name", "route_type", "route_desc", "route_url"]],
        "stops.txt": [["stop_id", "stop_name", "stop_lat", "stop_lon", "stop_desc"]],
        "trips.txt": [["route_id", "service_id", "trip_id", "trip_headsign", "shape_id"]],
        "calendar.txt": [["service_id", "monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday", "start_date", "end_date"]],
        "calendar_dates.txt": [["service_id", "date", "exception_type"]],
        "stop_times.txt": [["trip_id", "arrival_time", "departure_time", "stop_id", "stop_sequence",
                            "pickup_type", "drop_off_type", "timepoint", "shape_dist_traveled"]],
        "shapes.txt": [["shape_id", "shape_pt_lat", "shape_pt_lon", "shape_pt_sequence", "shape_dist_traveled"]],
        "feed_info.txt": [["feed_publisher_name", "feed_publisher_url", "feed_lang", "feed_start_date", "feed_end_date",
                           "feed_version", "feed_contact_url"],
                          ["ColombiaTransit", "https://colombiatransit.co/", "es", start.strftime("%Y%m%d"),
                           end.strftime("%Y%m%d"), VERSION, "https://github.com/ColombiaTransit/gtfs-colombia-ferroviario/issues"]],
        "attributions.txt": [["attribution_id", "organization_name", "is_producer", "attribution_url"],
                             ["osm", "OpenStreetMap contributors", 1, "https://www.openstreetmap.org/copyright"]],
    }

    for stop_id, (name, lat, lon) in data["stops"].items():
        description = "Embarque y regreso de la excursión." if stop_id == "nazareth" else "Parada de la excursión."
        tables["stops.txt"].append([stop_id, name, lat, lon, description])

    shape_distances = {}
    for shape_id, (points, excursion) in read_shapes().items():
        distances = list(accumulate((meters(a, b) for a, b in pairwise(points)), initial=0))
        if not all(a < b for a, b in pairwise(distances)):
            raise ValueError(f"{shape_id}: consecutive geometry points must be distinct.")
        for seq, ((lon, lat), traveled) in enumerate(zip(points, distances, strict=True), 1):
            tables["shapes.txt"].append([shape_id, lat, lon, seq, round(traveled, 3)])
        shape_distances[shape_id] = (
            [(stop_id, distances[index]) for stop_id, index in excursion.items()], distances[-1]
        )

    for circuit in data["circuits"]:
        service = circuit["id"]
        begin = date.fromisoformat(circuit["start_date"])
        active_weekdays = circuit["weekdays"]
        shape_id = circuit["shape"]
        name = circuit["name"]
        tables["routes.txt"].append([service, AGENCY, "", name, 2, booking_note, data["ticket_url"]])
        tables["trips.txt"].append([service, service, service, name, shape_id])
        tables["calendar.txt"].append([
            service, *(int(day in active_weekdays) for day in range(7)), begin.strftime("%Y%m%d"), end.strftime("%Y%m%d")
        ])
        for day in dates:
            if begin <= day <= end and day.weekday() in active_weekdays:
                tables["calendar_dates.txt"].append([service, day.strftime("%Y%m%d"), 2])

        intermediate, total_distance = shape_distances[shape_id]
        rows = [("nazareth", circuit["departure"], 0, 1, 1, 0)]
        rows.extend((stop, "", 1, 1, 0, traveled) for stop, traveled in intermediate)
        rows.append(("nazareth", circuit["return_arrival"], 1, 0, 1, total_distance))
        for seq, (stop, time, pickup, dropoff, timepoint, traveled) in enumerate(rows, 1):
            tables["stop_times.txt"].append([service, time, time, stop, seq, pickup, dropoff, timepoint, round(traveled, 3)])

    output.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(output, "w", ZIP_DEFLATED) as archive:
        for name, rows in tables.items():
            stream = io.StringIO()
            csv.writer(stream, lineterminator="\n").writerows(rows)
            archive.writestr(name, stream.getvalue())
    print(f"Built {output}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "dist" / "pazdelrio-navidad.gtfs.zip")
    build(parser.parse_args().output)
