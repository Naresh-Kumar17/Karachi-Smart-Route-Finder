# Implementation plan (small steps)

14 phases, 72 steps (plus 4 optional). **One step = one branch = one pull request = one commit message.**
Small steps keep the history clear and let the three of us work at the same time without fighting over files.

## How to use this file
1. Make a GitHub **Milestone** for each phase and a GitHub **Issue** for each step (copy the step title).
2. Whoever takes a step writes their name on the issue before starting. Two people never take the same step.
3. Branch name: `phase3-hash-resize`. Commit message: the "Commit" column below.
4. A step is finished only when its "Done when" is true and the tests pass. Then open a pull request; someone else reviews it.
5. Phases go in order. Steps inside a phase can often go in parallel (marked **‖**).

## What counts as a real contribution
- Your name should be on steps that took real work: code, tests, data checks, docs.
- Do not split one change into ten tiny commits or edit whitespace just to raise the numbers. Your teacher can open any commit and read it. Padding makes the real work look less real.
- Steps are small on purpose, but every step must change something meaningful and pass its check.
- Reviewing a pull request and filing a good issue also count. They show in the history.
- Share the steps fairly. If one person does 45 of 72 steps, the group will notice, and so will the teacher.

---

## Phase 1: Repo, build and data
| # | Step | Commit | Done when |
|---|------|--------|-----------|
| 1.1 | Create GitHub repo, add `.gitignore`, add the other two members | `init: repo and gitignore` | all three can push |
| 1.2 | Folder layout and `CMakeLists.txt` | `build: cmake skeleton` | `cmake --build` works on one laptop |
| 1.3 | Build works on every laptop **‖** | `docs: record build result per laptop` | all three build and run `data_check` |
| 1.4 | `data_check` program | `tools: data checker` | catches a wrong name, a bad distance, an unreachable place |
| 1.5 | `places.csv` (40-60 places) | `data: places` | `data_check` passes |
| 1.6 | `roads.csv` (100-150 roads) | `data: roads` | `data_check` passes |
| 1.7 | Verify places on a real map **‖** | `data: verify places` | every place ticked in `verification_checklist.md` |
| 1.8 | Verify roads on a real map **‖** | `data: verify roads` | every road ticked, `# DRAFT` lines removed |
| 1.9 | `tools/gui_hello/hello.py` opens a window on every laptop **‖** | `tools: gui hello test` | window appears on all three |

## Phase 2: Dynamic array
| # | Step | Commit | Done when |
|---|------|--------|-----------|
| 2.1 | `DynArray<T>`: push_back, index, size, grow by doubling | `core: DynArray basics` | 1000 pushes work |
| 2.2 | pop_back, back, clear, `at` that throws | `core: DynArray pop and bounds check` | out-of-range `at` throws |
| 2.3 | Copy and move | `core: DynArray copy and move` | copy is independent of the original |
| 2.4 | Tests for DynArray | `test: DynArray` | passes with `-fsanitize=address,undefined` |

## Phase 3: Hash table
| # | Step | Commit | Done when |
|---|------|--------|-----------|
| 3.1 | Hash function (FNV-1a) and `insert` with chaining | `core: HashTable insert` | duplicates are refused |
| 3.2 | `find`, `contains`; lower-case and trim keys | `core: HashTable find and key cleanup` | `" SADDAR "` finds `Saddar` |
| 3.3 | Resize when load factor goes above 0.75 | `core: HashTable resize` | 5000 keys all found afterwards |
| 3.4 | Stats: `bucketCount`, `loadFactor`, `longestChain` | `core: HashTable stats` | longest chain stays short |
| 3.5 | Tests for HashTable | `test: HashTable` | passes with the sanitizers |

## Phase 4: Graph
| # | Step | Commit | Done when |
|---|------|--------|-----------|
| 4.1 | `RoadType` and speeds (25 / 40 / 60 km/h) | `core: road types` | text parses to the right type |
| 4.2 | `Place`, `Road`, `Edge` structs | `core: graph structs` | compiles |
| 4.3 | `Graph::addPlace` with name index | `core: graph addPlace` | duplicate name refused |
| 4.4 | `Graph::addRoad` (two-way gives 2 edges, one-way gives 1) | `core: graph addRoad` | bad input returns -1 |
| 4.5 | `neighbors`, `setRoadBlocked`, `edgeCost` | `core: graph neighbors, block, cost` | block affects both directions |
| 4.6 | Tests for Graph | `test: Graph` | passes |

## Phase 5: CSV loader and first console program
| # | Step | Commit | Done when |
|---|------|--------|-----------|
| 5.1 | Read lines, skip comments and blanks, handle BOM and Windows line endings | `core: csv line reader` | reads both CSVs |
| 5.2 | Load places with checks | `core: load places` | counts match the file |
| 5.3 | Load roads with checks | `core: load roads` | unknown place is rejected |
| 5.4 | Error messages as `file:line: reason`, stop listing after 50 | `core: loader error messages` | error shows the right line |
| 5.5 | Fixture CSVs, one mistake each | `test: bad csv fixtures` | each fixture gives the expected error |
| 5.6 | Console commands `stats`, `find`, `neighbors` | `app: stats, find, neighbors` | `find saddar` prints the place |
| 5.7 | Test: real data loads, connected, no road shorter than straight line | `test: real data checks` | passes |

## Phase 6: Min-heap
| # | Step | Commit | Done when |
|---|------|--------|-----------|
| 6.1 | `MinHeap`: push with sift-up | `core: MinHeap push` | smallest is always on top |
| 6.2 | pop with sift-down | `core: MinHeap pop` | pops in sorted order |
| 6.3 | Tests: 10,000 random numbers, duplicates, one element, empty pop | `test: MinHeap` | passes |

## Phase 7: Stack
| # | Step | Commit | Done when |
|---|------|--------|-----------|
| 7.1 | `Stack` on top of `DynArray` | `core: Stack` | last in, first out |
| 7.2 | Tests, including empty pop | `test: Stack` | passes |

## Phase 8: Dijkstra
| # | Step | Commit | Done when |
|---|------|--------|-----------|
| 8.1 | Shortest by distance | `core: dijkstra distance` | matches a hand-worked small graph |
| 8.2 | Fastest by time | `core: dijkstra time` | can differ from the distance route on real data |
| 8.3 | Rebuild the route with the stack | `core: route rebuild` | places come out start to end |
| 8.4 | Count places explored | `core: dijkstra explored counter` | number is reported |
| 8.5 | No route and start equals end | `core: dijkstra edge cases` | "not found" and 0 km, no crash |
| 8.6 | Tests for Dijkstra | `test: dijkstra` | passes |

## Phase 9: A*
| # | Step | Commit | Done when |
|---|------|--------|-----------|
| 9.1 | Straight-line guess (distance mode, and time mode at 60 km/h) | `core: astar heuristic` | never bigger than the real cost |
| 9.2 | A* search | `core: astar search` | finds a route |
| 9.3 | Explored counter | `core: astar explored counter` | number is reported |
| 9.4 | Test: A* cost equals Dijkstra cost on every pair | `test: astar equals dijkstra` | all pairs match |
| 9.5 | Test: A* explores fewer places on most pairs | `test: astar explores less` | numbers printed |

## Phase 10: Console menu
| # | Step | Commit | Done when |
|---|------|--------|-----------|
| 10.1 | Menu loop: pick start, end, cost, algorithm | `app: route menu` | prints a route |
| 10.2 | Print distance, time, explored count, road names | `app: route output` | all shown |
| 10.3 | Handle wrong input | `app: input checks` | no crash on typos or empty input |
| 10.4 | `--serve` mode: answer `PLACES`, `ROADS`, `ROUTE`, `BLOCK`, `UNBLOCK` lines (see DESIGN.md section 8) | `app: serve mode for the GUI` | typing a request in the console gives the right answer line |

## Phase 11: Blocked roads
| # | Step | Commit | Done when |
|---|------|--------|-----------|
| 11.1 | List roads with numbers; block and unblock by number | `app: block and unblock` | flag changes |
| 11.2 | Both algorithms skip blocked roads | `core: skip blocked roads` | blocked road never in a route |
| 11.3 | Tests: no route, unblock brings the old route back | `test: blocked roads` | passes |

## Phase 12: Testing and comparison
| # | Step | Commit | Done when |
|---|------|--------|-----------|
| 12.1 | Run every pair, collect cost and explored for both algorithms | `test: all pairs run` | no crashes |
| 12.2 | Print the comparison table | `tools: comparison table` | table made by the program |
| 12.3 | Time both algorithms on many runs | `tools: timing` | numbers recorded |
| 12.4 | Write the findings (what the table shows and why) | `docs: comparison results` | matches the table |

## Phase 13: Python window (only after Phase 12)
No algorithm code in Python. The window only draws and talks to the C++ program.
| # | Step | Commit | Done when |
|---|------|--------|-----------|
| 13.1 | `gui/` skeleton: empty window, colours and fonts from GUI_DESIGN.md | `gui: window skeleton` | window opens |
| 13.2 | `backend.py`: start the C++ program, send a line, read the answer | `gui: backend connection` | `PLACES` returns all places |
| 13.3 | Draw places and roads on the canvas | `gui: draw map` | all places and roads visible |
| 13.4 | Left panel: From, To, cost, algorithm, buttons | `gui: control panel` | controls show and enable/disable correctly |
| 13.5 | Find route and draw it | `gui: show route` | thick line on the route, A and B markers |
| 13.6 | Result card: places, km, minutes, explored | `gui: result card` | numbers match the console |
| 13.7 | Click a road to block or unblock | `gui: block road by click` | new route avoids it |
| 13.8 | Compare dialog | `gui: compare dialog` | table of both algorithms |
| 13.9 | Hover tooltips, zoom, reset view | `gui: hover and zoom` | usable on all laptops |
| 13.10 | Failure handling: missing or crashed backend, no route, bad answer | `gui: error handling` | no crash in any of these cases |

## Phase 14: Final work
| # | Step | Commit | Done when |
|---|------|--------|-----------|
| 14.1 | Screenshots of the final window | `docs: screenshots` | in README |
| 14.2 | Final README and results | `docs: final readme` | steps to run work on a clean laptop |
| 14.3 | Clean-laptop test: clone, build, run | `docs: clean build check` | works from scratch |
| 14.4 | Viva notes: complexity, why A* explores less, why the guess is safe | `docs: viva notes` | each member can explain it |

## Optional (only after Phase 14)
| # | Step | Commit |
|---|------|--------|
| O.1 | Trie for place-name search | `opt: trie search` |
| O.2 | BFS: route with the fewest roads | `opt: bfs` |
| O.3 | Nearest hospital | `opt: nearest hospital` |
| O.4 | Peak-hour routing | `opt: peak hour` |

## Rules
- Test before you open a pull request. Tests pass on your laptop.
- Do not change the CSV format without updating the loader and related data documentation.
- OSM-derived roads do not include live traffic or every driving restriction; do not use demo routes for safety-critical navigation.
- No route, graph or CSV logic in Python. Reviewers reject it.
- If the schedule slips, drop the Optional list first, then Phase 13 (the Python window). The console menu is a complete project.
