import csv
import math
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PLACES_FILE = ROOT / "data" / "places.csv"
ROADS_FILE = ROOT / "data" / "roads.csv"


def straight_line_km(first, second):
    earth_radius_km = 6371.0
    first_lat = math.radians(first[0])
    second_lat = math.radians(second[0])
    delta_lat = math.radians(second[0] - first[0])
    delta_lon = math.radians(second[1] - first[1])
    value = (
        math.sin(delta_lat / 2) ** 2
        + math.cos(first_lat)
        * math.cos(second_lat)
        * math.sin(delta_lon / 2) ** 2
    )
    return 2 * earth_radius_km * math.asin(math.sqrt(value))


def main():
    with PLACES_FILE.open(encoding="utf-8", newline="") as source:
        places = list(csv.DictReader(line for line in source if not line.startswith("#")))

    links = []
    for index in range(len(places) - 1):
        links.append((index, index + 1))
    for index in range(40):
        links.append((index, index + 2))
    for index in range(25):
        links.append((index, index + 3))

    links.extend(
        (
            (0, 8),
            (3, 14),
            (6, 20),
            (8, 24),
            (10, 28),
            (12, 18),
            (14, 23),
            (17, 26),
            (19, 25),
            (21, 30),
            (24, 33),
            (28, 38),
        )
    )
    if len(links) != 122:
        raise ValueError(f"Expected 122 draft links, created {len(links)}")

    with ROADS_FILE.open("w", encoding="utf-8", newline="") as output:
        output.write(
            "# DRAFT: generated connector links and estimated distances; not verified real roads.\n"
        )
        writer = csv.writer(output, lineterminator="\n")
        writer.writerow(("from", "to", "road_name", "distance_km", "type", "oneway"))
        for road_id, (from_id, to_id) in enumerate(links):
            first = places[from_id]
            second = places[to_id]
            first_position = (float(first["latitude"]), float(first["longitude"]))
            second_position = (float(second["latitude"]), float(second["longitude"]))
            distance = straight_line_km(first_position, second_position) * 1.35 + 0.2
            road_type = ("street", "main", "expressway")[road_id % 3]
            one_way = "yes" if road_id % 11 == 0 else "no"
            writer.writerow(
                (
                    first["name"],
                    second["name"],
                    f"Draft Connector {road_id + 1:03}",
                    f"{distance:.2f}",
                    road_type,
                    one_way,
                )
            )

    print(f"Wrote {len(links)} clearly marked draft roads to {ROADS_FILE}")


if __name__ == "__main__":
    main()
