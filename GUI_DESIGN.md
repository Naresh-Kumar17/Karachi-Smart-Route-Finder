# How the GUI will look

The GUI uses **Python Tkinter**, which is included with most Python installations. This navigation-style preview is built early; real route finding is connected after the C++ core is ready.
This is a plan. The final window can differ a little.

> All place names, routes and numbers in the pictures below are examples, not real results.
>
The routing algorithms stay in C++. Python is only responsible for showing controls and results.

## 1. Visual style
- Use a dark, immersive navigation view with a charcoal city map, blue route line, and bright turn card.
- Keep trip information in compact floating panels over the map.
- Use shaded building blocks, parks, street lines, a route marker, and small map controls to suggest a 3D city view.
- Map controls zoom and reset the schematic preview; the map can be dragged to pan.
- All map locations, roads, and trip numbers in the starter preview are illustrative, not verified navigation data.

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

## 6. Python pieces we will use
| Need | Tkinter widget |
|------|----------|
| Main window | `Tk` |
| Left panel | `Frame`, `Entry`, `Combobox`, `Button` |
| Map | `Canvas` |
| Result bar | `Label` |
| Compare dialog | `Toplevel` with labels or a simple table |
| Search in the drop-down | `Combobox` text search |

Latitude/longitude become screen x/y by scaling the min/max of all places into the map area. Latitude is flipped, because the screen y axis points down.

## 7. Structure in code
```
gui/
  main.py               builds the window and handles buttons
```
The GUI only calls the C++ core. No routing algorithm code lives in `gui/`.

## 8. Fallback
If the GUI is not stable by the end, the console menu in `app/` is the fallback. The core and results stay the same.
