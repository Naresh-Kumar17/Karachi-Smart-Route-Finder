# How the GUI will look

Built in **Python with Tkinter** (the teacher allowed Python for the GUI). The algorithms and data stay in C++. We build the window only after the console version works (Phase 13).
This is a plan. The final window can differ a little.

> All place names, routes and numbers in the pictures below are examples, not real results.
>

## 1. Honest limits
- The map is **drawn by us** from latitude/longitude: dots for places, lines for roads. It is not Google Maps and has no street tiles.
- Distances and times come from our CSV, not from live traffic.
- Real map tiles would need internet, a tile service and its licence. That is outside this project.

## 2. Main window

```
+------------------------------------------------------------------------------------------+
| Karachi Smart Route Finder                                                      [-][ ][x]|
+---------------------------+--------------------------------------------------------------+
| ROUTE                     |                          MAP                                 |
|                           |                                                              |
| From                      |        o Keamari                                             |
| [ Saddar            v ]   |           \                                                  |
|                           |            o Lyari        o Numaish                          |
| To                        |             \            /      \                            |
| [ Clifton           v ]   |      ##### SADDAR #####o         o Mazar-e-Quaid             |
|                           |     #                  \                                     |
| Cost                      |    #                    o JPMC                               |
| (o) Shortest distance     |   #                      \                                   |
| ( ) Fastest time          |   o CLIFTON               o Gizri                            |
|                           |    \                     /                                   |
| Algorithm                 |     o Sea View ---------o                                    |
| (o) Dijkstra              |                                                              |
| ( ) A*                    |   [+] [-] [Reset view]       legend: --- road  === route     |
|                           |                              X blocked   (o) place           |
| [   Find route   ]        |                                                              |
| [ Compare both    ]       |                                                              |
+---------------------------+--------------------------------------------------------------+
| RESULT                                                                                   |
| Saddar -> Frere Hall -> Clifton                                                          |
| Distance: 7.9 km      Time: ~14 min      Places explored: 12                             |
+------------------------------------------------------------------------------------------+
| Status: Route found.                                                                     |
+------------------------------------------------------------------------------------------+
```

### Areas
| Area | What it has |
|------|-------------|
| Left panel | From and To drop-downs (type to search), cost choice, algorithm choice, Find and Compare buttons |
| Map | places as dots, roads as thin grey lines, the route as a thick coloured line, start and end markers |
| Result bar | route as place names, total km, estimated minutes, places explored |
| Status bar | one-line messages and errors |

## 3. Colours and marks
| Thing | Look |
|-------|------|
| Place | small dark dot, name shown on hover (all names at zoomed-in level) |
| Start place | green dot with "A" |
| End place | red dot with "B" |
| Normal road | thin grey line |
| Main road / expressway | slightly thicker grey line |
| Route | thick blue line over the roads |
| Blocked road | red dashed line with an X |
| Hospital | a different shape (square) so it can be found fast |

Colour is never the only signal: start/end have letters, blocked roads have dashes and an X.

## 4. What the user can do
1. Pick **From** and **To** from the lists.
2. Choose **Shortest distance** or **Fastest time**, and **Dijkstra** or **A***.
3. Press **Find route**: the route is drawn and the result bar fills in.
4. **Click a road** on the map: a small menu offers "Block road" or "Unblock road". Press Find again to get a new route.
5. Press **Compare both**: runs Dijkstra and A* on the same pair and shows the table below.
6. Zoom with [+] / [-] or the mouse wheel. Reset view puts the whole map back.

## 5. Screens and states

**A. Route found** (shown above): route highlighted, result bar has the numbers.

**B. Road blocked, new route found**
```
| RESULT                                                                    |
| Saddar -> Numaish -> JPMC -> Gizri -> Clifton                            |
| Distance: 11.2 km   Time: ~21 min   Places explored: 15                   |
| Note: 1 road blocked (Saddar - Frere Hall). Route is longer than before.   |
```

**C. No route**
```
| RESULT                                                                    |
| No route found between Keamari and Sea View with the current blocked roads.|
| Unblock a road and try again.                                              |
```
The map shows no route line.

**D. Compare dialog**
```
+----------------------------------------------------------+
| Saddar -> Clifton      cost: Shortest distance           |
+--------------+-------------+-------------+---------------+
|              | Route cost  | Places      | Same route?   |
|              |             | explored    |               |
+--------------+-------------+-------------+---------------+
| Dijkstra     |   7.9 km    |     38      |      yes      |
| A*           |   7.9 km    |     12      |               |
+--------------+-------------+-------------+---------------+
| A* explored 26 fewer places with the same route cost.    |
|                                              [ Close ]    |
+----------------------------------------------------------+
```
(Numbers here are examples, not real results.)

**E. Input problems**
- From = To: show "Same place, distance 0 km".
- Nothing chosen: Find button stays disabled.
- Data failed to load: a dialog lists the file, line and reason; the window opens empty with Find disabled.

## 6. Colours and type
| Use | Colour |
|-----|--------|
| Window background | `#F5F7FA` |
| Panel and cards | `#FFFFFF`, border `#DDE3EA` |
| Map background | `#EEF2F6` |
| Normal road | `#B8C2CC` (main roads and expressways thicker) |
| Place | `#3A4654` |
| Route | `#1E6FEB`, thick |
| Start / End | `#1F9D55` / `#D64545` |
| Blocked road | `#D64545`, dashed, with an X |
| Text / secondary text | `#1F2933` / `#617083` |

Font: Segoe UI (Windows default), 11 pt for labels, 12 pt for values, 16 pt bold for the title. No custom fonts to install.

## 7. Tkinter pieces we will use
| Need | Tkinter |
|------|---------|
| Window | `tk.Tk` |
| Left panel | `ttk.Frame` with `ttk.Combobox` (From, To), `ttk.Radiobutton` (cost, algorithm), `ttk.Button` |
| Map | `tk.Canvas` |
| Result card | `ttk.Label` inside a `ttk.LabelFrame` |
| Compare dialog | `tk.Toplevel` with `ttk.Treeview` |
| Right-click menu on a road | `tk.Menu` |
| Status bar | `ttk.Label` at the bottom |

## 8. Drawing rules for the map
- Latitude/longitude become canvas x/y by scaling the min and max of all places into the canvas. Flip latitude, because the canvas y axis points down.
- Every item gets a tag: `place:7`, `road:41`, `route`. Redrawing the route means deleting the `route` tag and drawing again.
- Thin roads are hard to click, so each road also gets an invisible 10 px wide line on top that carries the click.
- Hover on a place or road shows a small tooltip (name, category or type and distance).
- Animate the route with `after()` in small steps. Never use `time.sleep()`, it freezes the window.
- Zoom with the mouse wheel by rescaling the canvas items.

## 9. Structure in code
```
gui/
  main.py          starts the app
  backend.py       starts the C++ program, sends one line, reads the answer (see docs/DESIGN.md section 8)
  app.py           window, panel, result card, status bar
  map_canvas.py    draws places, roads, route; click and hover
  compare.py       compare dialog
```
Rule: **no algorithm, graph or CSV code in `gui/`.** Python only draws and calls `backend.py`. Pull requests with route logic in Python are rejected.

## 10. Handling failure
- The C++ program is missing or fails to start: a message says where it looked and how to build it. The window opens with Find disabled.
- The C++ program stops while running: a message appears with a Restart button.
- An answer in the wrong format: show "Unexpected answer from backend" and log the raw line. Never crash.
- If the Python window is not stable by the end, the console menu in `app/` is the final screen. The core and the results are the same.
