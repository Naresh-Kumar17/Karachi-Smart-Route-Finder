# PRD: Karachi Smart Route Finder

**Course:** Data Structures and Algorithms (DSA)
**Team:** Naresh Kumar (25K-2501) · Rubas Gohar (25K-2539) · Muhammad Bin Shayan (25K-2519)
**Status:** Draft 1

---

## 1. What we are building
A program that takes two places in Karachi and shows the best route between them. The map is stored as a graph.
The route comes from Dijkstra and A*. A window draws the map and highlights the route.

## 2. Why this project
- Shows real use of graphs, hash tables, heaps and stacks in one working program.
- Lets us **measure** two algorithms against each other (Dijkstra vs A*) on the same map.
- Easy to explain in the viva: pick two places, press a button, see the route.

## 3. Goals
- G1. Find the shortest route by distance between any two places.
- G2. Find the fastest route by estimated time between any two places.
- G3. Let the user block a road and get a new route around it.
- G4. Compare Dijkstra and A* by route cost and places explored.
- G5. Every data structure that matters is written by us (no ready-made containers for them).

## 4. Non-goals (we will NOT do these)
- No live traffic. "Fastest" uses assumed speeds per road type.
- No real map tiles or internet. The window draws a simple schematic map from latitude/longitude.
- No turn-by-turn voice directions.
- No whole-city data. Only 40-60 places and 100-150 roads.
- No mobile app, no web version.

## 5. Users
- **Main user:** a student or teacher who picks two places and wants a route.
- **Examiner:** wants to see the data structures working and the comparison numbers.

## 6. Features

### Must have (the core, finished before the GUI)
| ID | Feature |
|----|---------|
| F1 | Load places and roads from CSV files, with clear errors when a file is wrong |
| F2 | Graph stored as an adjacency list |
| F3 | Own dynamic array and own hash table (place name to id, case-insensitive) |
| F4 | Own binary min-heap used by Dijkstra and A* |
| F5 | Dijkstra: shortest distance or fastest time |
| F6 | A*: same results as Dijkstra, with fewer places explored |
| F7 | Own stack to build the route from end to start |
| F8 | Block / unblock a road, then recalculate |
| F9 | Console menu to run all of the above |
| F10 | Tests and a comparison table (route cost, places explored) |

### Should have (only after the core works)
| ID | Feature |
|----|---------|
| F11 | Python window (Tkinter): choose places, choose mode and algorithm, see the route drawn on the map |
| F12 | Click a road in the window to block it |
| F13 | Results panel: distance, estimated time, number of places explored, road names on the route |

### Could have (only if time is left)
Trie for place-name search, BFS (fewest roads), nearest hospital, peak-hour routing, sorted suggestions, zoom and pan.

## 7. Functional requirements
- FR1. The user can choose a start and an end place by name. Names are not case-sensitive and extra spaces are ignored.
- FR2. The user can choose **Shortest distance** or **Fastest time**.
- FR3. The user can choose **Dijkstra** or **A***.
- FR4. The result shows: the places in order, total distance in km, estimated time in minutes, and places explored.
- FR5. If no route exists (for example roads blocked), the program says so. It never crashes or shows a wrong route.
- FR6. A blocked road is not used by any algorithm in either direction.
- FR7. Blocking or unblocking a road and pressing Find again gives a fresh result.
- FR8. Bad CSV lines are reported as `file:line: what is wrong`.
- FR9. Start and end being the same place gives a route of length 0, not an error.
- FR10. Compare mode runs both algorithms on the same pair and shows both results side by side.

## 8. Data requirements
- `places.csv`: `id,name,category,latitude,longitude`
- `roads.csv`: `from,to,road_name,distance_km,type,oneway`
- 40-60 places, 100-150 roads. Road type is `street`, `main` or `expressway`.
- Assumed speeds: street 25, main 40, expressway 60 km/h.
- A road must never be shorter than the straight line between its two places (A* needs this to stay correct).
- The data must be checked against a real map before we trust any route from it.

## 9. Non-functional requirements
- Language: C++17 for the core. Python 3.10+ only for the GUI, with **no algorithm or data logic in Python**.
- A route on this map must come back instantly (well under one second).
- The core and tests build with CMake without Python installed.
- The same code builds on all three team laptops (Windows).
- Code is readable and commented where it is not obvious.

## 10. Success criteria (how we know it is done)
- [ ] All Must-have features work and are tested.
- [ ] Dijkstra and A* give the same route cost on every tested pair.
- [ ] A* explores fewer places than Dijkstra on most pairs, and we can show the numbers.
- [ ] A blocked road is never used, and "no route" is reported correctly.
- [ ] Every row of the data is verified on a real map.
- [ ] The program runs on all three laptops.

## 11. Risks
| Risk | What it does to us | What we do |
|------|--------------------|-----------|
| Data is not verified | Routes look right but are made up | Split the checklist in three and finish it early |
| Python or Tkinter missing on a laptop | GUI blocked | Run `tools/gui_hello/hello.py` on every laptop in the first week |
| Algorithm code sneaks into Python | Breaks the "DSA in C++" rule, loses marks | Reviewer rejects any pull request with route or graph logic in `gui/` |
| A* gives a worse route than Dijkstra | Wrong result, hard to debug | Keep the "road >= straight line" rule; test A* against Dijkstra on every pair |
| GUI takes too long | Core left unfinished | Core first. If time runs out, the console menu is the final product |
| Optional features creep in | Nothing finished | Optional list stays closed until Must-have is done |

## 12. Open questions
- ~~Is a Python GUI over a C++ backend allowed?~~ **Yes, the teacher gave permission.** Keep his reply (email or message) saved in the repo under `docs/`.
- Which exact places go in the final 40-60? (Decide while verifying data.)
