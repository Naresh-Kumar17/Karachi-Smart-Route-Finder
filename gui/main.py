import tkinter as tk
import math
from tkinter import ttk

from backend import BackendError, BackendProtocolError, RouteBackend


COLORS = {
    "window": "#F5F7FA",
    "panel": "#FFFFFF",
    "map": "#EEF2F6",
    "road": "#B8C2CC",
    "place": "#3A4654",
    "route": "#1E6FEB",
    "start": "#1F9D55",
    "end": "#D64545",
    "blocked": "#D64545",
    "text": "#1F2933",
    "secondary": "#617083",
    "border": "#DDE3EA",
    "button": "#1E6FEB",
    "button_hover": "#1558C0",
    "warning": "#FFF1D6",
    "warning_text": "#805500",
}


class RouteFinderApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Karachi Smart Route Finder")
        self.root.geometry("1280x820")
        self.root.minsize(900, 650)
        self.root.configure(background=COLORS["window"])

        self.backend = None
        self.places = []
        self.roads = []
        self.place_by_id = {}
        self.route_result = None
        self.route_algorithm = ""
        self.blocked_ids = []
        self.road_coords = {}
        self.map_zoom = 1.0
        self.map_offset_x = 0.0
        self.map_offset_y = 0.0
        self.pan_start = None
        self.tooltip = None
        self.tooltip_after_id = None
        self.route_after_id = None

        self.start_var = tk.StringVar()
        self.end_var = tk.StringVar()
        self.mode_var = tk.StringVar(value="distance")
        self.algorithm_var = tk.StringVar(value="dijkstra")
        self.status_var = tk.StringVar(value="Starting C++ route engine...")

        self._set_styles()
        self._create_header()
        self._create_layout()
        self._create_status_bar()
        self._start_backend()

        self.root.protocol("WM_DELETE_WINDOW", self._close)

    def _set_styles(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure(
            "TFrame",
            background=COLORS["window"],
        )
        style.configure(
            "Card.TFrame",
            background=COLORS["panel"],
        )
        style.configure(
            "TLabel",
            background=COLORS["window"],
            foreground=COLORS["text"],
            font=("Segoe UI", 9),
        )
        style.configure(
            "Card.TLabel",
            background=COLORS["panel"],
            foreground=COLORS["text"],
        )
        style.configure(
            "Title.TLabel",
            background=COLORS["panel"],
            foreground=COLORS["text"],
            font=("Segoe UI", 15, "bold"),
        )
        style.configure(
            "Section.TLabel",
            background=COLORS["panel"],
            foreground=COLORS["text"],
            font=("Segoe UI", 10, "bold"),
        )
        style.configure(
            "Muted.TLabel",
            background=COLORS["panel"],
            foreground=COLORS["secondary"],
            font=("Segoe UI", 8),
        )
        style.configure(
            "TButton",
            font=("Segoe UI", 9, "bold"),
            padding=(10, 7),
            borderwidth=1,
        )
        style.map(
            "Primary.TButton",
            background=[("disabled", "#AAB6C4"), ("active", COLORS["button_hover"]), ("!disabled", COLORS["button"])],
            foreground=[("disabled", "#F5F7FA"), ("!disabled", "#FFFFFF")],
        )
        style.configure(
            "Primary.TButton",
            background=COLORS["button"],
            foreground="#FFFFFF",
        )
        style.configure(
            "TCombobox",
            padding=5,
            fieldbackground="#FFFFFF",
            foreground=COLORS["text"],
        )
        style.configure(
            "Treeview",
            rowheight=25,
            font=("Segoe UI", 9),
        )
        style.configure(
            "Treeview.Heading",
            font=("Segoe UI", 9, "bold"),
        )

    def _create_header(self):
        header = ttk.Frame(self.root, style="Card.TFrame", padding=(18, 10))
        header.pack(fill="x", padx=15, pady=(12, 0))

        ttk.Label(
            header,
            text="Karachi Smart Route Finder",
            style="Title.TLabel",
        ).pack(side="left")

        self.engine_badge = ttk.Label(
            header,
            text="ENGINE STARTING",
            style="Muted.TLabel",
        )
        self.engine_badge.pack(side="right")

    def _create_layout(self):
        body = ttk.Frame(self.root, padding=(15, 12, 15, 10))
        body.pack(fill="both", expand=True)
        body.columnconfigure(1, weight=1)
        body.rowconfigure(0, weight=1)

        self.left_panel = ttk.Frame(body, width=265)
        self.left_panel.grid(row=0, column=0, sticky="nsw", padx=(0, 12))
        self.left_panel.grid_propagate(False)
        self.left_panel.rowconfigure(1, weight=1)

        self._create_route_controls(self.left_panel)
        self._create_blocked_roads_panel(self.left_panel)

        right_side = ttk.Frame(body)
        right_side.grid(row=0, column=1, sticky="nsew")
        right_side.columnconfigure(0, weight=1)
        right_side.rowconfigure(0, weight=1)

        self._create_map(right_side)
        self._create_result_panel(right_side)

    def _create_route_controls(self, parent):
        panel = ttk.LabelFrame(parent, text="Find a route", padding=12)
        panel.grid(row=0, column=0, sticky="new", pady=(0, 10))
        panel.columnconfigure(0, weight=1)

        ttk.Label(
            panel,
            text="Pick two places in Karachi",
            style="Muted.TLabel",
        ).grid(row=0, column=0, sticky="w", pady=(0, 10))

        ttk.Label(panel, text="From", style="Card.TLabel").grid(row=1, column=0, sticky="w")
        self.start_box = ttk.Combobox(
            panel,
            textvariable=self.start_var,
            state="normal",
        )
        self.start_box.grid(row=2, column=0, sticky="ew", pady=(3, 9))
        self.start_box.bind("<<ComboboxSelected>>", self._selection_changed)
        self.start_box.bind(
            "<KeyRelease>",
            lambda event: self._filter_places(self.start_box, self.start_var),
        )

        ttk.Label(panel, text="To", style="Card.TLabel").grid(row=3, column=0, sticky="w")
        self.end_box = ttk.Combobox(
            panel,
            textvariable=self.end_var,
            state="normal",
        )
        self.end_box.grid(row=4, column=0, sticky="ew", pady=(3, 11))
        self.end_box.bind("<<ComboboxSelected>>", self._selection_changed)
        self.end_box.bind(
            "<KeyRelease>",
            lambda event: self._filter_places(self.end_box, self.end_var),
        )

        ttk.Label(panel, text="Cost", style="Card.TLabel").grid(row=5, column=0, sticky="w")
        cost_frame = ttk.Frame(panel, style="Card.TFrame")
        cost_frame.grid(row=6, column=0, sticky="ew")
        ttk.Radiobutton(
            cost_frame,
            text="Shortest distance",
            variable=self.mode_var,
            value="distance",
        ).pack(anchor="w", pady=(2, 1))
        ttk.Radiobutton(
            cost_frame,
            text="Fastest time",
            variable=self.mode_var,
            value="time",
        ).pack(anchor="w", pady=(1, 6))

        ttk.Label(panel, text="Algorithm", style="Card.TLabel").grid(row=7, column=0, sticky="w")
        algorithm_frame = ttk.Frame(panel, style="Card.TFrame")
        algorithm_frame.grid(row=8, column=0, sticky="ew")
        ttk.Radiobutton(
            algorithm_frame,
            text="Dijkstra",
            variable=self.algorithm_var,
            value="dijkstra",
        ).pack(anchor="w", pady=(2, 1))
        ttk.Radiobutton(
            algorithm_frame,
            text="A*",
            variable=self.algorithm_var,
            value="astar",
        ).pack(anchor="w", pady=(1, 6))

        self.find_button = ttk.Button(
            panel,
            text="Find route",
            style="Primary.TButton",
            command=self._find_route,
            state="disabled",
        )
        self.find_button.grid(row=9, column=0, sticky="ew", pady=(4, 5))

        self.compare_button = ttk.Button(
            panel,
            text="Compare both",
            command=self._compare_routes,
            state="disabled",
        )
        self.compare_button.grid(row=10, column=0, sticky="ew")

        self.restart_button = ttk.Button(
            panel,
            text="Restart C++ engine",
            command=self._start_backend,
            state="disabled",
        )
        self.restart_button.grid(row=11, column=0, sticky="ew", pady=(8, 0))

    def _create_blocked_roads_panel(self, parent):
        panel = ttk.LabelFrame(parent, text="Blocked roads", padding=10)
        panel.grid(row=1, column=0, sticky="nsew")
        panel.columnconfigure(0, weight=1)
        panel.rowconfigure(1, weight=1)

        ttk.Label(
            panel,
            text="Right-click a road on the map to block or reopen it.",
            style="Muted.TLabel",
            wraplength=225,
            justify="left",
        ).grid(row=0, column=0, sticky="w", pady=(0, 7))

        self.blocked_list = tk.Listbox(
            panel,
            height=5,
            font=("Segoe UI", 8),
            background="#FFFFFF",
            foreground=COLORS["text"],
            selectbackground=COLORS["button"],
            selectforeground="#FFFFFF",
            borderwidth=1,
            relief="solid",
            highlightthickness=0,
            activestyle="none",
        )
        self.blocked_list.grid(row=1, column=0, sticky="nsew")
        self.blocked_list.bind("<<ListboxSelect>>", self._blocked_selection_changed)

        self.unblock_button = ttk.Button(
            panel,
            text="Unblock selected",
            command=self._unblock_selected,
            state="disabled",
        )
        self.unblock_button.grid(row=2, column=0, sticky="ew", pady=(7, 0))

    def _create_map(self, parent):
        panel = ttk.LabelFrame(parent, text="Karachi road map", padding=4)
        panel.grid(row=0, column=0, sticky="nsew", pady=(0, 10))
        panel.rowconfigure(0, weight=1)
        panel.columnconfigure(0, weight=1)

        self.map_canvas = tk.Canvas(
            panel,
            background=COLORS["map"],
            highlightthickness=0,
            borderwidth=0,
            cursor="crosshair",
        )
        self.map_canvas.grid(row=0, column=0, sticky="nsew")
        self.map_canvas.bind("<Configure>", self._draw_map)
        self.map_canvas.bind("<MouseWheel>", self._zoom_with_wheel)
        self.map_canvas.bind("<Button-4>", lambda event: self._zoom(1.15, event.x, event.y))
        self.map_canvas.bind("<Button-5>", lambda event: self._zoom(1 / 1.15, event.x, event.y))
        self.map_canvas.bind("<ButtonPress-2>", self._start_pan)
        self.map_canvas.bind("<B2-Motion>", self._pan_map)
        self.map_canvas.bind("<ButtonRelease-2>", self._stop_pan)
        self._create_map_controls(panel)
        self._create_legend(panel)

    def _create_map_controls(self, parent):
        controls = ttk.Frame(parent, style="Card.TFrame", padding=3)
        controls.place(relx=0.02, rely=0.98, anchor="sw")

        ttk.Button(controls, text="+", width=3, command=lambda: self._zoom(1.2)).pack(side="left", padx=2)
        ttk.Button(controls, text="−", width=3, command=lambda: self._zoom(1 / 1.2)).pack(side="left", padx=2)
        ttk.Button(controls, text="Reset view", command=self._reset_view).pack(side="left", padx=2)

    def _create_legend(self, parent):
        legend = ttk.Frame(parent, style="Card.TFrame", padding=(7, 4))
        legend.place(relx=0.98, rely=0.98, anchor="se")

        for color, label, mark in (
            (COLORS["road"], "road", "━"),
            (COLORS["route"], "route", "━"),
            (COLORS["blocked"], "blocked", "×"),
            (COLORS["place"], "hospital", "■"),
        ):
            ttk.Label(
                legend,
                text=f"{mark} {label}",
                style="Card.TLabel",
                foreground=color,
                font=("Segoe UI", 8),
            ).pack(side="left", padx=3)

    def _create_result_panel(self, parent):
        panel = ttk.LabelFrame(parent, text="Route result", padding=(12, 8))
        panel.grid(row=1, column=0, sticky="ew")
        panel.columnconfigure(0, weight=1)

        self.route_text = ttk.Label(
            panel,
            text="Choose two places and find a route.",
            style="Card.TLabel",
            wraplength=900,
        )
        self.route_text.grid(row=0, column=0, columnspan=4, sticky="w")

        self.distance_value = self._metric(panel, 1, "—", "distance")
        self.time_value = self._metric(panel, 2, "—", "estimated time")
        self.explored_value = self._metric(panel, 3, "—", "places explored")

        self.algorithm_result = ttk.Label(
            panel,
            text="",
            style="Muted.TLabel",
        )
        self.algorithm_result.grid(row=1, column=4, sticky="e", padx=(20, 0))

    def _metric(self, parent, column, value, caption):
        box = ttk.Frame(parent, style="Card.TFrame")
        box.grid(row=1, column=column, sticky="w", padx=(0, 24), pady=(9, 0))
        value_label = ttk.Label(
            box,
            text=value,
            style="Card.TLabel",
            font=("Segoe UI", 15, "bold"),
        )
        value_label.pack(anchor="w")
        ttk.Label(
            box,
            text=caption,
            style="Muted.TLabel",
        ).pack(anchor="w")
        return value_label

    def _create_status_bar(self):
        status = ttk.Frame(self.root, style="Card.TFrame", padding=(16, 6))
        status.pack(fill="x", padx=15, pady=(0, 7))

        self.status_label = ttk.Label(
            status,
            textvariable=self.status_var,
            style="Muted.TLabel",
            anchor="w",
        )
        self.status_label.pack(fill="x")

        self.data_warning = ttk.Label(
            status,
            text="DRAFT DATA: map connections and distances are estimates; verify them before relying on routes.",
            style="Muted.TLabel",
            anchor="w",
        )
        self.data_warning.pack(fill="x", pady=(2, 0))

    def _start_backend(self):
        self.status_var.set("Starting C++ route engine...")
        self.engine_badge.configure(text="ENGINE STARTING")
        self.restart_button.configure(state="disabled")

        try:
            if self.backend is not None:
                self.backend.close()
            self.backend = RouteBackend()
            self.places = self.backend.places()
            self.roads = self.backend.roads()
        except (BackendError, BackendProtocolError) as error:
            failed_backend = self.backend
            self.backend = None
            if failed_backend is not None:
                failed_backend.close()
            self.engine_badge.configure(text="ENGINE OFFLINE")
            self.status_var.set(str(error))
            self.restart_button.configure(state="normal")
            self._update_action_states()
            self._draw_map(None)
            return

        self.place_by_id = {place.id: place for place in self.places}
        place_names = [place.name for place in self.places]
        self.start_box.configure(values=place_names)
        self.end_box.configure(values=place_names)
        if place_names:
            self.start_var.set(self._default_place(place_names, "Keamari", 0))
            self.end_var.set(
                self._default_place(place_names, "Jinnah International Airport", min(1, len(place_names) - 1))
            )

        self.engine_badge.configure(text="C++ ENGINE CONNECTED")
        self.status_var.set(f"Loaded {len(self.places)} places and {len(self.roads)} draft roads.")
        self._refresh_blocked_roads()
        self._draw_map(None)
        self._update_action_states()

    def _default_place(self, names, desired, fallback):
        for name in names:
            if name.casefold() == desired.casefold():
                return name
        return names[fallback]

    def _filter_places(self, box, variable):
        query = variable.get().casefold().strip()
        all_names = [place.name for place in self.places]
        matches = [name for name in all_names if query in name.casefold()]
        box.configure(values=matches if query else all_names)
        self._update_action_states()

    def _draw_grid(self, width, height):
        for x in range(0, width, 32):
            self.map_canvas.create_line(x, 0, x, height, fill="#E5EAF0", tags=("grid",))
        for y in range(0, height, 32):
            self.map_canvas.create_line(0, y, width, y, fill="#E5EAF0", tags=("grid",))

    def _calculate_positions(self, width, height):
        if not self.places:
            self.place_positions = {}
            return

        latitudes = [place.latitude for place in self.places]
        mean_latitude = sum(latitudes) / len(latitudes)
        longitude_scale = max(0.1, abs(math.cos(math.radians(mean_latitude))))
        points = [
            (place.longitude * longitude_scale, place.latitude)
            for place in self.places
        ]
        min_x = min(point[0] for point in points)
        max_x = max(point[0] for point in points)
        min_y = min(point[1] for point in points)
        max_y = max(point[1] for point in points)
        span_x = max(max_x - min_x, 0.001)
        span_y = max(max_y - min_y, 0.001)
        margin = 38
        scale = min(
            max(1, width - margin * 2) / span_x,
            max(1, height - margin * 2) / span_y,
        )
        drawn_width = span_x * scale
        drawn_height = span_y * scale
        offset_x = (width - drawn_width) / 2
        offset_y = (height - drawn_height) / 2

        self.base_positions = {}
        for place, point in zip(self.places, points):
            x = offset_x + (point[0] - min_x) * scale
            y = offset_y + (max_y - point[1]) * scale
            self.base_positions[place.id] = (x, y)

        center_x = width / 2
        center_y = height / 2
        self.place_positions = {
            place_id: (
                center_x + (x - center_x) * self.map_zoom + self.map_offset_x,
                center_y + (y - center_y) * self.map_zoom + self.map_offset_y,
            )
            for place_id, (x, y) in self.base_positions.items()
        }

    def _draw_roads(self):
        canvas = self.map_canvas
        for road in self.roads:
            start = self.place_positions.get(road.from_id)
            end = self.place_positions.get(road.to_id)
            if start is None or end is None:
                continue

            x1, y1 = start
            x2, y2 = end
            road_tag = f"road:{road.id}"
            self.road_coords[road.id] = (x1, y1, x2, y2)
            color = COLORS["blocked"] if road.blocked else COLORS["road"]
            line_width = self._road_width(road.road_type)
            dash = (5, 3) if road.blocked else None

            canvas.create_line(
                x1,
                y1,
                x2,
                y2,
                fill=COLORS["map"],
                width=12,
                tags=("map", road_tag, f"road-hit:{road.id}"),
            )
            line_options = {
                "fill": color,
                "width": line_width,
                "tags": ("map", road_tag),
            }
            if dash is not None:
                line_options["dash"] = dash
            if road.one_way and not road.blocked:
                line_options["arrow"] = "last"
            canvas.create_line(x1, y1, x2, y2, **line_options)

            if road.blocked:
                middle_x = (x1 + x2) / 2
                middle_y = (y1 + y2) / 2
                canvas.create_text(
                    middle_x,
                    middle_y,
                    text="×",
                    fill=COLORS["blocked"],
                    font=("Segoe UI", 13, "bold"),
                    tags=("map", road_tag),
                )

            canvas.tag_bind(
                road_tag,
                "<Button-3>",
                lambda event, road_id=road.id: self._show_road_menu(event, road_id),
            )
            canvas.tag_bind(
                road_tag,
                "<Enter>",
                lambda event, road_id=road.id: self._show_tooltip(
                    event,
                    self._road_tooltip(road_id),
                ),
            )
            canvas.tag_bind(road_tag, "<Leave>", self._hide_tooltip)

    def _draw_route_endpoints(self):
        if self.route_result is None or not self.route_result.place_ids:
            return

        start_id = self.route_result.place_ids[0]
        end_id = self.route_result.place_ids[-1]
        self._draw_endpoint(start_id, "A", COLORS["start"])
        if end_id != start_id:
            self._draw_endpoint(end_id, "B", COLORS["end"])

    def _draw_endpoint(self, place_id, letter, color):
        position = self.place_positions.get(place_id)
        if position is None:
            return
        x, y = position
        radius = 9
        self.map_canvas.create_oval(
            x - radius,
            y - radius,
            x + radius,
            y + radius,
            fill=color,
            outline="#FFFFFF",
            width=2,
            tags=("map", "route", "place-marker"),
        )
        self.map_canvas.create_text(
            x,
            y,
            text=letter,
            fill="#FFFFFF",
            font=("Segoe UI", 8, "bold"),
            tags=("map", "route", "place-marker"),
        )

    def _draw_places(self):
        for place in self.places:
            position = self.place_positions.get(place.id)
            if position is None:
                continue
            x, y = position
            is_hospital = place.category.casefold() == "hospital"
            size = 6
            marker_tag = f"place:{place.id}"
            if is_hospital:
                self.map_canvas.create_rectangle(
                    x - size,
                    y - size,
                    x + size,
                    y + size,
                    fill=COLORS["place"],
                    outline="#FFFFFF",
                    width=1,
                    tags=("map", marker_tag, "hospital"),
                )
            else:
                self.map_canvas.create_oval(
                    x - size,
                    y - size,
                    x + size,
                    y + size,
                    fill=COLORS["place"],
                    outline="#FFFFFF",
                    width=1,
                    tags=("map", marker_tag, "place-marker"),
                )

            if self.route_result is not None and place.id in (
                self.route_result.place_ids[0],
                self.route_result.place_ids[-1],
            ):
                continue

            self.map_canvas.tag_bind(
                marker_tag,
                "<Enter>",
                lambda event, place_id=place.id: self._show_tooltip(
                    event,
                    self._place_tooltip(place_id),
                ),
            )
            self.map_canvas.tag_bind(marker_tag, "<Leave>", self._hide_tooltip)

    def _draw_map(self, event, draw_route=True):
        if not hasattr(self, "map_canvas"):
            return

        canvas = self.map_canvas
        width = event.width if event is not None else canvas.winfo_width()
        height = event.height if event is not None else canvas.winfo_height()
        if width < 120 or height < 120:
            return

        canvas.delete("all")
        self.road_coords = {}
        self._draw_grid(width, height)
        self._calculate_positions(width, height)

        if not self.places:
            canvas.create_text(
                width / 2,
                height / 2,
                text="C++ route engine is offline.\nBuild the project and restart the engine.",
                fill=COLORS["secondary"],
                font=("Segoe UI", 11),
                justify="center",
            )
            return

        self._draw_roads()
        if self.route_result is not None and draw_route:
            self._draw_route_static()
        self._draw_places()
        if self.route_result is not None and draw_route:
            self._draw_route_endpoints()

    def _draw_route_static(self):
        for road_id in self.route_result.road_ids:
            coords = self.road_coords.get(road_id)
            if coords is not None:
                self.map_canvas.create_line(
                    *coords,
                    fill=COLORS["route"],
                    width=5,
                    capstyle="round",
                    tags=("map", "route"),
                )

    def _road_width(self, road_type):
        return {
            "street": 1.5,
            "main": 2.5,
            "expressway": 4,
        }.get(road_type, 2)

    def _place_tooltip(self, place_id):
        place = self.place_by_id[place_id]
        return f"{place.name}\n{place.category}"

    def _road_tooltip(self, road_id):
        road = self.roads[road_id]
        start = self.place_by_id[road.from_id].name
        end = self.place_by_id[road.to_id].name
        direction = "one-way" if road.one_way else "two-way"
        state = "blocked" if road.blocked else "open"
        return (
            f"{road.name}\n{start} ↔ {end}\n"
            f"{road.distance_km:.2f} km · {road.road_type} · {direction} · {state}"
        )

    def _show_tooltip(self, event, text):
        self._hide_tooltip()
        self.tooltip_after_id = self.root.after(
            450,
            lambda: self._create_tooltip(event.x_root, event.y_root, text),
        )

    def _create_tooltip(self, x, y, text):
        self.tooltip_after_id = None
        self.tooltip = tk.Toplevel(self.root)
        self.tooltip.wm_overrideredirect(True)
        self.tooltip.wm_geometry(f"+{x + 12}+{y + 12}")
        tk.Label(
            self.tooltip,
            text=text,
            justify="left",
            background="#FFFFFF",
            foreground=COLORS["text"],
            relief="solid",
            borderwidth=1,
            padx=7,
            pady=5,
            font=("Segoe UI", 8),
        ).pack()

    def _hide_tooltip(self, event=None):
        if self.tooltip_after_id is not None:
            self.root.after_cancel(self.tooltip_after_id)
            self.tooltip_after_id = None
        if self.tooltip is not None:
            self.tooltip.destroy()
            self.tooltip = None

    def _show_road_menu(self, event, road_id):
        road = self.roads[road_id]
        menu = tk.Menu(self.root, tearoff=False)
        if road.blocked:
            menu.add_command(
                label="Unblock road",
                command=lambda: self._set_road_blocked(road_id, False),
            )
        else:
            menu.add_command(
                label="Block road",
                command=lambda: self._set_road_blocked(road_id, True),
            )
        menu.tk_popup(event.x_root, event.y_root)

    def _find_route(self):
        if self.backend is None:
            self._show_backend_error("The C++ route engine is offline.")
            return
        if not self._selected_places_valid():
            self.status_var.set("Select a valid start and destination.")
            return

        self._cancel_route_animation()
        try:
            result = self.backend.route(
                self.start_var.get(),
                self.end_var.get(),
                self.mode_var.get(),
                self.algorithm_var.get(),
            )
        except (BackendError, BackendProtocolError) as error:
            self._show_backend_error(str(error))
            return

        self.route_result = result
        self.route_algorithm = self.algorithm_var.get()
        if result is None:
            self.route_text.configure(
                text=(
                    f"No route found between {self.start_var.get()} and "
                    f"{self.end_var.get()} with the currently open roads."
                )
            )
            self.distance_value.configure(text="—")
            self.time_value.configure(text="—")
            self.explored_value.configure(text="—")
            self.algorithm_result.configure(text="")
            self.status_var.set("No route found. Try reopening a blocked road.")
            self._draw_map(None)
            return

        names = [
            self.place_by_id[place_id].name
            for place_id in result.place_ids
        ]
        if len(result.place_ids) == 1:
            self.route_text.configure(text=f"Same place: {names[0]} (0 km)")
        else:
            self.route_text.configure(text="Route: " + " → ".join(names))
        self.distance_value.configure(text=f"{result.distance_km:.1f} km")
        self.time_value.configure(text=f"~{result.time_min:.0f} min")
        self.explored_value.configure(text=str(result.explored))
        algorithm_name = "A*" if self.route_algorithm == "astar" else "Dijkstra"
        mode_name = "fastest time" if self.mode_var.get() == "time" else "shortest distance"
        self.algorithm_result.configure(text=f"{algorithm_name} · {mode_name}")
        self.status_var.set("Route found.")
        self._draw_map(None, draw_route=False)
        self._animate_selected_route()

    def _animate_selected_route(self):
        if self.route_result is None:
            return
        self._draw_route_endpoints()
        self.route_after_id = self.root.after(120, lambda: self._draw_route_segment(0))

    def _draw_route_segment(self, segment_index):
        if self.route_result is None or segment_index >= len(self.route_result.road_ids):
            return
        road_id = self.route_result.road_ids[segment_index]
        coords = self.road_coords.get(road_id)
        if coords is not None:
            self.map_canvas.create_line(
                *coords,
                fill=COLORS["route"],
                width=4,
                capstyle="round",
                tags=("map", "route"),
            )
        self.route_after_id = self.root.after(
            35,
            lambda: self._draw_route_segment(segment_index + 1),
        )

    def _cancel_route_animation(self):
        if self.route_after_id is not None:
            self.root.after_cancel(self.route_after_id)
            self.route_after_id = None

    def _compare_routes(self):
        if self.backend is None or not self._selected_places_valid():
            self.status_var.set("Select a valid start and destination first.")
            return

        try:
            dijkstra = self.backend.route(
                self.start_var.get(),
                self.end_var.get(),
                self.mode_var.get(),
                "dijkstra",
            )
            astar = self.backend.route(
                self.start_var.get(),
                self.end_var.get(),
                self.mode_var.get(),
                "astar",
            )
        except (BackendError, BackendProtocolError) as error:
            self._show_backend_error(str(error))
            return

        self._show_comparison(dijkstra, astar)

    def _show_comparison(self, dijkstra, astar):
        dialog = tk.Toplevel(self.root)
        dialog.title("Compare route algorithms")
        dialog.transient(self.root)
        dialog.grab_set()
        dialog.configure(background=COLORS["window"])
        dialog.resizable(False, False)

        panel = ttk.Frame(dialog, style="Card.TFrame", padding=16)
        panel.pack(fill="both", expand=True, padx=14, pady=14)

        start = self.start_var.get()
        end = self.end_var.get()
        mode_name = "Fastest time" if self.mode_var.get() == "time" else "Shortest distance"
        ttk.Label(
            panel,
            text=f"{start} → {end} · {mode_name}",
            style="Title.TLabel",
        ).pack(anchor="w", pady=(0, 10))

        columns = ("algorithm", "cost", "distance", "time", "explored")
        table = ttk.Treeview(panel, columns=columns, show="headings", height=2)
        for column, title in (
            ("algorithm", "Algorithm"),
            ("cost", "Route cost"),
            ("distance", "Distance"),
            ("time", "Est. time"),
            ("explored", "Places explored"),
        ):
            table.heading(column, text=title)
            table.column(column, width=110, anchor="center")
        table.column("algorithm", width=95)
        table.pack(fill="x")

        for algorithm, result in (("Dijkstra", dijkstra), ("A*", astar)):
            if result is None:
                values = (algorithm, "No route", "—", "—", "—")
            else:
                cost = result.time_min if self.mode_var.get() == "time" else result.distance_km
                unit = "min" if self.mode_var.get() == "time" else "km"
                values = (
                    algorithm,
                    f"{cost:.2f} {unit}",
                    f"{result.distance_km:.2f} km",
                    f"{result.time_min:.1f} min",
                    result.explored,
                )
            table.insert("", "end", values=values)

        if dijkstra is not None and astar is not None:
            dijkstra_cost = dijkstra.time_min if self.mode_var.get() == "time" else dijkstra.distance_km
            astar_cost = astar.time_min if self.mode_var.get() == "time" else astar.distance_km
            same_cost = abs(dijkstra_cost - astar_cost) < 0.0001
            ttk.Label(
                panel,
                text=(
                    "Both algorithms found the same route cost."
                    if same_cost
                    else "Route costs differ; check the draft road data and heuristic constraints."
                ),
                style="Card.TLabel",
            ).pack(anchor="w", pady=(10, 0))

        ttk.Button(panel, text="Close", command=dialog.destroy).pack(anchor="e", pady=(12, 0))

    def _set_road_blocked(self, road_id, blocked):
        if self.backend is None:
            self._show_backend_error("The C++ route engine is offline.")
            return

        try:
            self.backend.set_blocked(road_id, blocked)
            self.roads = self.backend.roads()
        except (BackendError, BackendProtocolError) as error:
            self._show_backend_error(str(error))
            return

        self.route_result = None
        self._cancel_route_animation()
        self.route_text.configure(text="Road status updated. Find a route again.")
        self.distance_value.configure(text="—")
        self.time_value.configure(text="—")
        self.explored_value.configure(text="—")
        self.algorithm_result.configure(text="")
        self._refresh_blocked_roads()
        self._draw_map(None)
        state = "blocked" if blocked else "reopened"
        self.status_var.set(f"Road {self.roads[road_id].name} {state}. Find a new route to recalculate.")

    def _refresh_blocked_roads(self):
        self.blocked_list.delete(0, "end")
        self.blocked_ids = []
        for road in self.roads:
            if road.blocked:
                from_name = self.place_by_id[road.from_id].name
                to_name = self.place_by_id[road.to_id].name
                self.blocked_ids.append(road.id)
                self.blocked_list.insert(
                    "end",
                    f"{from_name} — {to_name} ({road.name})",
                )
        self._blocked_selection_changed()

    def _unblock_selected(self):
        selection = self.blocked_list.curselection()
        if selection:
            self._set_road_blocked(self.blocked_ids[selection[0]], False)

    def _blocked_selection_changed(self, event=None):
        selected = self.blocked_list.curselection()
        self.unblock_button.configure(state="normal" if selected and self.backend else "disabled")

    def _selection_changed(self, event=None):
        self._update_action_states()

    def _selected_places_valid(self):
        valid_names = {place.name for place in self.places}
        return self.start_var.get() in valid_names and self.end_var.get() in valid_names

    def _update_action_states(self):
        enabled = self.backend is not None and self._selected_places_valid()
        self.find_button.configure(state="normal" if enabled else "disabled")
        self.compare_button.configure(state="normal" if enabled else "disabled")
        self.restart_button.configure(state="disabled" if self.backend is not None else "normal")

    def _show_backend_error(self, message):
        self.status_var.set(message)
        self.engine_badge.configure(text="ENGINE ERROR")
        failed_backend = self.backend
        self.backend = None
        if failed_backend is not None:
            failed_backend.close()
        self._update_action_states()
        self.restart_button.configure(state="normal")

    def _zoom_with_wheel(self, event):
        factor = 1.15 if event.delta > 0 else 1 / 1.15
        self._zoom(factor, event.x, event.y)

    def _zoom(self, factor, center_x=None, center_y=None):
        new_zoom = max(0.7, min(5.0, self.map_zoom * factor))
        if new_zoom == self.map_zoom:
            return

        canvas = self.map_canvas
        center_x = canvas.winfo_width() / 2 if center_x is None else center_x
        center_y = canvas.winfo_height() / 2 if center_y is None else center_y
        canvas_center_x = canvas.winfo_width() / 2
        canvas_center_y = canvas.winfo_height() / 2
        zoom_ratio = new_zoom / self.map_zoom
        self.map_offset_x = (
            center_x - canvas_center_x
            - (center_x - canvas_center_x - self.map_offset_x) * zoom_ratio
        )
        self.map_offset_y = (
            center_y - canvas_center_y
            - (center_y - canvas_center_y - self.map_offset_y) * zoom_ratio
        )
        self.map_zoom = new_zoom
        self._draw_map(None)

    def _reset_view(self):
        self.map_zoom = 1.0
        self.map_offset_x = 0.0
        self.map_offset_y = 0.0
        self._draw_map(None)

    def _start_pan(self, event):
        self.pan_start = (event.x, event.y)

    def _pan_map(self, event):
        if self.pan_start is None:
            return
        last_x, last_y = self.pan_start
        self.map_offset_x += event.x - last_x
        self.map_offset_y += event.y - last_y
        self.pan_start = (event.x, event.y)
        self._draw_map(None)

    def _stop_pan(self, event):
        self.pan_start = None

    def _close(self):
        self._hide_tooltip()
        self._cancel_route_animation()
        if self.backend is not None:
            self.backend.close()
            self.backend = None
        self.root.destroy()


def main():
    root = tk.Tk()
    RouteFinderApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
