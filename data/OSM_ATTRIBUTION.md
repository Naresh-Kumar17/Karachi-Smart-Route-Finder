# OpenStreetMap road data

The road graph in `karachi_osm/places.csv` and `karachi_osm/roads.csv` is derived
from OpenStreetMap data downloaded from Geofabrik's Pakistan extract:

- Source: <https://download.geofabrik.de/asia/pakistan.html>
- Extract snapshot: 2026-10-20
- Downloaded: 2026-10-21
- Imported coverage: Karachi-area bounding box (24.73-25.09 N, 66.92-67.36 E)

© OpenStreetMap contributors. OpenStreetMap data is available under the Open
Database License (ODbL) 1.0: <https://www.openstreetmap.org/copyright>.
The imported road database is an adaptation of that data and is provided under
the ODbL. Keep this attribution and license information when redistributing
the derived dataset.

The full Geofabrik PBF file is not included in this repository. Download a
current copy and run `tools/import_geofabrik_karachi.py` to regenerate the CSV
files. See `README.md` for the command.

## Limitations

- The graph includes mapped driveable road classes within the configured bounds.
- One-way tags, road names, and OSM road geometry are imported where present.
- Search includes named OSM road junctions and road names. A road-name result uses a representative junction on that road.
- Existing approximate project destinations are snapped to nearby mapped road
  nodes; the snap distances are reported by the importer.
- Estimated travel time uses generic speeds based on road class. It is not
  based on live traffic or a full speed-limit profile.
- Turn restrictions, conditional access rules, and every local road may not be
  represented. Check route results before relying on them.
