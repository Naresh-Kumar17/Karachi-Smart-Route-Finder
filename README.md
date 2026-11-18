<div align="center">

# 🗺️ Karachi Smart Route Finder

### Find a route. Understand the algorithm. See the journey.

**A C++ graph-based route planner for Karachi, with a Python desktop interface and OpenStreetMap data.**

<br>

![C++17](https://img.shields.io/badge/C%2B%2B-17-00599C?style=for-the-badge&logo=cplusplus&logoColor=white)
![Python](https://img.shields.io/badge/Python-Tkinter-3776AB?style=for-the-badge&logo=python&logoColor=white)
![CMake](https://img.shields.io/badge/Build-CMake-064F8C?style=for-the-badge&logo=cmake&logoColor=white)
![Map data](https://img.shields.io/badge/Map-OpenStreetMap-7EBC6F?style=for-the-badge&logo=openstreetmap&logoColor=white)

<br>

[🚀 Run the app](#-get-started) ·
[✨ Explore features](#-what-you-can-do) ·
[🧠 Learn the C++](CPP_CODE_WALKTHROUGH.md) ·
[📄 Project report](Karachi_Smart_Route_Finder_Project_Report.docx) ·
[🎤 Presentation](Karachi_Smart_Route_Finder_Presentation.pptx)

</div>

---

<details open>
<summary><strong>🧭 Start here — project at a glance</strong></summary>
<br>

Pick a start and destination, choose what “best route” means, and let the C++ engine search the Karachi road graph.

| Choose | What the engine tries to minimize |
|:--|:--|
| **Shortest distance** | Total road length |
| **Estimated fastest** | Estimated travel time from broad road-class speeds |

The desktop app can display the route on an OpenStreetMap basemap. It can also compare Dijkstra with A*, show route details, and recalculate after a road is blocked.

> [!IMPORTANT]
> This is an academic demonstration, **not a live navigation service**. It has no live traffic or guaranteed road completeness. In particular, the current A* heuristic needs further validation for fastest-time routing; see [Known limits](#-known-limits).

</details>

## ✨ What you can do

<table>
<tr>
<td width="50%">

### 🛣️ Plan routes
- Search mapped places and named roads
- Choose shortest-distance or estimated-fastest mode
- Select Dijkstra or A*
- See route distance, estimated time, and directions

</td>
<td width="50%">

### 🔎 Explore the network
- View the route over OpenStreetMap tiles
- Compare both search algorithms
- Block or reopen road segments
- Inspect disconnected road regions and redraw only map-visible features
- Recalculate when the road network changes

</td>
</tr>
<tr>
<td>

### 🧩 Learn the DSA
- Graph stored with adjacency lists
- Custom dynamic array, chained hash table, and binary min-heap
- Stack-based route reconstruction and Trie-based location autocomplete
- R-tree map visibility queries, disjoint-set connectivity, and an LRU route cache
- C++ does the route search; Python presents it

</td>
<td>

### 📍 Use Karachi road data
- Geofabrik/OpenStreetMap-derived graph
- **188,827** graph places
- **276,188** road segments
- Road names, one-way flags, and geometry where mapped

</td>
</tr>
</table>

## 🚀 Get started

### 1. Build the C++ engine

From the repository root, run:

```powershell
cmake -S . -B build
cmake --build build --config Release
```

### 2. Run the tests

```powershell
ctest --test-dir build -C Release --output-on-failure
```

### 3. Launch the desktop app

```powershell
python gui\main.py
```

The GUI starts the C++ engine automatically. It uses the included Karachi OSM-derived graph when its CSV files are present; otherwise, it falls back to the smaller draft graph.

<details>
<summary><strong>🧪 Check the imported road data</strong></summary>
<br>

With the Visual Studio Release build:

```powershell
build\Release\route_finder.exe --check-data data\karachi_osm\places.csv data\karachi_osm\roads.csv
```

The checker validates the CSV graph and verifies that a road segment is not shorter than the straight-line distance between its endpoint locations. **It does not verify** that every road, turn restriction, or access rule is complete or current.

</details>

<details>
<summary><strong>🔄 Rebuild the map data from a Geofabrik extract</strong></summary>
<br>

The imported CSV graph is included. The larger source PBF is not included. To regenerate the graph, download a Pakistan extract from [Geofabrik](https://download.geofabrik.de/asia/pakistan.html), then install the importer dependency and run:

```powershell
python -m pip install -r requirements-data.txt
python tools\import_geofabrik_karachi.py data\osm-source\pakistan-latest.osm.pbf
```

The importer filters the road network to its configured Karachi-area bounds and writes CSV data under `data\karachi_osm\`.

</details>

## 🧠 How the route finder works

```mermaid
flowchart LR
    A["OSM-derived CSV"] --> B["CSV loader"]
    B --> C["C++ graph"]
    C --> D{"Route search"}
    D --> E["Dijkstra"]
    D --> F["A*"]
    E --> G["Route + cost"]
    F --> G
    G --> H["Python / Tkinter GUI"]
    H --> I["Map + directions"]
```

1. **Load:** the C++ CSV loader validates places and roads.
2. **Model:** the graph stores each place and its direct road connections.
3. **Search:** the selected algorithm finds a route using distance or estimated time as its cost.
4. **Reconstruct:** parent records are followed back and a stack puts the route in travel order.
5. **Display:** the GUI receives the result through a simple line-based C++ protocol.

<details>
<summary><strong>⚙️ Data structures and complexity</strong></summary>
<br>

| Structure / operation | Purpose | Typical cost |
|:--|:--|:--|
| Adjacency-list graph | Stores places and connected roads | `O(V + E)` storage |
| Custom hash table | Finds a place ID by normalized name | `O(1)` average lookup |
| Custom binary min-heap | Selects the next lowest-priority place | `O(log V)` push/pop |
| Trie | Finds word-prefix autocomplete candidates | `O(P + C)` candidate traversal; substring fallback scans `O(N)` |
| R-tree | Finds map objects intersecting the visible map bounds | `O(log N + K)` average query |
| Disjoint set | Checks weak road-network connectivity | Amortized `O(α(V))` per operation |
| LRU route cache | Reuses the 64 most recent route results; network changes invalidate entries | `O(1)` average lookup/update |
| Dijkstra | Finds a minimum-cost path for non-negative weights | `O((V + E) log V)` |
| Route reconstruction | Produces the ordered path from saved parents | `O(L)` |

`V` is the number of places, `E` is the number of road connections, `P` is the query length, `C` is the number of Trie candidates examined, `K` is the number of returned matches, `N` is the number of indexed map objects, and `L` is the returned path length. The connectivity check treats one-way roads as undirected and is a necessary, but not sufficient, condition for a directed route. Blocking or reopening a road rebuilds the disjoint set on its next query. A* has the same worst-case graph-search scale; its actual benefit depends on the heuristic and data.

</details>

## 👥 Project team

| Team member | Roll number | Proposal role |
|:--|:--|:--|
| **Naresh Kumar** | 25K-2501 | Group Leader |
| **Rubas Gohar** | 25K-2539 | Member |
| **Muhammad Bin Shayan** | 25K-2519 | Member |

**Course:** Data Structures and Algorithms Lab · **Section:** BDS-3A · **Instructor:** Sir Jahanzaib

## 📚 Learn and present

| Resource | Open |
|:--|:--|
| Beginner-friendly C++ walkthrough and viva questions | [CPP_CODE_WALKTHROUGH.md](CPP_CODE_WALKTHROUGH.md) |
| Detailed academic project report | [Karachi Smart Route Finder Project Report](Karachi_Smart_Route_Finder_Project_Report.docx) |
| Project presentation | [Karachi Smart Route Finder Presentation](Karachi_Smart_Route_Finder_Presentation.pptx) |
| OpenStreetMap data credit and license | [OSM attribution](data/OSM_ATTRIBUTION.md) |

### Project folders

<details>
<summary><strong>Open the folder guide</strong></summary>
<br>

| Folder | What it contains |
|:--|:--|
| `app\` | C++ program entry point and engine protocol |
| `core\` | Graph, custom data structures, CSV loader, and route search |
| `data\` | Draft data and imported Karachi OSM-derived CSV graph |
| `gui\` | Tkinter interface, C++ backend client, and map drawing |
| `tests\` | C++ core/container tests and GUI search tests |
| `tools\` | OSM import and draft-data utilities |

</details>

## ⚠️ Known limits

- **No live traffic:** fastest routes use estimated speeds based on broad road classes.
- **Not a geocoder:** search options come from the project data. A road-name match may route to a representative junction, not an exact street address.
- **Map-data limits:** some destination coordinates are approximate and snapped to nearby mapped road nodes. Coverage, turn restrictions, and access rules may be incomplete.
- **A* fastest-mode follow-up:** the current heuristic is straight-line distance while fastest-mode route cost is measured in minutes. These units need to be made compatible and validated before claiming A* always returns the same optimal fastest route as Dijkstra.
- **Not for safety-critical use:** always check real-world conditions with a current navigation source.

<details>
<summary><strong>🗺️ OpenStreetMap attribution</strong></summary>
<br>

The included road graph is derived from OpenStreetMap data distributed by Geofabrik. OpenStreetMap data is available under the [Open Database License (ODbL)](https://www.openstreetmap.org/copyright). See [`data/OSM_ATTRIBUTION.md`](data/OSM_ATTRIBUTION.md) for source snapshot details, attribution, and reuse information.

</details>

---

<div align="center">

**Built to make route-finding algorithms visible, testable, and easier to understand.**

</div>
