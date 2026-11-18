import base64
import math
import os
import queue
import sqlite3
import tkinter as tk
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from time import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from spatial_index import SpatialIndex


TILE_SIZE = 256
START_LATITUDE = 24.8607
START_LONGITUDE = 67.0011
TILE_URL = "https://tile.openstreetmap.org/{z}/{x}/{y}.png"
USER_AGENT = "KarachiSmartRouteFinder/1.0 (educational desktop mapping application)"
MIN_ZOOM = 9
MAX_ZOOM = 17

COLORS = {
    "text": "#243447",
    "muted": "#64748B",
    "route": "#1685F8",
    "start": "#16A36A",
    "end": "#E24B4B",
    "draft": "#475569",
    "white": "#FFFFFF",
}


def _cache_path():
    if os.name == "nt":
        base = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
    else:
        base = Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache"))
    return base / "KarachiSmartRouteFinder" / "osm_tiles.sqlite3"


def _world_size(zoom):
    return TILE_SIZE * (1 << zoom)


def _longitude_to_pixel(longitude, zoom):
    return (longitude + 180.0) / 360.0 * _world_size(zoom)


def _latitude_to_pixel(latitude, zoom):
    latitude = max(-85.05112878, min(85.05112878, latitude))
    radians = math.radians(latitude)
    mercator_y = (1.0 - math.asinh(math.tan(radians)) / math.pi) / 2.0
    return mercator_y * _world_size(zoom)


def _tile_expiry(headers):
    cache_control = headers.get("Cache-Control", "")
    if "no-store" in cache_control.casefold():
        return None
    for directive in cache_control.split(","):
        directive = directive.strip()
        if directive.startswith("max-age="):
            try:
                return time() + max(0, int(directive.split("=", 1)[1]))
            except ValueError:
                break
    return time() + 7 * 24 * 60 * 60


class OpenStreetMapCanvas(tk.Frame):
    def __init__(self, parent, on_status=None, on_road_menu=None):
        super().__init__(parent, background="#E8EEF2", bd=0, highlightthickness=0)
        self.on_status = on_status or (lambda message: None)
        self.on_road_menu = on_road_menu or (lambda event, road_id: None)
        self.canvas = tk.Canvas(
            self,
            background="#E8EEF2",
            borderwidth=0,
            highlightthickness=0,
            cursor="hand2",
        )
        self.canvas.pack(fill="both", expand=True)

        self.zoom = 11
        self.center_x = _longitude_to_pixel(START_LONGITUDE, self.zoom)
        self.center_y = _latitude_to_pixel(START_LATITUDE, self.zoom)
        self.places = []
        self.roads = []
        self.place_by_id = {}
        self.place_spatial_index = SpatialIndex()
        self.road_spatial_index = SpatialIndex()
        self.road_index_built = False
        self.visible_place_ids = ()
        self.visible_road_ids = ()
        self.route_place_ids = ()
        self.route_road_ids = ()
        self.route_geometries = ()
        self.start_place_id = None
        self.end_place_id = None
        self.uses_osm_data = False
        self.show_draft_links = False
        self.tile_images = {}
        self.pending_tiles = set()
        self.tile_results = queue.Queue()
        self.executor = ThreadPoolExecutor(max_workers=2, thread_name_prefix="osm-tiles")
        self.cache_file = _cache_path()
        self.closed = False
        self.drag_point = None
        self.tooltip_after_id = None
        self.tooltip = None

        self.canvas.bind("<Configure>", self._redraw)
        self.canvas.bind("<MouseWheel>", self._mousewheel_zoom)
        self.canvas.bind("<Button-4>", lambda event: self.zoom_at(1, event.x, event.y))
        self.canvas.bind("<Button-5>", lambda event: self.zoom_at(-1, event.x, event.y))
        self.canvas.bind("<ButtonPress-1>", self._start_pan)
        self.canvas.bind("<B1-Motion>", self._pan)
        self.canvas.bind("<ButtonRelease-1>", self._stop_pan)
        self.canvas.bind("<Leave>", self._hide_tooltip)
        self.canvas.bind("<Button-3>", self._right_click)
        self.after(100, self._drain_tile_results)

    def set_data(self, places, roads, uses_osm_data=False, preserve_spatial_indexes=False):
        self.places = places
        self.roads = roads
        self.place_by_id = {place.id: place for place in places}
        if not preserve_spatial_indexes:
            self.place_spatial_index.build(
                (
                    place.longitude,
                    place.latitude,
                    place.longitude,
                    place.latitude,
                    place.id,
                )
                for place in places
                if place.category.casefold() != "junction"
            )
            self.road_spatial_index.build(())
            self.road_index_built = False
            if self.show_draft_links:
                self._build_road_spatial_index()
        self.uses_osm_data = uses_osm_data
        self._redraw()

    def set_route(self, route):
        if route is None:
            self.route_place_ids = ()
            self.route_road_ids = ()
            self.route_geometries = ()
        else:
            self.route_place_ids = route.place_ids
            self.route_road_ids = route.road_ids
            self.route_geometries = route.road_geometries
            if route.place_ids:
                self.start_place_id = route.place_ids[0]
                self.end_place_id = route.place_ids[-1]
                self.center_on(self.place_by_id[route.place_ids[0]])
        self._redraw()

    def set_selection(self, start_place_id, end_place_id):
        self.start_place_id = start_place_id
        self.end_place_id = end_place_id
        self._redraw()

    def set_draft_links_visible(self, visible):
        self.show_draft_links = visible
        if visible and not self.road_index_built:
            self._build_road_spatial_index()
        self._redraw()

    def _build_road_spatial_index(self):
        def road_bounds():
            for road in self.roads:
                start = self.place_by_id.get(road.from_id)
                end = self.place_by_id.get(road.to_id)
                if start is None or end is None:
                    continue
                yield (
                    min(start.longitude, end.longitude),
                    min(start.latitude, end.latitude),
                    max(start.longitude, end.longitude),
                    max(start.latitude, end.latitude),
                    road.id,
                )

        self.road_spatial_index.build(road_bounds())
        self.road_index_built = True

    def zoom_at(self, change, x=None, y=None):
        next_zoom = max(MIN_ZOOM, min(MAX_ZOOM, self.zoom + change))
        if next_zoom == self.zoom:
            return
        width = max(1, self.canvas.winfo_width())
        height = max(1, self.canvas.winfo_height())
        x = width / 2 if x is None else x
        y = height / 2 if y is None else y
        multiplier = 2 ** (next_zoom - self.zoom)
        self.center_x = (self.center_x + x - width / 2) * multiplier - x + width / 2
        self.center_y = (self.center_y + y - height / 2) * multiplier - y + height / 2
        self.zoom = next_zoom
        self._redraw()

    def reset_view(self):
        self.zoom = 11
        self.center_x = _longitude_to_pixel(START_LONGITUDE, self.zoom)
        self.center_y = _latitude_to_pixel(START_LATITUDE, self.zoom)
        self._redraw()

    def center_on(self, place):
        self.center_x = _longitude_to_pixel(place.longitude, self.zoom)
        self.center_y = _latitude_to_pixel(place.latitude, self.zoom)
        self._redraw()

    def _visible_tile_range(self, width, height):
        left = self.center_x - width / 2
        top = self.center_y - height / 2
        first_x = math.floor(left / TILE_SIZE)
        last_x = math.floor((left + width) / TILE_SIZE)
        first_y = max(0, math.floor(top / TILE_SIZE))
        last_y = min(
            (1 << self.zoom) - 1,
            math.floor((top + height) / TILE_SIZE),
        )
        return left, top, first_x, last_x, first_y, last_y

    def _request_tile(self, z, x, y):
        count = 1 << z
        x = x % count
        key = (z, x, y)
        if key in self.tile_images or key in self.pending_tiles:
            return
        self.pending_tiles.add(key)
        self.executor.submit(self._load_tile, key)

    def _load_tile(self, key):
        z, x, y = key
        try:
            self.cache_file.parent.mkdir(parents=True, exist_ok=True)
            connection = sqlite3.connect(self.cache_file, timeout=5)
            try:
                connection.execute(
                    "CREATE TABLE IF NOT EXISTS tiles ("
                    "z INTEGER, x INTEGER, y INTEGER, image BLOB NOT NULL, "
                    "expires REAL NOT NULL, etag TEXT, modified TEXT, "
                    "PRIMARY KEY (z, x, y))"
                )
                row = connection.execute(
                    "SELECT image, expires, etag, modified FROM tiles "
                    "WHERE z = ? AND x = ? AND y = ?",
                    key,
                ).fetchone()
                now = time()
                if row is not None and row[1] > now:
                    self.tile_results.put((key, row[0], None))
                    return

                headers = {"User-Agent": USER_AGENT}
                if row is not None and row[2]:
                    headers["If-None-Match"] = row[2]
                if row is not None and row[3]:
                    headers["If-Modified-Since"] = row[3]
                request = Request(TILE_URL.format(z=z, x=x, y=y), headers=headers)

                try:
                    with urlopen(request, timeout=10) as response:
                        image_data = response.read()
                        expires = _tile_expiry(response.headers)
                        etag = response.headers.get("ETag")
                        modified = response.headers.get("Last-Modified")
                except HTTPError as error:
                    if error.code != 304 or row is None:
                        raise
                    image_data = row[0]
                    expires = _tile_expiry(error.headers)
                    etag = error.headers.get("ETag") or row[2]
                    modified = error.headers.get("Last-Modified") or row[3]

                if expires is None:
                    connection.execute(
                        "DELETE FROM tiles WHERE z = ? AND x = ? AND y = ?",
                        key,
                    )
                else:
                    connection.execute(
                        "INSERT OR REPLACE INTO tiles "
                        "(z, x, y, image, expires, etag, modified) VALUES (?, ?, ?, ?, ?, ?, ?)",
                        (z, x, y, image_data, expires, etag, modified),
                    )
                connection.commit()
                self.tile_results.put((key, image_data, None))
            finally:
                connection.close()
        except (OSError, sqlite3.Error, URLError, ValueError) as error:
            self.tile_results.put((key, None, str(error)))

    def _drain_tile_results(self):
        if self.closed:
            return
        changed = False
        errors = []
        while True:
            try:
                key, image_data, error = self.tile_results.get_nowait()
            except queue.Empty:
                break
            self.pending_tiles.discard(key)
            if error:
                errors.append(error)
                continue
            try:
                self.tile_images[key] = tk.PhotoImage(
                    master=self.canvas,
                    data=base64.b64encode(image_data),
                )
                changed = True
            except tk.TclError as image_error:
                errors.append(str(image_error))
        if len(self.tile_images) > 100:
            for key in list(self.tile_images)[: len(self.tile_images) - 80]:
                del self.tile_images[key]
        if changed:
            self._redraw()
        if errors:
            self.on_status(f"Map tiles unavailable: {errors[0]}")
        self.after(100, self._drain_tile_results)

    def _redraw(self, event=None):
        if self.closed:
            return
        canvas = self.canvas
        width = max(1, event.width if event else canvas.winfo_width())
        height = max(1, event.height if event else canvas.winfo_height())
        canvas.delete("map")
        left, top, first_x, last_x, first_y, last_y = self._visible_tile_range(width, height)
        geographic_bounds = self._visible_geographic_bounds(width, height)
        self.visible_place_ids = self._query_visible_ids(
            self.place_spatial_index,
            geographic_bounds,
        )
        self.visible_road_ids = (
            self._query_visible_ids(self.road_spatial_index, geographic_bounds)
            if self.show_draft_links
            else ()
        )
        for tile_x in range(first_x, last_x + 1):
            for tile_y in range(first_y, last_y + 1):
                key = (self.zoom, tile_x % (1 << self.zoom), tile_y)
                x = tile_x * TILE_SIZE - left
                y = tile_y * TILE_SIZE - top
                image = self.tile_images.get(key)
                if image is not None:
                    canvas.create_image(x, y, image=image, anchor="nw", tags=("map", "tile"))
                else:
                    canvas.create_rectangle(
                        x,
                        y,
                        x + TILE_SIZE,
                        y + TILE_SIZE,
                        fill="#E8EEF2",
                        outline="#DCE5EA",
                        tags=("map", "tile"),
                    )
                    self._request_tile(*key)

        if self.show_draft_links:
            self._draw_roads()
        self._draw_route()
        self._draw_places()
        self._draw_map_controls(width, height)
        self._draw_attribution(width, height)
        self._draw_data_badge()

    def _visible_geographic_bounds(self, width, height):
        world_size = _world_size(self.zoom)
        left = self.center_x - width / 2 - 25
        right = self.center_x + width / 2 + 25
        top = max(0, self.center_y - height / 2 - 25)
        bottom = min(world_size, self.center_y + height / 2 + 25)

        def longitude(pixel_x):
            return (pixel_x % world_size) / world_size * 360.0 - 180.0

        def latitude(pixel_y):
            mercator_y = 1.0 - 2.0 * pixel_y / world_size
            return math.degrees(math.atan(math.sinh(math.pi * mercator_y)))

        north = latitude(top)
        south = latitude(bottom)
        if right - left >= world_size:
            longitude_ranges = [(-180.0, 180.0)]
        else:
            west = longitude(left)
            east = longitude(right)
            longitude_ranges = (
                [(west, east)]
                if west <= east
                else [(west, 180.0), (-180.0, east)]
            )
        return [
            (west, south, east, north)
            for west, east in longitude_ranges
        ]

    @staticmethod
    def _query_visible_ids(index, bounds):
        visible_ids = set()
        for rectangle in bounds:
            visible_ids.update(index.query(rectangle))
        return tuple(sorted(visible_ids))

    def _screen_position(self, latitude, longitude):
        width = self.canvas.winfo_width()
        height = self.canvas.winfo_height()
        world_x = _longitude_to_pixel(longitude, self.zoom)
        world_y = _latitude_to_pixel(latitude, self.zoom)
        world_size = _world_size(self.zoom)
        delta_x = (world_x - self.center_x + world_size / 2) % world_size - world_size / 2
        return width / 2 + delta_x, height / 2 + world_y - self.center_y

    def _draw_roads(self):
        for road_id in self.visible_road_ids:
            road = self.roads[road_id]
            start = self.place_by_id.get(road.from_id)
            end = self.place_by_id.get(road.to_id)
            if start is None or end is None:
                continue
            x1, y1 = self._screen_position(start.latitude, start.longitude)
            x2, y2 = self._screen_position(end.latitude, end.longitude)
            width = self.canvas.winfo_width()
            height = self.canvas.winfo_height()
            if (
                max(x1, x2) < -20
                or min(x1, x2) > width + 20
                or max(y1, y2) < -20
                or min(y1, y2) > height + 20
            ):
                continue
            tag = f"road:{road.id}"
            canvas = self.canvas
            canvas.create_line(
                x1, y1, x2, y2,
                fill=COLORS["white"],
                width=7,
                tags=("map", tag),
            )
            canvas.create_line(
                x1, y1, x2, y2,
                fill="#C87824" if road.blocked else "#526477",
                width=2,
                dash=(5, 4) if road.blocked else (3, 3),
                arrow="last" if road.one_way and not road.blocked else "none",
                tags=("map", tag),
            )
            canvas.tag_bind(
                tag,
                "<Button-3>",
                lambda event, road_id=road.id: self.on_road_menu(event, road_id),
            )
            canvas.tag_bind(
                tag,
                "<Enter>",
                lambda event, road=road: self._show_tooltip(
                    event,
                    f"{road.name} · {road.distance_km:.1f} km",
                ),
            )
            canvas.tag_bind(tag, "<Leave>", self._hide_tooltip)

    def _draw_route(self):
        for index, road_id in enumerate(self.route_road_ids):
            road = self.roads[road_id] if road_id < len(self.roads) else None
            if road is None:
                continue
            start = self.place_by_id.get(road.from_id)
            end = self.place_by_id.get(road.to_id)
            if start is None or end is None:
                continue
            geometry = self.route_geometries[index] if index < len(self.route_geometries) else ()
            coordinates = geometry or (
                (start.latitude, start.longitude),
                (end.latitude, end.longitude),
            )
            points = [
                coordinate
                for latitude, longitude in coordinates
                for coordinate in self._screen_position(latitude, longitude)
            ]
            self.canvas.create_line(
                *points,
                fill=COLORS["white"],
                width=11,
                capstyle="round",
                tags=("map", "route"),
            )
            self.canvas.create_line(
                *points,
                fill=COLORS["route"],
                width=6,
                capstyle="round",
                tags=("map", "route"),
            )

    def _draw_places(self):
        for place_id in self.visible_place_ids:
            place = self.place_by_id[place_id]
            if place.category.casefold() == "junction" and place.id not in (
                self.start_place_id,
                self.end_place_id,
            ):
                continue
            x, y = self._screen_position(place.latitude, place.longitude)
            if x < -25 or y < -25 or x > self.canvas.winfo_width() + 25 or y > self.canvas.winfo_height() + 25:
                continue
            is_start = place.id == self.start_place_id
            is_end = place.id == self.end_place_id
            if is_start or is_end:
                color = COLORS["start"] if is_start else COLORS["end"]
                self.canvas.create_oval(
                    x - 13, y - 13, x + 13, y + 13,
                    fill=COLORS["white"],
                    outline=COLORS["white"],
                    width=3,
                    tags=("map", f"place:{place.id}"),
                )
                self.canvas.create_oval(
                    x - 9, y - 9, x + 9, y + 9,
                    fill=color,
                    outline=COLORS["white"],
                    width=2,
                    tags=("map", f"place:{place.id}"),
                )
                label = "A" if is_start else "B"
                self.canvas.create_text(
                    x, y, text=label, fill=COLORS["white"],
                    font=("Segoe UI", 8, "bold"),
                    tags=("map", f"place:{place.id}"),
                )
                self.canvas.create_text(
                    x + 15, y - 12, text=place.name,
                    anchor="w", fill=COLORS["text"],
                    font=("Segoe UI", 9, "bold"),
                    tags=("map", f"place:{place.id}"),
                )
            else:
                color = "#2B8A68" if place.category.casefold() == "hospital" else "#3478A6"
                radius = 5 if place.id in self.route_place_ids else 4
                self.canvas.create_oval(
                    x - radius, y - radius, x + radius, y + radius,
                    fill=color, outline=COLORS["white"], width=1,
                    tags=("map", f"place:{place.id}"),
                )
                if self.zoom >= 13:
                    self.canvas.create_text(
                        x + 8, y - 9, text=place.name, anchor="w",
                        fill=COLORS["text"],
                        font=("Segoe UI", 8),
                        tags=("map", f"place:{place.id}"),
                    )
            tag = f"place:{place.id}"
            self.canvas.tag_bind(
                tag,
                "<Enter>",
                lambda event, place_id=place.id: self._show_tooltip(
                    event,
                    self.place_by_id[place_id].name,
                ),
            )
            self.canvas.tag_bind(tag, "<Leave>", self._hide_tooltip)

    def _draw_map_controls(self, width, height):
        for offset, text, callback in (
            (0, "+", lambda: self.zoom_at(1)),
            (42, "−", lambda: self.zoom_at(-1)),
            (84, "⌖", self.reset_view),
        ):
            x = width - 28
            y = 28 + offset
            control_tag = f"zoom-control:{offset}"
            self.canvas.create_rectangle(
                x - 20, y - 20, x + 20, y + 20,
                fill=COLORS["white"], outline="#D4DDE5",
                tags=("map", "control", control_tag),
            )
            self.canvas.create_text(
                x, y, text=text, fill=COLORS["text"],
                font=("Segoe UI", 15, "bold"),
                tags=("map", "control", control_tag),
            )
            self.canvas.tag_bind(control_tag, "<Button-1>", lambda event, action=callback: action())
            self.canvas.tag_bind(control_tag, "<Enter>", lambda event: self.canvas.configure(cursor="hand2"))
            self.canvas.tag_bind(control_tag, "<Leave>", lambda event: self.canvas.configure(cursor="hand2"))

    def _draw_attribution(self, width, height):
        attribution = "© OpenStreetMap contributors"
        text_id = self.canvas.create_text(
            width - 8, height - 8,
            text=attribution,
            anchor="se",
            fill="#243447",
            font=("Segoe UI", 8, "underline"),
            tags=("map", "attribution"),
        )
        bounds = self.canvas.bbox(text_id)
        if bounds:
            background = self.canvas.create_rectangle(
                bounds[0] - 4, bounds[1] - 2, bounds[2] + 4, bounds[3] + 2,
                fill=COLORS["white"], outline="#D4DDE5",
                tags=("map", "attribution"),
            )
            self.canvas.tag_lower(background, text_id)
        self.canvas.tag_bind(
            "attribution",
            "<Button-1>",
            lambda event: self._open_url("https://www.openstreetmap.org/copyright"),
        )

    def _draw_data_badge(self):
        text = (
            "OPENSTREETMAP ROAD DATA · NO LIVE TRAFFIC"
            if self.uses_osm_data
            else "DEMO DATA · ROADS UNVERIFIED"
        )
        right = 330 if self.uses_osm_data else 222
        self.canvas.create_rectangle(
            14, 14, right, 43,
            fill="#FFF7E8", outline="#E9C98B",
            tags=("map", "data-badge"),
        )
        self.canvas.create_text(
            24, 28,
            text=text,
            anchor="w",
            fill="#805714",
            font=("Segoe UI", 8, "bold"),
            tags=("map", "data-badge"),
        )

    def _open_url(self, url):
        import webbrowser

        webbrowser.open(url)

    def _mousewheel_zoom(self, event):
        self.zoom_at(1 if event.delta > 0 else -1, event.x, event.y)

    def _start_pan(self, event):
        if "control" in self.canvas.gettags("current"):
            return
        self.drag_point = (event.x, event.y)

    def _pan(self, event):
        if self.drag_point is None:
            return
        last_x, last_y = self.drag_point
        self.center_x -= event.x - last_x
        self.center_y -= event.y - last_y
        self.drag_point = (event.x, event.y)
        self._redraw()

    def _stop_pan(self, event):
        self.drag_point = None

    def _right_click(self, event):
        current = self.canvas.find_withtag("current")
        if not current:
            return
        tags = self.canvas.gettags(current[0])
        for tag in tags:
            if tag.startswith("road:"):
                self.on_road_menu(event, int(tag.split(":", 1)[1]))
                break

    def _show_tooltip(self, event, text):
        self._hide_tooltip()
        self.tooltip_after_id = self.after(
            400,
            lambda: self._create_tooltip(event.x_root, event.y_root, text),
        )

    def _create_tooltip(self, x, y, text):
        self.tooltip_after_id = None
        self.tooltip = tk.Toplevel(self)
        self.tooltip.wm_overrideredirect(True)
        self.tooltip.wm_geometry(f"+{x + 12}+{y + 12}")
        tk.Label(
            self.tooltip,
            text=text,
            background=COLORS["white"],
            foreground=COLORS["text"],
            relief="solid",
            borderwidth=1,
            padx=8,
            pady=5,
            font=("Segoe UI", 9),
        ).pack()

    def _hide_tooltip(self, event=None):
        if self.tooltip_after_id is not None:
            self.after_cancel(self.tooltip_after_id)
            self.tooltip_after_id = None
        if self.tooltip is not None:
            self.tooltip.destroy()
            self.tooltip = None

    def close(self):
        self.closed = True
        self._hide_tooltip()
        self.executor.shutdown(wait=False, cancel_futures=True)
