# 🗺️ Karachi Smart Route Finder

A DSA project that finds the best route between two places in Karachi. The map is a graph, the routes come from
Dijkstra and A*, and the data structures are written by us. A Python window will show the result.

**Team:** Naresh Kumar (25K-2501) · Rubas Gohar (25K-2539) · Muhammad Bin Shayan (25K-2519)

---

## 📊 Progress

```
Phase 1  ██░░░░░░░░░░░░░░░░░░  in progress (build starter added)
Phase 2  ██░░░░░░░░░░░░░░░░░░  started (DynArray)
Phase 3+ ░░░░░░░░░░░░░░░░░░░░  not started
```

| Phase | What it is | Status |
|:-----:|------------|:------:|
| 1 | Project setup, build, 40-60 places and 100-150 roads in CSV | 🟡 in progress |
| 2 | Dynamic array, graph, hash table, CSV loader | 🟡 in progress |
| 3 | Min-heap and stack | ⚪ soon |
| 4 | Dijkstra | ⚪ soon |
| 5 | A* and console menu | ⚪ soon |
| 6 | Blocked roads and recalculation | ⚪ soon |
| 7 | Python GUI connected to C++ core | ⚪ soon |
| 8 | Testing and comparison (route cost, places explored) | ⚪ soon |

---

## ✅ Done so far (Phase 1)

- [x] Basic CMake project and starter program
- [ ] Data files and data checker
- [ ] Verify all places and roads on a real map
- [x] Basic Python GUI window

> Phase 1 is not complete yet. No map data has been added or verified in this checkout.

## 🔜 What will be added

- **Phase 2:** own dynamic array, graph (adjacency list), hash table for place names, strict CSV loader with line-numbered errors
- **Phase 3:** binary min-heap (for Dijkstra) and stack (to build the route back)
- **Phase 4-5:** Dijkstra, A*, a menu where you type a start and an end
- **Phase 6:** block a road and get a new route
- **Phase 7:** connect the Python map window to the C++ routing core
- **Phase 8:** tests, and a table comparing Dijkstra and A*
- **Only if time is left:** Trie search, BFS, nearest hospital, peak-hour routing

---

## 🚀 Try it

```bash
cmake -S . -B build
cmake --build build
ctest --test-dir build -C Debug --output-on-failure
build/route_finder           # Windows: build\route_finder.exe
python gui\main.py
```

With MSVC on Windows, the program may be in `build\Debug\route_finder.exe`.

Expected output:

```
Karachi Smart Route Finder
Project setup is ready. Routing features are coming next.
```

<details>
<summary>✍️ How to verify the data (for the team)</summary>

1. Split the list in three. Each person checks their rows on OpenStreetMap or Google Maps.
2. For a place: is the pin in the right spot, is the name spelled the way people write it?
3. For a road: are the two places really joined, is the distance the road distance (not a straight line), is the type realistic?
4. Fix the CSV, tick the box, and run `build/data_check` again.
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

The CSV files and data notes will be added during Phase 1.

</details>

---

## 📚 Read these

| File | What is in it |
|------|---------------|
| [PRD.md](PRD.md) | what we are building, goals, features, risks |
| [DESIGN.md](DESIGN.md) | data structures, graph, algorithms |
| [IMPLEMENTATION.md](IMPLEMENTATION.md) | the phases and when each one is done |
| [SETUP.md](SETUP.md) | install and build on your laptop |
| [GUI_DESIGN.md](GUI_DESIGN.md) | how the window will look |

## 📁 Folders

```
PRD.md          product requirements
app/            starter program
data/           CSV map data (to be added in Phase 1)
tools/          data checker (to be added in Phase 1)
gui/            Python Tkinter interface
```

## 🗓️ Phase map

```mermaid
flowchart LR
    A[1 Setup + data] --> B[2 Structures]
    B --> C[3 Heap + stack]
    C --> D[4 Dijkstra]
    D --> E[5 A* + menu]
    E --> F[6 Blocked roads]
    F --> G[7 Python GUI]
    G --> H[8 Tests + comparison]
```
