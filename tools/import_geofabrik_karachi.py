"""Convert a Geofabrik Pakistan OSM extract into the route finder CSV format."""

import argparse
import csv
import math
from collections import Counter
from pathlib import Path

import osmium


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PLACES = ROOT / "data" / "places.csv"
DEFAULT_OUTPUT = ROOT / "data" / "karachi_osm"
BOUNDS = (24.73, 66.92, 25.09, 67.36)
ROAD_CLASSES = {
    "motorway",
    "motorway_link",
    "trunk",
    "trunk_link",
    "primary",
    "primary_link",
    "secondary",
    "secondary_link",
    "tertiary",
    "tertiary_link",
    "unclassified",
    "residential",
    "living_street",
    "service",
    "road",
}
DENIED_ACCESS = {"no", "private"}


def distance_km(first, second):
    earth_radius_km = 6371.0
    first_lat = math.radians(first[0])
    second_lat = math.radians(second[0])
    delta_lat = second_lat - first_lat
    delta_lon = math.radians(second[1] - first[1])
    value = (
        math.sin(delta_lat / 2) ** 2
        + math.cos(first_lat)
        * math.cos(second_lat)
        * math.sin(delta_lon / 2) ** 2
    )
    return earth_radius_km * 2 * math.atan2(math.sqrt(value), math.sqrt(1 - value))


def safe_text(value):
    return " ".join(value.replace(",", " ").replace("|", " ").replace(";", " ").split())


def load_named_places(path):
    places = []
    with path.open(encoding="utf-8", newline="") as source:
        rows = (line for line in source if line.strip() and not line.lstrip().startswith("#"))
        for row in csv.DictReader(rows):
            places.append(
                {
                    "name": row["name"],
                    "category": row["category"],
                    "latitude": float(row["latitude"]),
                    "longitude": float(row["longitude"]),
                }
            )
    return places


def is_drivable(way):
    road_class = way.tags.get("highway", "")
    if road_class not in ROAD_CLASSES:
        return False
    if way.tags.get("access", "").casefold() in DENIED_ACCESS:
        return False
    if way.tags.get("motor_vehicle", "").casefold() in DENIED_ACCESS:
        return False
    return True


def road_type(road_class):
    if road_class.startswith("motorway"):
        return "expressway"
    if road_class in {"trunk", "trunk_link", "primary", "primary_link", "secondary", "secondary_link"}:
        return "main"
    return "street"


def road_name(tags):
    name = safe_text(tags.get("name", "") or tags.get("ref", ""))
    return name or f"Unnamed {tags.get('highway', 'road').replace('_', ' ')} road"


class LocalNodeHandler(osmium.SimpleHandler):
    def __init__(self, bounds):
        super().__init__()
        self.south, self.west, self.north, self.east = bounds
        self.nodes = {}
        self.node_names = {}

    def node(self, node):
        if not node.location.valid():
            return
        latitude = node.location.lat
        longitude = node.location.lon
        if self.south <= latitude <= self.north and self.west <= longitude <= self.east:
            self.nodes[node.id] = (latitude, longitude)
            name = safe_text(node.tags.get("name", ""))
            if name:
                self.node_names[node.id] = name


class RoadWayHandler(osmium.SimpleHandler):
    def __init__(self, local_nodes):
        super().__init__()
        self.local_nodes = local_nodes
        self.fragments = []

    def way(self, way):
        if not is_drivable(way):
            return

        fragments = []
        current = []
        for node in way.nodes:
            if node.ref in self.local_nodes:
                if not current or current[-1] != node.ref:
                    current.append(node.ref)
            else:
                if len(current) > 1:
                    fragments.append(current)
                current = []
        if len(current) > 1:
            fragments.append(current)
        if not fragments:
            return

        tags = dict(way.tags)
        reverse = tags.get("oneway", "").casefold() == "-1"
        one_way = (
            tags.get("oneway", "").casefold() in {"yes", "true", "1", "-1"}
            or tags.get("junction", "").casefold() == "roundabout"
        ) and tags.get("oneway", "").casefold() != "no"
        for fragment in fragments:
            if reverse:
                fragment.reverse()
            self.fragments.append((fragment, tags, one_way))


def nearest_node(place, node_ids, node_locations, max_distance_km):
    best_id = None
    best_distance = float("inf")
    for node_id in node_ids:
        distance = distance_km(
            (place["latitude"], place["longitude"]),
            node_locations[node_id],
        )
        if distance < best_distance:
            best_id = node_id
            best_distance = distance
    if best_id is None or best_distance > max_distance_km:
        raise ValueError(
            f"No road node within {max_distance_km:.1f} km of {place['name']}"
        )
    return best_id, best_distance


def write_csv(path, header, rows):
    with path.open("w", encoding="utf-8", newline="") as destination:
        destination.write(
            "# OpenStreetMap data from Geofabrik; see ../OSM_ATTRIBUTION.md.\n"
        )
        writer = csv.writer(destination, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


def convert(source, place_file, output, max_snap_km):
    source = Path(source)
    place_file = Path(place_file)
    output = Path(output)
    if not source.is_file():
        raise FileNotFoundError(f"OSM PBF extract not found: {source}")

    print("Reading Karachi-area node coordinates…", flush=True)
    nodes = LocalNodeHandler(BOUNDS)
    nodes.apply_file(str(source))
    print(f"Collected {len(nodes.nodes):,} local OSM nodes.", flush=True)

    print("Reading driveable road ways…", flush=True)
    ways = RoadWayHandler(nodes.nodes)
    ways.apply_file(str(source))
    if not ways.fragments:
        raise ValueError("No driveable road ways were found inside the Karachi bounds.")

    way_node_count = Counter()
    road_node_ids = set()
    for refs, _, _ in ways.fragments:
        way_node_count.update(set(refs))
        road_node_ids.update(refs)

    named_places = load_named_places(place_file)
    aliases = {}
    alias_distances = {}
    used_nodes = set()
    for place in named_places:
        place_latitude = place["latitude"]
        place_longitude = place["longitude"]
        longitude_scale = math.cos(math.radians(place_latitude))
        nearest_id = None
        nearest_squared_distance = float("inf")
        for node_id in road_node_ids:
            if node_id in used_nodes:
                continue
            latitude, longitude = nodes.nodes[node_id]
            delta_latitude = latitude - place_latitude
            delta_longitude = (longitude - place_longitude) * longitude_scale
            squared_distance = delta_latitude * delta_latitude + delta_longitude * delta_longitude
            if squared_distance < nearest_squared_distance:
                nearest_id = node_id
                nearest_squared_distance = squared_distance

        if nearest_id is None:
            raise ValueError(
                f"No unused road node was found for {place['name']}"
            )
        node_id = nearest_id
        distance = distance_km(
            (place_latitude, place_longitude),
            nodes.nodes[node_id],
        )
        if distance > max_snap_km:
            raise ValueError(
                f"No unused road node within {max_snap_km:.1f} km of {place['name']}"
            )
        aliases[node_id] = place
        alias_distances[place["name"]] = distance
        used_nodes.add(node_id)

    junctions = {
        refs[0] for refs, _, _ in ways.fragments
    } | {
        refs[-1] for refs, _, _ in ways.fragments
    }
    junctions.update(node_id for node_id, count in way_node_count.items() if count > 1)
    junctions.update(aliases)

    segments = []
    for refs, tags, one_way in ways.fragments:
        anchor = refs[0]
        previous = anchor
        length_km = 0.0
        shape = [nodes.nodes[anchor]]
        for node_id in refs[1:]:
            length_km += distance_km(nodes.nodes[previous], nodes.nodes[node_id])
            shape.append(nodes.nodes[node_id])
            previous = node_id
            if node_id not in junctions:
                continue
            if anchor != node_id and length_km > 0:
                segments.append(
                    (
                        anchor,
                        node_id,
                        road_name(tags),
                        length_km,
                        road_type(tags.get("highway", "")),
                        one_way,
                        ";".join(
                            f"{latitude:.7f}:{longitude:.7f}"
                            for latitude, longitude in shape
                        ),
                    )
                )
            anchor = node_id
            length_km = 0.0
            shape = [nodes.nodes[node_id]]

    if not segments:
        raise ValueError("No road segments could be generated from the downloaded extract.")

    place_node_ids = sorted(junctions, key=lambda node_id: (node_id not in aliases, node_id))
    place_ids = {node_id: index for index, node_id in enumerate(place_node_ids)}
    used_names = set()
    place_rows = []
    for node_id in place_node_ids:
        if node_id in aliases:
            name = safe_text(aliases[node_id]["name"])
            category = safe_text(aliases[node_id]["category"])
        else:
            osm_name = safe_text(nodes.node_names.get(node_id, ""))
            name = osm_name or f"Junction {node_id}"
            category = "osm_place" if osm_name else "junction"
        if name.casefold() in used_names:
            name = f"{name} ({node_id})"
        used_names.add(name.casefold())
        latitude, longitude = nodes.nodes[node_id]
        place_rows.append(
            (place_ids[node_id], name, category, f"{latitude:.7f}", f"{longitude:.7f}")
        )

    road_rows = []
    for from_node, to_node, name, length_km, kind, one_way, geometry in segments:
        if from_node not in place_ids or to_node not in place_ids:
            continue
        road_rows.append(
            (
                place_rows[place_ids[from_node]][1],
                place_rows[place_ids[to_node]][1],
                name,
                f"{length_km:.7f}",
                kind,
                "yes" if one_way else "no",
                geometry,
            )
        )
    if not road_rows:
        raise ValueError("Generated road segments do not connect any graph vertices.")

    output.mkdir(parents=True, exist_ok=True)
    write_csv(
        output / "places.csv",
        ("id", "name", "category", "latitude", "longitude"),
        place_rows,
    )
    write_csv(
        output / "roads.csv",
        ("from", "to", "road_name", "distance_km", "type", "oneway", "geometry"),
        road_rows,
    )

    print(
        f"Created {len(place_rows):,} graph nodes and {len(road_rows):,} road segments "
        f"under {output}."
    )
    print("Place snaps to nearest road node:")
    for name, distance in alias_distances.items():
        print(f"  {name}: {distance * 1000:.0f} m")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pbf", type=Path, help="Geofabrik Pakistan .osm.pbf extract")
    parser.add_argument("--places", type=Path, default=DEFAULT_PLACES)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--max-snap-km", type=float, default=2.5)
    arguments = parser.parse_args()
    if arguments.max_snap_km <= 0:
        parser.error("--max-snap-km must be positive")
    convert(arguments.pbf, arguments.places, arguments.output, arguments.max_snap_km)


if __name__ == "__main__":
    main()
