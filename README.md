# Karachi Smart Route Finder

A beginner-friendly route-finding project for Karachi. The C++17 core builds a graph from road data and finds routes with Dijkstra or A*. A Python/Tkinter GUI displays the route on an OpenStreetMap basemap.

**Team:** Naresh Kumar (25K-2501) · Rubas Gohar (25K-2539) · Muhammad Bin Shayan (25K-2519)

---

## Current status

- The C++17 core loads CSV road data and implements Dijkstra and A* route searches.
- The Tkinter GUI connects to the C++ process for route search, algorithm comparison, and blocking or reopening roads.
- The searchable start and destination fields include mapped OSM-named locations and named roads, not only the original 46 demo destinations.
- The GUI uses the imported Karachi-area OpenStreetMap road network when its CSV files are present. Otherwise it falls back to the original draft dataset.
- CMake builds the application and tests.

> **Data limits:** The road network is derived from OpenStreetMap data downloaded from Geofabrik. The original destination coordinates are approximate and are snapped to nearby mapped road nodes. Estimated travel time uses broad road-class speeds; the project has no live traffic, turn restrictions, or guaranteed road completeness. Do not use it for safety-critical or real-world navigation.

---

## Run the GUI

```bash
cmake -S . -B build
cmake --build build --config Release
ctest --test-dir build -C Release --output-on-failure
python gui/main.py           # Windows: python gui\main.py
```

The GUI starts the C++ engine automatically. If it has not been built, the window explains how to build it. The GUI itself uses only standard-library Tkinter.

## Geofabrik road data

The current Karachi graph was generated from Geofabrik's [Pakistan OpenStreetMap extract](https://download.geofabrik.de/asia/pakistan.html). The imported CSV files are included in `data/karachi_osm/`; the full Pakistan PBF is not included because it is about 150 MB.

To refresh or rebuild the Karachi CSV data:

```bash
python -m pip install -r requirements-data.txt
python tools/import_geofabrik_karachi.py data/osm-source/pakistan-latest.osm.pbf
```

Download the latest PBF from Geofabrik first and save it at that path. The importer filters driveable roads to the configured Karachi-area bounds, keeps one-way direction and road names, splits the network at intersections, and stores each road segment's geometry. Search suggestions include named road junctions and named roads; choosing a road name routes to a representative junction on that road. See [data/OSM_ATTRIBUTION.md](data/OSM_ATTRIBUTION.md) for attribution, license, and data limitations.

<details>
<summary>🔍 What does the data check verify? Click here</summary>

The data checker validates CSV structure and verifies that road distances are not shorter than the straight-line distances between their endpoints. It does not verify completeness or current real-world conditions.

</details>

<details>
<summary>📄 CSV format</summary>

```
places.csv:  id,name,category,latitude,longitude
roads.csv:   from,to,road_name,distance_km,type,oneway[,geometry]
```

- No commas inside a field. Lines starting with `#` are comments.
- Roads use place **names** in `from` and `to`.
- `type` is `street`, `main` or `expressway` (assumed speeds 25, 40 and 60 km/h, not live traffic).
- `oneway` is `yes` or `no`.
- `geometry` is an optional semicolon-separated sequence of `latitude:longitude` points.
- Road distance must not be shorter than the straight line between its endpoint nodes (required by the A* heuristic).

More in [data/OSM_ATTRIBUTION.md](data/OSM_ATTRIBUTION.md).

</details>

---

## 📚 Read these

| File | What is in it |
|------|---------------|
| [PRD.md](PRD.md) | what we are building, goals, features, risks |
| [DESIGN.md](DESIGN.md) | data structures, graph, algorithms and GUI protocol |
| [IMPLEMENTATION.md](IMPLEMENTATION.md) | project phases and tasks |
| [SETUP.md](SETUP.md) | install and build on your laptop |
| [GUI_DESIGN.md](GUI_DESIGN.md) | GUI layout and behavior |
| [data/OSM_ATTRIBUTION.md](data/OSM_ATTRIBUTION.md) | OSM attribution, license, and data limitations |

## 📁 Folders

```
app/      C++ program and --serve protocol
core/     graph, data structures, CSV loading and route algorithms
data/     imported Karachi OSM graph and original draft data
gui/      Tkinter app and C++ backend client
tests/    C++ tests
tools/    OSM importer and draft-data generator
```

## Implementation sequence

```mermaid
flowchart LR
    A[Import OSM road data] --> B[C++ graph and data structures]
    B --> C[Dijkstra and A*]
    C --> D[Route protocol and blocked roads]
    D --> E[Python GUI]
    E --> F[Tests and verification]
```
