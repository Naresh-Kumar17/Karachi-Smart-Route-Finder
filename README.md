# 🗺️ Karachi Smart Route Finder

A DSA project that finds routes between places in Karachi. The map is a graph, the routes come from
Dijkstra and A*, and the data structures are written by us. A Python (Tkinter) GUI displays the map and route; all algorithms stay in C++.

**Team:** Naresh Kumar (25K-2501) · Rubas Gohar (25K-2539) · Muhammad Bin Shayan (25K-2519)

---

## Current status

- The C++17 core loads CSV data and implements Dijkstra and A* route searches.
- The Tkinter GUI connects to the C++ process for route search, algorithm comparison, and blocking or reopening roads.
- CMake builds the application and its tests; all three current tests pass.

> ⚠️ **The map data is a draft.** The 46 place coordinates are approximate, and the 122 road links and distances are generated estimates, not verified real roads. The GUI labels this clearly. Do not use these routes for real navigation until the data has been checked.

---

## Run the GUI

```bash
cmake -S . -B build
cmake --build build --config Debug
ctest --test-dir build -C Debug --output-on-failure
python gui/main.py           # Windows: python gui\main.py
```

The GUI starts the C++ engine automatically. If it has not been built, the window explains how to build it. No Python packages are needed; the GUI uses the standard-library Tkinter module.

<details>
<summary>🔍 What does the data check verify? Click here</summary>

The checker validates CSV structure, graph connectivity, and route heuristic constraints. A passing check does **not** verify that draft roads exist in the real world.

</details>

<details>
<summary>✍️ How to verify the data (for the team)</summary>

1. Split the list in three. Each person checks their rows on a real map.
2. For a place: is the pin in the right spot, is the name spelled the way people write it?
3. For a road: are the two places really joined, is the distance the road distance (not a straight line), is the type realistic?
4. Fix the CSV, tick the box, and run `route_finder --check-data` again.
5. When everything is ticked, delete the `# DRAFT` lines at the top of both CSV files.

</details>

<details>
<summary>📄 CSV format</summary>

```
places.csv:  id,name,category,latitude,longitude
roads.csv:   from,to,road_name,distance_km,type,oneway
```

- No commas inside a field. Lines starting with `#` are comments.
- Roads use place **names** in `from` and `to`.
- `type` is `street`, `main` or `expressway` (assumed speeds 25, 40 and 60 km/h, not live traffic).
- `oneway` is `yes` or `no`.
- A road must never be shorter than the straight line between its two places (A* depends on this).

More in `data/DATA_NOTES.md`.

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
| [data/DATA_NOTES.md](data/DATA_NOTES.md) | CSV format and data limitations |

## 📁 Folders

```
app/      C++ program and --serve protocol
core/     graph, data structures, CSV loading and route algorithms
data/     draft places and roads
gui/      Tkinter app and C++ backend client
tests/    C++ tests
tools/    draft-road data generator
```

## Implementation sequence

```mermaid
flowchart LR
    A[Build and draft data] --> B[C++ graph and data structures]
    B --> C[Dijkstra and A*]
    C --> D[Route protocol and blocked roads]
    D --> E[Python GUI]
    E --> F[Tests and verification]
```
