# Design

How the program is built. Read this before writing code.

## 1. Big picture

```
   CSV files                 core (plain C++)                          screens
 +-----------+        +---------------------------------+         +-----------------+
 | places.csv|        |  CsvLoader --> Graph <-- HashTable|        | Console menu    |
 | roads.csv | -----> |                 |                | -----> | Python window   |
 +-----------+        |   Dijkstra / A* (use MinHeap)    |        | (later)         |
                      |   Stack builds the final route   |        +-----------------+
                      +---------------------------------+
```

Rule: the core is plain C++ and never knows about the GUI. The Python window only asks the core questions (see section 8). This keeps tests simple and lets us fall back to the console.

## 2. Data structures (all written by us)

| Structure | Used for | Notes |
|-----------|----------|-------|
| `DynArray<T>` | lists of places, roads, edges, results | grows by doubling; copy and move safe |
| `HashTable` | place name to place id | chaining, FNV-1a hash, resize when load factor goes above 0.75, key is lower-cased and trimmed |
| `Graph` | the map | adjacency list: one `DynArray<Edge>` per place |
| `MinHeap` | Dijkstra and A* queue | binary heap, stores (cost, place) |
| `Stack` | rebuild the route | walk back from the end using "came from", push each place, pop to print start to end |

Allowed: `std::string` and file/console I/O. Not allowed for the structures above: `std::vector`, `std::unordered_map`, `std::priority_queue`, `std::stack`.

## 3. The graph

- `V` = places, `E` = roads.
- Each road is stored **once** as a `Road` record. Each direction is an `Edge{to, roadId}`.
  - Two-way road: 2 edges, 1 road record.
  - One-way road: 1 edge, 1 road record.
- Blocking a road sets one flag on the shared road record, so both directions are blocked together.

```
Place { id, name, category, lat, lon }
Road  { id, from, to, name, distanceKm, timeMin, type, oneWay, blocked }
Edge  { to, roadId }
```

`timeMin = distanceKm / speed(type) * 60`

## 4. Algorithms

**Dijkstra**
1. Cost of start = 0, all others = infinity. Push start into the heap.
2. Pop the cheapest place. Skip it if we already finished it.
3. For each usable edge (road not blocked), try to lower the neighbour's cost. If it gets lower, remember "came from" and push it.
4. Stop when the end place is popped. Count how many places were finished: that is "places explored".

**A\***
- Same as Dijkstra, but the heap sorts by `cost so far + guess to the end`.
- The guess is the straight-line distance to the end (distance mode), or that distance divided by the fastest speed, 60 km/h (time mode).
- The guess never says more than the real cost, so A* still finds the best route. This only holds if every road is at least as long as the straight line. That is why the data checker tests it.

**Route rebuild:** follow "came from" from the end back to the start, pushing onto the Stack; pop everything to get the route in order.

**Blocked roads:** both algorithms skip any edge whose road is blocked. "No route" is when the end is never reached.

## 5. Modules and files

```
core/include/rf/   DynArray.h  HashTable.h  Graph.h  MinHeap.h  Stack.h  Dijkstra.h  AStar.h  CsvLoader.h  RoadType.h
core/src/          HashTable.cpp  Graph.cpp  CsvLoader.cpp  Dijkstra.cpp  AStar.cpp  RoadType.cpp
app/               console menu (main.cpp)
gui/               Python (Tkinter) window (later)
tests/             test programs and CSV fixtures
data/              places.csv  roads.csv  DATA_NOTES.md
```

## 6. Errors and edge cases we must handle
- Place name not found: tell the user, ask again.
- Start equals end: route of 0 km.
- All routes blocked: print "no route", never a wrong route.
- Bad CSV: show the file, line number and reason; do not start with half-loaded data.
- Parallel roads between the same two places are allowed (they are different roads).

## 7. Complexity (for the viva)
| Operation | Cost |
|-----------|------|
| Hash table lookup | O(1) average |
| Heap push / pop | O(log V) |
| Dijkstra with binary heap | O((V + E) log V) |
| A* | same worst case, usually explores far fewer places |
| Route rebuild with stack | O(path length) |
| Memory for adjacency list | O(V + E) |

## 8. How Python and C++ talk
The C++ program has a `--serve` mode. Python starts it **once** as a child process and sends one text line per request. C++ answers with one line (or a block of lines) and flushes its output every time.

```
Python                                                  C++ (route_finder --serve)
  |  PLACES                                                |
  |  ------------------------------------------------->   |
  |  <-----------------  N, then N lines: id|name|category|lat|lon
  |  ROADS                                                 |
  |  <-----------------  N, then N lines: id|from|to|name|km|type|oneway|blocked
  |  ROUTE Saddar|Clifton|distance|astar                   |
  |  <-----------------  OK|7.9|14.2|12|0,4,7|5,22             (km, minutes, explored, place IDs, road IDs)
  |  BLOCK 41   /  UNBLOCK 41                              |
  |  <-----------------  OK
  |  (no route)  <-----  NONE
  |  (bad input) <-----  ERR|<reason>
```
The `OK` route response includes the ordered place IDs and road IDs so the GUI can highlight the exact roads. A route with no result returns `NONE`.

Why this way:
- All algorithms and all data checks stay in C++, so the DSA part is still the C++ part.
- Python never reads the CSV files. It asks C++, so the data lives in one place.
- Text lines are easy to test by typing into the console, without any GUI.

Rules:
- Place names in a request are sent as they are typed; C++ trims and ignores case (same hash table lookup).
- No `|` or `;` or newline is allowed in place names. The loader should reject them so the protocol cannot break.
- If the C++ process dies, the GUI shows a message and offers to restart it.
