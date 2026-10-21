# Karachi Smart Route Finder GUI

The desktop app uses Python and Tkinter for its interface. The C++ routing engine and its line-based protocol remain the source of place, road, and route data.

## Navigation layout

- A compact header identifies the project and shows whether the C++ engine is connected.
- A left-hand trip panel has searchable start and destination fields, shortest/fastest choice, algorithm choice, **Find Shortest Route** (or **Find Fastest Route**), and **Clear Route**.
- The route summary shows the calculated distance and estimated travel time. A scrollable directions list shows each place and the draft road segment between stops.
- The map takes most of the window. It displays OpenStreetMap raster tiles for Karachi, approximate project place markers, and a blue route overlay. Pan with the left mouse button, zoom with the wheel or map controls, and use the reset control to return to Karachi.
- Algorithm comparison and optional demo-road blocking remain available without crowding the trip controls. Turn on **Show demo road links** before right-clicking a link to block or reopen it.
- A status line reports engine, route, and map-tile errors.

The white and light-grey panels, green trip controls, restrained borders, and readable Segoe UI typography are designed to feel like a contemporary navigation app while keeping the C++ project features visible.

## OpenStreetMap tiles

The map requests only tiles visible in the current viewport from `https://tile.openstreetmap.org/{z}/{x}/{y}.png`. Requests run in a small worker pool so the interface remains responsive. The app identifies itself with a descriptive User-Agent and caches tiles in the user's application cache, honoring server cache headers and using conditional requests when cached tiles expire. It does not prefetch tiles.

The map always displays a clickable **© OpenStreetMap contributors** attribution linking to the copyright page. Tile availability requires an internet connection and is best-effort. The app does not use a geocoder or live traffic service; search choices come from the project CSV data.

## Draft-data warning

The current place coordinates are approximate and the road links/distances are synthetic draft data. They have not been checked against real streets. The map labels the route network as unverified demo data; route overlays are for demonstrating the C++ algorithms only and must not be used for real navigation.

## GUI boundaries

`gui/main.py` builds the trip form, route details, and comparison dialog. `gui/osm_map.py` draws map tiles and overlays. `gui/backend.py` remains the client for the existing C++ process; route search, CSV loading, and graph data are not reimplemented in Python.
