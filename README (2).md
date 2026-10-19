# 🗺️ Karachi Smart Route Finder

A DSA project that finds the best route between two places in Karachi. The map is a graph, the routes come from
Dijkstra and A*, and the data structures are written by us. A Qt window shows the result at the end.

**Team:** Naresh Kumar (25K-2501) · Rubas Gohar (25K-2539) · Muhammad Bin Shayan (25K-2519)

---

## 📊 Progress

```
Phase 1  ██████████░░░░░░░░░░  half done (code ready, data not verified)
Phase 2  ░░░░░░░░░░░░░░░░░░░░  written and tested, joins this repo next
Phase 3+ ░░░░░░░░░░░░░░░░░░░░  not started
```

| Phase | What it is | Status |
|:-----:|------------|:------:|
| 1 | Project setup, build, 40-60 places and 100-150 roads in CSV | 🟡 data needs checking |
| 2 | Dynamic array, graph, hash table, CSV loader | 🟢 written, tested, not in this repo yet |
| 3 | Min-heap and stack | ⚪ soon |
| 4 | Dijkstra | ⚪ soon |
| 5 | A* and console menu | ⚪ soon |
| 6 | Blocked roads and recalculation | ⚪ soon |
| 7 | Qt window | ⚪ soon |
| 8 | Testing and comparison (route cost, places explored) | ⚪ soon |

---

## ✅ Done so far (Phase 1)

- [x] Folder layout and CMake build
- [x] `data/places.csv`: 46 places
- [x] `data/roads.csv`: 122 roads (43 street, 77 main, 2 expressway)
- [x] `data_check` program: checks ids, names, Karachi area, unknown places, road distance vs straight line, and that every place can be reached
- [x] `tools/qt_hello`: tiny Qt window to test each laptop
- [ ] **Verify every row on a real map** (`docs/verification_checklist.md`) ← biggest job left
- [ ] **Everyone builds `qt_hello` once** (not tested yet, Qt was not available when this was written)
- [ ] Create the git repo and commit

> ⚠️ **The data is a DRAFT.** It was generated from approximate coordinates. Distances are the straight line times
> 1.25-1.45, and most roads have no name. It passes the format checks, but nobody has confirmed the roads exist.
> Routes made from it are only a demo until the checklist is done.

## 🔜 What will be added

- **Phase 2:** own dynamic array, graph (adjacency list), hash table for place names, strict CSV loader with line-numbered errors
- **Phase 3:** binary min-heap (for Dijkstra) and stack (to build the route back)
- **Phase 4-5:** Dijkstra, A*, a menu where you type a start and an end
- **Phase 6:** block a road and get a new route
- **Phase 7:** Qt map window
- **Phase 8:** tests, and a table comparing Dijkstra and A*
- **Only if time is left:** Trie search, BFS, nearest hospital, peak-hour routing

---

## 🚀 Try it

```bash
cmake -S . -B build
cmake --build build
build/data_check            # Windows: build\data_check.exe
ctest --test-dir build
```

Expected output:

```
places: 46
roads:  122
data looks fine
```

<details>
<summary>🔍 Want to see it catch a mistake? Click here</summary>

Open `data/roads.csv`, change a place name on any road to something that does not exist (for example `Nowhere`),
and run `build/data_check` again. It will print `road row N: unknown place Nowhere`.
Undo the change afterwards.

</details>

<details>
<summary>✍️ How to verify the data (for the team)</summary>

2. Split the list in three. Each person checks their rows on OpenStreetMap or Google Maps.
3. For a place: is the pin in the right spot, is the name spelled the way people write it?
4. For a road: are the two places really joined, is the distance the road distance (not a straight line), is the type realistic?
5. Fix the CSV, tick the box, and run `build/data_check` again.
6. When everything is ticked, delete the `# DRAFT` lines at the top of both CSV files.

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
| [docs/DESIGN.md](docs/DESIGN.md) | data structures, graph, algorithms |
| [docs/IMPLEMENTATION.md](docs/IMPLEMENTATION.md) | the phases and when each one is done |
| [docs/SETUP.md](docs/SETUP.md) | install and build on your laptop |
| [docs/GUI_DESIGN.md](docs/GUI_DESIGN.md) | how the window will look |
| [data/DATA_NOTES.md](data/DATA_NOTES.md) | CSV format and data rules |

## 📁 Folders

```
PRD.md   product requirements
app/      data_check program (the data checker)
data/     places.csv, roads.csv, DATA_NOTES.md
docs/     design, setup, plan, GUI plan, verification checklist
tools/    Qt test window
```

## 🗓️ Phase map

```mermaid
flowchart LR
    A[1 Setup + data] --> B[2 Structures]
    B --> C[3 Heap + stack]
    C --> D[4 Dijkstra]
    D --> E[5 A* + menu]
    E --> F[6 Blocked roads]
    F --> G[7 Qt window]
    G --> H[8 Tests + comparison]
```
