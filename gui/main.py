import math
import tkinter as tk
from tkinter import ttk
from typing import Optional

from backend import BackendError, BackendProtocolError, Place, Road, RouteBackend
from osm_map import OpenStreetMapCanvas


MAX_PLACE_SUGGESTIONS = 100


class PlaceSearchTrie:
    def __init__(self, names: list[str]):
        self.root = {"children": {}, "matches": []}
        for index, name in enumerate(names):
            for word in set(name.casefold().split()):
                node = self.root
                for character in word:
                    node = node["children"].setdefault(
                        character,
                        {"children": {}, "matches": []},
                    )
                node["matches"].append(index)

    def matching_indices(self, terms: list[str]) -> set[int]:
        candidates = None
        for term in terms:
            node = self.root
            for character in term:
                node = node["children"].get(character)
                if node is None:
                    return set()

            term_matches = set()
            pending = [node]
            while pending:
                current = pending.pop()
                term_matches.update(current["matches"])
                pending.extend(current["children"].values())

            if candidates is None:
                candidates = term_matches
            else:
                candidates.intersection_update(term_matches)
                if not candidates:
                    return set()

        return candidates if candidates is not None else set()


def search_place_suggestions(
    names: list[str],
    query: str,
    limit: int = MAX_PLACE_SUGGESTIONS,
    search_trie: Optional[PlaceSearchTrie] = None,
) -> list[str]:
    terms = query.casefold().split()
    if not terms:
        return names[:limit]

    ranked_matches = [[], [], [], []]
    normalized_query = " ".join(terms)
    prefix_indices = (
        search_trie.matching_indices(terms)
        if search_trie is not None
        else None
    )
    prefix_names = (
        [names[index] for index in sorted(prefix_indices)]
        if prefix_indices is not None
        else names
    )
    for name in prefix_names:
        normalized_name = name.casefold()
        if search_trie is None and not all(
            term in normalized_name for term in terms
        ):
            continue
        words = normalized_name.split()
        if normalized_name == normalized_query:
            rank = 0
        elif normalized_name.startswith(normalized_query):
            rank = 1
        elif search_trie is None and not all(
            any(word.startswith(term) for word in words) for term in terms
        ):
            rank = 3
        else:
            rank = 2
        ranked_matches[rank].append(name)

    ranked_prefix_matches = [name for matches in ranked_matches[:3] for name in matches]
    if prefix_indices is not None and len(ranked_prefix_matches) < limit:
        prefix_names_set = set(prefix_names)
        for name in names:
            normalized_name = name.casefold()
            if name not in prefix_names_set and all(
                term in normalized_name for term in terms
            ):
                ranked_matches[3].append(name)
                if len(ranked_prefix_matches) + len(ranked_matches[3]) >= limit:
                    break

    return [name for matches in ranked_matches for name in matches][:limit]


def build_osm_search_options(places: list[Place], roads: list[Road]) -> dict[str, int]:
    options = {
        place.name: place.id
        for place in places
        if place.category.casefold() != "junction"
    }
    place_by_id = {place.id: place for place in places}
    road_centers = {}
    for road in roads:
        name = road.name.strip()
        if not name or name.casefold().startswith("unnamed "):
            continue
        start = place_by_id.get(road.from_id)
        end = place_by_id.get(road.to_id)
        if start is None or end is None:
            continue

        length = road.distance_km
        center = road_centers.setdefault(name, [0.0, 0.0, 0.0, set()])
        center[0] += (start.latitude + end.latitude) * 0.5 * length
        center[1] += (start.longitude + end.longitude) * 0.5 * length
        center[2] += length
        center[3].update((start.id, end.id))

    for road_name, (latitude_sum, longitude_sum, length_sum, node_ids) in road_centers.items():
        if length_sum <= 0:
            continue
        latitude = latitude_sum / length_sum
        longitude = longitude_sum / length_sum
        longitude_scale = math.cos(math.radians(latitude))
        node_id = min(
            node_ids,
            key=lambda item: (
                (place_by_id[item].latitude - latitude) ** 2
                + ((place_by_id[item].longitude - longitude) * longitude_scale) ** 2
            ),
        )
        label = f"Road: {road_name}"
        if label in options:
            label = f"{label} ({node_id})"
        options[label] = node_id

    return options


COLORS = {
    "background": "#F1F5F3",
    "surface": "#FFFFFF",
    "surface_alt": "#F7F9F8",
    "green": "#13865C",
    "green_hover": "#0F704C",
    "green_light": "#E5F4ED",
    "text": "#1E2A26",
    "muted": "#718079",
    "border": "#E2E9E5",
    "red": "#D94F4F",
}


class RouteFinderApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Karachi Smart Route Finder")
        self.root.geometry("1440x900")
        self.root.minsize(980, 700)
        self.root.configure(background=COLORS["background"])

        self.backend = None
        self.places = []
        self.selectable_places = []
        self.selectable_place_names = set()
        self.search_node_by_label = {}
        self.search_place_names = []
        self.search_trie = None
        self.suggestion_values = []
        self.suggestion_box = None
        self.suggestion_variable = None
        self.suggestion_popup = None
        self.suggestion_list = None
        self.roads = []
        self.place_by_id = {}
        self.road_by_id = {}
        self.route_result = None
        self.blocked_ids = []
        self.status_var = tk.StringVar(value="Connecting to the C++ route engine…")
        self.start_var = tk.StringVar()
        self.end_var = tk.StringVar()
        self.mode_var = tk.StringVar(value="distance")
        self.algorithm_var = tk.StringVar(value="dijkstra")
        self.show_links_var = tk.BooleanVar(value=False)
        self.mode_var.trace_add("write", self._update_route_button_text)

        self._configure_styles()
        self._create_header()
        self._create_main_content()
        self._create_status_bar()
        self._start_backend()
        self.root.protocol("WM_DELETE_WINDOW", self._close)

    def _configure_styles(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TFrame", background=COLORS["background"])
        style.configure("Card.TFrame", background=COLORS["surface"])
        style.configure(
            "TLabel",
            background=COLORS["background"],
            foreground=COLORS["text"],
            font=("Segoe UI", 9),
        )
        style.configure(
            "Card.TLabel",
            background=COLORS["surface"],
            foreground=COLORS["text"],
            font=("Segoe UI", 9),
        )
        style.configure(
            "Muted.TLabel",
            background=COLORS["surface"],
            foreground=COLORS["muted"],
            font=("Segoe UI", 8),
        )
        style.configure(
            "Brand.TLabel",
            background=COLORS["surface"],
            foreground=COLORS["text"],
            font=("Segoe UI", 14, "bold"),
        )
        style.configure(
            "Section.TLabel",
            background=COLORS["surface"],
            foreground=COLORS["text"],
            font=("Segoe UI", 10, "bold"),
        )
        style.configure(
            "Metric.TLabel",
            background=COLORS["surface"],
            foreground=COLORS["text"],
            font=("Segoe UI", 18, "bold"),
        )
        style.configure(
            "TButton",
            font=("Segoe UI", 9, "bold"),
            padding=(10, 8),
            borderwidth=0,
        )
        style.configure(
            "Primary.TButton",
            background=COLORS["green"],
            foreground="#FFFFFF",
        )
        style.map(
            "Primary.TButton",
            background=[("disabled", "#A8C7B8"), ("active", COLORS["green_hover"]), ("!disabled", COLORS["green"])],
            foreground=[("disabled", "#F6FAF8"), ("!disabled", "#FFFFFF")],
        )
        style.configure(
            "Secondary.TButton",
            background=COLORS["surface_alt"],
            foreground=COLORS["text"],
        )
        style.map(
            "Secondary.TButton",
            background=[("active", "#EAF0ED"), ("!disabled", COLORS["surface_alt"])],
        )
        style.configure(
            "TCombobox",
            padding=(8, 9),
            fieldbackground="#FFFFFF",
            foreground=COLORS["text"],
            arrowcolor=COLORS["muted"],
        )
        style.configure(
            "Location.TEntry",
            padding=(8, 6),
            fieldbackground="#FFFFFF",
            foreground=COLORS["text"],
        )
        style.configure(
            "TRadiobutton",
            background=COLORS["surface"],
            foreground=COLORS["text"],
            font=("Segoe UI", 9),
        )
        style.map("TRadiobutton", foreground=[("selected", COLORS["green"])])
        style.configure("Treeview", rowheight=28, font=("Segoe UI", 9))
        style.configure("Treeview.Heading", font=("Segoe UI", 9, "bold"))

    def _create_header(self):
        header = tk.Frame(
            self.root,
            bg=COLORS["surface"],
            height=66,
            highlightthickness=1,
            highlightbackground=COLORS["border"],
        )
        header.pack(fill="x")
        header.pack_propagate(False)

        logo = tk.Label(
            header,
            text="K",
            bg=COLORS["green"],
            fg="#FFFFFF",
            font=("Segoe UI", 15, "bold"),
            width=2,
            height=1,
        )
        logo.pack(side="left", padx=(22, 11), pady=12)

        identity = tk.Frame(header, background=COLORS["surface"])
        identity.pack(side="left", pady=10)
        ttk.Label(identity, text="Karachi Route Finder", style="Brand.TLabel").pack(anchor="w")
        tk.Label(
            identity,
            text="SMART CITY NAVIGATION",
            bg=COLORS["surface"],
            fg=COLORS["muted"],
            font=("Segoe UI", 7, "bold"),
        ).pack(anchor="w", pady=(1, 0))

        self.engine_badge = tk.Label(
            header,
            text="  ENGINE CONNECTING  ",
            bg="#F0F4F1",
            fg=COLORS["muted"],
            font=("Segoe UI", 8, "bold"),
        )
        self.engine_badge.pack(side="right", padx=22)

    def _create_main_content(self):
        content = tk.Frame(self.root, background=COLORS["background"])
        content.pack(fill="both", expand=True, padx=18, pady=16)
        content.grid_rowconfigure(0, weight=1)
        content.grid_columnconfigure(1, weight=1)

        self.sidebar = tk.Frame(
            content,
            width=354,
            background=COLORS["surface"],
            highlightthickness=1,
            highlightbackground=COLORS["border"],
        )
        self.sidebar.grid(row=0, column=0, sticky="nsew", padx=(0, 16))
        self.sidebar.grid_propagate(False)
        self.sidebar.grid_propagate(False)
        self.sidebar.grid_rowconfigure(2, weight=1)
        self._create_search_card(self.sidebar)
        self._create_route_summary(self.sidebar)
        self._create_directions(self.sidebar)
        self._create_sidebar_footer(self.sidebar)

        map_shell = tk.Frame(
            content,
            background=COLORS["surface"],
            highlightthickness=1,
            highlightbackground=COLORS["border"],
        )
        map_shell.grid(row=0, column=1, sticky="nsew")
        map_shell.grid_rowconfigure(0, weight=1)
        map_shell.grid_columnconfigure(0, weight=1)

        self.map_view = OpenStreetMapCanvas(
            map_shell,
            on_status=self._set_status,
            on_road_menu=self._show_road_menu,
        )
        self.map_view.grid(row=0, column=0, sticky="nsew", padx=1, pady=1)
        self._add_map_overlay(map_shell)

    def _create_search_card(self, parent):
        card = tk.Frame(parent, background=COLORS["surface"])
        card.grid(row=0, column=0, sticky="ew", padx=20, pady=(10, 4))
        card.grid_columnconfigure(0, weight=1)

        ttk.Label(card, text="Plan your trip", style="Section.TLabel").grid(
            row=0, column=0, sticky="w"
        )
        self.start_box = self._location_field(card, "STARTING POINT", self.start_var, 2)
        self.end_box = self._location_field(card, "DESTINATION", self.end_var, 4)
        self._create_suggestion_popup()
        for box in (self.start_box, self.end_box):
            box.bind(
                "<KeyRelease>",
                lambda event, field=box: self._filter_places(field, event),
            )
            box.bind("<Down>", self._navigate_suggestions)
            box.bind("<Up>", self._navigate_suggestions)
            box.bind("<Return>", self._accept_suggestion)
            box.bind("<Escape>", self._dismiss_suggestions)
            box.bind("<FocusOut>", self._schedule_suggestion_dismiss)

        ttk.Label(card, text="ROUTE PREFERENCE", style="Muted.TLabel").grid(
            row=6, column=0, sticky="w", pady=(8, 4)
        )
        preference = tk.Frame(card, background=COLORS["surface_alt"], padx=8, pady=7)
        preference.grid(row=7, column=0, sticky="ew")
        ttk.Radiobutton(
            preference,
            text="Shortest",
            variable=self.mode_var,
            value="distance",
        ).pack(side="left", padx=(2, 8))
        ttk.Radiobutton(
            preference,
            text="Fastest",
            variable=self.mode_var,
            value="time",
        ).pack(side="left", padx=8)
        self.algorithm_box = ttk.Combobox(
            preference,
            textvariable=self.algorithm_var,
            values=("dijkstra", "astar"),
            state="readonly",
            width=9,
        )
        self.algorithm_box.pack(side="right", padx=3)

        self.find_button = ttk.Button(
            card,
            text="Find Shortest Route",
            style="Primary.TButton",
            command=self._find_route,
            state="disabled",
        )
        self.find_button.grid(row=8, column=0, sticky="ew", pady=(9, 5))
        self.clear_button = ttk.Button(
            card,
            text="Clear Route",
            style="Secondary.TButton",
            command=self._clear_route,
        )
        self.clear_button.grid(row=9, column=0, sticky="ew")

    def _location_field(self, parent, caption, variable, row):
        label = ttk.Label(parent, text=caption, style="Muted.TLabel")
        label.grid(row=row, column=0, sticky="w", pady=(0, 5))
        box = ttk.Entry(
            parent,
            textvariable=variable,
            style="Location.TEntry",
            font=("Segoe UI", 10),
        )
        box.grid(row=row + 1, column=0, sticky="ew")
        return box

    def _create_suggestion_popup(self):
        self.suggestion_popup = tk.Toplevel(self.root)
        self.suggestion_popup.withdraw()
        self.suggestion_popup.overrideredirect(True)
        self.suggestion_list = tk.Listbox(
            self.suggestion_popup,
            height=8,
            font=("Segoe UI", 9),
            background=COLORS["surface"],
            foreground=COLORS["text"],
            selectbackground=COLORS["green"],
            selectforeground="#FFFFFF",
            activestyle="none",
            exportselection=False,
        )
        self.suggestion_list.pack(fill="both", expand=True)
        self.suggestion_list.bind("<ButtonRelease-1>", self._accept_suggestion)

    def _create_route_summary(self, parent):
        self.summary_card = tk.Frame(
            parent,
            background=COLORS["green_light"],
            highlightthickness=1,
            highlightbackground="#D5EADF",
        )
        self.summary_card.grid(row=1, column=0, sticky="ew", padx=20, pady=(4, 5))
        self.summary_card.grid_columnconfigure(0, weight=1)
        self.summary_card.grid_columnconfigure(1, weight=1)

        distance_box = tk.Frame(self.summary_card, background=COLORS["green_light"])
        distance_box.grid(row=0, column=0, sticky="w", padx=(13, 8), pady=8)
        time_box = tk.Frame(self.summary_card, background=COLORS["green_light"])
        time_box.grid(row=0, column=1, sticky="w", padx=8, pady=8)

        self.distance_value = tk.Label(
            distance_box,
            text="—",
            bg=COLORS["green_light"],
            fg=COLORS["green"],
            font=("Segoe UI", 17, "bold"),
        )
        self.distance_value.pack(anchor="w")
        tk.Label(
            distance_box,
            text="TOTAL DISTANCE",
            bg=COLORS["green_light"],
            fg=COLORS["muted"],
            font=("Segoe UI", 7, "bold"),
        ).pack(anchor="w")
        self.time_value = tk.Label(
            time_box,
            text="—",
            bg=COLORS["green_light"],
            fg=COLORS["green"],
            font=("Segoe UI", 17, "bold"),
        )
        self.time_value.pack(anchor="w")
        tk.Label(
            time_box,
            text="EST. TRAVEL TIME",
            bg=COLORS["green_light"],
            fg=COLORS["muted"],
            font=("Segoe UI", 7, "bold"),
        ).pack(anchor="w")

    def _create_directions(self, parent):
        directions = tk.Frame(parent, background=COLORS["surface"])
        directions.grid(row=2, column=0, sticky="nsew", padx=20, pady=(3, 5))
        directions.grid_rowconfigure(1, weight=1)
        directions.grid_columnconfigure(0, weight=1)
        title_row = tk.Frame(directions, background=COLORS["surface"])
        title_row.grid(row=0, column=0, sticky="ew", pady=(5, 8))
        ttk.Label(title_row, text="Route directions", style="Section.TLabel").pack(side="left")
        self.compare_button = ttk.Button(
            title_row,
            text="Compare",
            style="Secondary.TButton",
            command=self._compare_routes,
            state="disabled",
            padding=(7, 4),
        )
        self.compare_button.pack(side="right")
        self.explored_label = ttk.Label(title_row, text="", style="Muted.TLabel")
        self.explored_label.pack(side="right", padx=(0, 8))

        self.direction_canvas = tk.Canvas(
            directions,
            width=1,
            background=COLORS["surface"],
            highlightthickness=0,
            borderwidth=0,
        )
        self.direction_scroll = ttk.Scrollbar(
            directions,
            orient="vertical",
            command=self.direction_canvas.yview,
        )
        self.direction_canvas.configure(yscrollcommand=self.direction_scroll.set)
        self.direction_canvas.grid(row=1, column=0, sticky="nsew")
        self.direction_scroll.grid(row=1, column=1, sticky="ns")

        self.direction_list = tk.Frame(self.direction_canvas, background=COLORS["surface"])
        self.direction_window = self.direction_canvas.create_window(
            (0, 0), window=self.direction_list, anchor="nw"
        )
        self.direction_list.bind("<Configure>", self._update_direction_scroll)
        self.direction_canvas.bind("<Configure>", self._resize_direction_list)
        self._show_empty_directions()

    def _create_sidebar_footer(self, parent):
        footer = tk.Frame(parent, background=COLORS["surface"], padx=20, pady=8)
        footer.grid(row=3, column=0, sticky="sew")
        tk.Frame(footer, height=1, background=COLORS["border"]).pack(fill="x", pady=(0, 10))

        self.show_links = ttk.Checkbutton(
            footer,
            text="Show road segments",
            variable=self.show_links_var,
            command=self._show_road_links,
        )
        self.show_links.pack(anchor="w")

        blocked_row = tk.Frame(footer, background=COLORS["surface"])
        blocked_row.pack(fill="x", pady=(5, 0))
        self.blocked_count_label = ttk.Label(
            blocked_row,
            text="Blocked roads: 0",
            style="Muted.TLabel",
        )
        self.blocked_count_label.pack(side="left")
        self.network_components_label = ttk.Label(
            footer,
            text="Network regions: — (one-way ignored)",
            style="Muted.TLabel",
        )
        self.network_components_label.pack(anchor="w", pady=(5, 0))
        self.blocked_details = tk.Frame(footer, background=COLORS["surface"])
        self.blocked_list = tk.Listbox(
            self.blocked_details,
            width=1,
            height=2,
            font=("Segoe UI", 8),
            background=COLORS["surface_alt"],
            foreground=COLORS["text"],
            selectbackground=COLORS["green"],
            selectforeground="#FFFFFF",
            borderwidth=0,
            highlightthickness=0,
            activestyle="none",
        )
        self.blocked_list.pack(fill="x", pady=(5, 0))
        self.blocked_list.bind("<<ListboxSelect>>", self._blocked_selection_changed)
        self.restart_button = ttk.Button(
            self.blocked_details,
            text="Restart route engine",
            style="Secondary.TButton",
            command=self._start_backend,
            state="disabled",
        )
        self.restart_button.pack(fill="x", pady=(6, 0))
        self.unblock_button = ttk.Button(
            blocked_row,
            text="Unblock selected",
            command=self._unblock_selected,
            state="disabled",
        )
        self.unblock_button.pack(side="right")

    def _add_map_overlay(self, parent):
        overlay = tk.Frame(
            parent,
            background=COLORS["surface"],
            highlightthickness=1,
            highlightbackground=COLORS["border"],
        )
        overlay.place(relx=0.5, rely=0.025, anchor="n", relwidth=0.52)
        tk.Label(
            overlay,
            text="⌕",
            background=COLORS["surface"],
            foreground=COLORS["green"],
            font=("Segoe UI", 18, "bold"),
        ).pack(side="left", padx=(12, 4), pady=5)
        tk.Label(
            overlay,
            text="Karachi, Sindh",
            background=COLORS["surface"],
            foreground=COLORS["text"],
            font=("Segoe UI", 10, "bold"),
        ).pack(side="left", pady=9)
        tk.Label(
            overlay,
            text="OPENSTREETMAP",
            background=COLORS["surface"],
            foreground=COLORS["muted"],
            font=("Segoe UI", 7, "bold"),
        ).pack(side="right", padx=12)

    def _create_status_bar(self):
        self.status_label = tk.Label(
            self.root,
            textvariable=self.status_var,
            anchor="w",
            background=COLORS["surface"],
            foreground=COLORS["muted"],
            font=("Segoe UI", 8),
            padx=20,
            pady=7,
            highlightthickness=1,
            highlightbackground=COLORS["border"],
        )
        self.status_label.pack(fill="x")

    def _start_backend(self):
        try:
            self.backend = RouteBackend()
            self.places = self.backend.places()
            self.roads = self.backend.roads()
            component_count = self.backend.weak_component_count()
        except (BackendError, BackendProtocolError) as error:
            failed_backend = self.backend
            self.backend = None
            if failed_backend is not None:
                failed_backend.close()
            self.engine_badge.configure(text="  ENGINE OFFLINE  ", fg=COLORS["red"])
            self.restart_button.configure(state="normal")
            self.blocked_details.pack(fill="x", pady=(5, 0))
            self._set_status(str(error))
            return

        self.place_by_id = {place.id: place for place in self.places}
        self.road_by_id = {road.id: road for road in self.roads}
        self.selectable_places = [
            place for place in self.places if place.category.casefold() != "junction"
        ]
        if self.backend.uses_osm_data:
            self.search_node_by_label = build_osm_search_options(self.places, self.roads)
        else:
            self.search_node_by_label = {
                place.name: place.id for place in self.selectable_places
            }
        self.search_place_names = sorted(
            self.search_node_by_label,
            key=str.casefold,
        )
        self.search_trie = PlaceSearchTrie(self.search_place_names)
        self.selectable_place_names = set(self.search_node_by_label)
        if self.search_place_names:
            self.start_var.set(self._default_place(self.search_place_names, "Keamari", 0))
            self.end_var.set(
                self._default_place(
                    self.search_place_names,
                    "Jinnah Airport",
                    min(1, len(self.search_place_names) - 1),
                )
            )
        self.map_view.set_data(self.places, self.roads, self.backend.uses_osm_data)
        self._show_network_components(component_count)
        self._update_map_selection()
        self.engine_badge.configure(text="  C++ ENGINE READY  ", fg=COLORS["green"])
        self.restart_button.configure(state="disabled")
        self._toggle_road_controls()
        if self.backend.uses_osm_data:
            named_destinations = len(self.search_node_by_label)
            message = (
                f"Ready · {named_destinations:,} searchable places and roads · "
                "OpenStreetMap road data · "
                "no live traffic"
            )
        else:
            message = f"Ready · {len(self.search_place_names)} locations · draft road data"
        self._set_status(message)
        self._update_action_states()

    def _default_place(self, names, desired, fallback):
        for name in names:
            if name.casefold() == desired.casefold():
                return name
        return names[fallback]

    def _filter_places(self, box, event=None):
        if event is not None and event.keysym in {
            "Return",
            "Down",
            "Up",
            "Escape",
            "Tab",
        }:
            return
        matches = search_place_suggestions(
            self.search_place_names,
            box.get(),
            search_trie=self.search_trie,
        )
        self.suggestion_box = box
        self.suggestion_variable = (
            self.start_var if box is self.start_box else self.end_var
        )
        self.suggestion_values = matches
        self.suggestion_list.delete(0, tk.END)
        for name in matches:
            self.suggestion_list.insert(tk.END, name)
        if box.get().strip() and matches:
            self.root.update_idletasks()
            width = max(box.winfo_width(), 260)
            height = min(len(matches), 8) * 24
            x = box.winfo_rootx()
            y = box.winfo_rooty() + box.winfo_height()
            self.suggestion_popup.geometry(f"{width}x{height}+{x}+{y}")
            self.suggestion_popup.deiconify()
            self.suggestion_popup.lift()
        else:
            self._hide_suggestions()
        self._update_map_selection()
        self._update_action_states()

    def _hide_suggestions(self):
        if self.suggestion_popup is not None:
            self.suggestion_popup.withdraw()

    def _schedule_suggestion_dismiss(self, event=None):
        self.root.after(150, self._hide_suggestions)

    def _navigate_suggestions(self, event=None):
        if self.suggestion_values:
            selection = self.suggestion_list.curselection()
            current = selection[0] if selection else -1
            if event.keysym == "Up":
                index = (
                    max(0, current - 1)
                    if current >= 0
                    else len(self.suggestion_values) - 1
                )
            else:
                index = min(current + 1, len(self.suggestion_values) - 1)
            self.suggestion_list.selection_clear(0, tk.END)
            self.suggestion_list.selection_set(index)
            self.suggestion_list.activate(index)
            return "break"

    def _accept_suggestion(self, event=None):
        if not self.suggestion_values:
            return "break"
        if event is not None and event.widget is self.suggestion_list:
            index = self.suggestion_list.nearest(event.y)
        else:
            selection = self.suggestion_list.curselection()
            index = selection[0] if selection else 0
        value = self.suggestion_values[index]
        self.suggestion_variable.set(value)
        self.suggestion_box.icursor(tk.END)
        self._hide_suggestions()
        self._selection_changed()
        return "break"

    def _dismiss_suggestions(self, event=None):
        self._hide_suggestions()
        return "break"

    def _selected_places_valid(self):
        return self.start_var.get() in self.selectable_place_names and self.end_var.get() in self.selectable_place_names

    def _route_place_name(self, label):
        place_id = self.search_node_by_label[label]
        return self.place_by_id[place_id].name

    def _selection_changed(self, event=None):
        self._update_map_selection()
        self._update_action_states()

    def _update_map_selection(self):
        if not hasattr(self, "map_view"):
            return
        start = self.search_node_by_label.get(self.start_var.get())
        end = self.search_node_by_label.get(self.end_var.get())
        self.map_view.set_selection(start, end)

    def _update_action_states(self):
        valid = self.backend is not None and self._selected_places_valid()
        self.find_button.configure(state="normal" if valid else "disabled")
        self.compare_button.configure(
            state="normal" if valid and self.route_result is not None else "disabled"
        )
        self.unblock_button.configure(
            state="normal" if self.blocked_list.curselection() and self.backend else "disabled"
        )

    def _find_route(self):
        if self.backend is None:
            self._set_status("The C++ route engine is offline. Restart the application after building it.")
            return
        if not self._selected_places_valid():
            self._set_status("Select a valid starting point and destination.")
            return
        try:
            result = self.backend.route(
                self._route_place_name(self.start_var.get()),
                self._route_place_name(self.end_var.get()),
                self.mode_var.get(),
                self.algorithm_var.get(),
            )
        except (BackendError, BackendProtocolError) as error:
            self._handle_backend_error(error)
            return

        self.route_result = result
        self.map_view.set_route(result)
        if result is None:
            self.distance_value.configure(text="—")
            self.time_value.configure(text="—")
            self.explored_label.configure(text="")
            self._show_empty_directions(
                f"No route found from {self.start_var.get()} to {self.end_var.get()}."
            )
            self._set_status("No route found. Reopen a blocked road and try again.")
            self._update_action_states()
            return

        self.distance_value.configure(text=f"{result.distance_km:.1f} km")
        self.time_value.configure(text=f"~{result.time_min:.0f} min")
        if result.cache_hit:
            self.explored_label.configure(
                text=f"Cached route · {result.explored} nodes in original search"
            )
        else:
            self.explored_label.configure(text=f"{result.explored} road nodes explored")
        self._show_directions(result)
        self._set_status("Route calculated using the C++ routing engine.")
        self._update_action_states()

    def _update_route_button_text(self, *_):
        if hasattr(self, "find_button"):
            label = "Find Fastest Route" if self.mode_var.get() == "time" else "Find Shortest Route"
            self.find_button.configure(text=label)

    def _clear_route(self):
        self.route_result = None
        self.map_view.set_route(None)
        self.distance_value.configure(text="—")
        self.time_value.configure(text="—")
        self.explored_label.configure(text="")
        self._show_empty_directions()
        self._set_status("Route cleared. Choose locations to plan another trip.")
        self._update_action_states()

    def _show_empty_directions(self, message="Your directions will appear here after you find a route."):
        for child in self.direction_list.winfo_children():
            child.destroy()
        tk.Label(
            self.direction_list,
            text=message,
            background=COLORS["surface"],
            foreground=COLORS["muted"],
            justify="left",
            wraplength=290,
            font=("Segoe UI", 9),
        ).pack(anchor="w", padx=6, pady=8)
        self._update_direction_scroll()

    def _show_directions(self, route):
        for child in self.direction_list.winfo_children():
            child.destroy()
        if not route.place_ids:
            self._show_empty_directions()
            return

        self._add_direction_row("Start", self.start_var.get(), COLORS["green"], bold=True)

        road_groups = []
        for road_id in route.road_ids:
            road = self.road_by_id.get(road_id)
            if road is None:
                continue
            if road_groups and road_groups[-1]["name"] == road.name:
                road_groups[-1]["distance"] += road.distance_km
            else:
                road_groups.append({"name": road.name, "distance": road.distance_km})

        if not road_groups:
            self._add_direction_row(
                "You are already at this location",
                "",
                "#A2B0AA",
            )
        else:
            for group in road_groups:
                if group["name"].startswith("Unnamed "):
                    title = f"Continue via local {group['name'][8:]} segments"
                else:
                    title = f"Continue via {group['name']}"
                self._add_direction_row(
                    title,
                    f"{group['distance']:.1f} km",
                    "#A2B0AA",
                )

        self._add_direction_row("Arrive", self.end_var.get(), COLORS["red"], bold=True)
        self._update_direction_scroll()

    def _add_direction_row(self, title, detail, color, bold=False):
        row = tk.Frame(self.direction_list, background=COLORS["surface"])
        row.pack(fill="x", pady=3)
        marker = tk.Canvas(
            row,
            width=24,
            height=32,
            background=COLORS["surface"],
            highlightthickness=0,
        )
        marker.pack(side="left", padx=(3, 9))
        marker.create_line(12, 0, 12, 32, fill=COLORS["border"], width=2)
        marker.create_oval(6, 8, 18, 20, fill=color, outline=COLORS["surface"], width=2)

        text = tk.Frame(row, background=COLORS["surface"])
        text.pack(side="left", fill="x", expand=True)
        tk.Label(
            text,
            text=title,
            background=COLORS["surface"],
            foreground=COLORS["text"],
            anchor="w",
            font=("Segoe UI", 9, "bold" if bold else "normal"),
        ).pack(anchor="w")
        if detail:
            tk.Label(
                text,
                text=detail,
                background=COLORS["surface"],
                foreground=COLORS["muted"],
                anchor="w",
                font=("Segoe UI", 8),
            ).pack(anchor="w")

    def _update_direction_scroll(self, event=None):
        self.direction_canvas.configure(scrollregion=self.direction_canvas.bbox("all"))

    def _resize_direction_list(self, event):
        self.direction_canvas.itemconfigure(self.direction_window, width=event.width)

    def _compare_routes(self):
        if self.backend is None or not self._selected_places_valid():
            return
        try:
            dijkstra = self.backend.route(
                self._route_place_name(self.start_var.get()),
                self._route_place_name(self.end_var.get()),
                self.mode_var.get(),
                "dijkstra",
            )
            astar = self.backend.route(
                self._route_place_name(self.start_var.get()),
                self._route_place_name(self.end_var.get()),
                self.mode_var.get(),
                "astar",
            )
        except (BackendError, BackendProtocolError) as error:
            self._handle_backend_error(error)
            return

        dialog = tk.Toplevel(self.root)
        dialog.title("Compare route algorithms")
        dialog.transient(self.root)
        dialog.grab_set()
        dialog.configure(background=COLORS["background"])
        panel = tk.Frame(dialog, background=COLORS["surface"], padx=18, pady=16)
        panel.pack(fill="both", expand=True, padx=12, pady=12)
        ttk.Label(
            panel,
            text=f"{self.start_var.get()}  →  {self.end_var.get()}",
            style="Section.TLabel",
        ).pack(anchor="w", pady=(0, 12))
        table = ttk.Treeview(
            panel,
            columns=("algorithm", "distance", "time", "explored"),
            show="headings",
            height=2,
        )
        for name, label, width in (
            ("algorithm", "Algorithm", 105),
            ("distance", "Distance", 100),
            ("time", "Est. time", 100),
            ("explored", "Nodes explored", 120),
        ):
            table.heading(name, text=label)
            table.column(name, width=width, anchor="center")
        table.pack()
        for name, result in (("Dijkstra", dijkstra), ("A*", astar)):
            values = (
                (name, "No route", "—", "—")
                if result is None
                else (name, f"{result.distance_km:.2f} km", f"{result.time_min:.1f} min", result.explored)
            )
            table.insert("", "end", values=values)
        ttk.Button(panel, text="Done", command=dialog.destroy).pack(anchor="e", pady=(14, 0))

    def _show_road_menu(self, event, road_id):
        if self.backend is None or road_id < 0 or road_id >= len(self.roads):
            return
        road = self.roads[road_id]
        menu = tk.Menu(self.root, tearoff=False)
        menu.add_command(
            label="Unblock road" if road.blocked else "Block road",
            command=lambda: self._set_road_blocked(road_id, not road.blocked),
        )
        menu.tk_popup(event.x_root, event.y_root)

    def _set_road_blocked(self, road_id, blocked):
        if self.backend is None:
            return
        try:
            self.backend.set_blocked(road_id, blocked)
            self.roads = self.backend.roads()
            component_count = self.backend.weak_component_count()
        except (BackendError, BackendProtocolError) as error:
            self._handle_backend_error(error)
            return
        self.map_view.set_data(
            self.places,
            self.roads,
            self.backend.uses_osm_data,
            preserve_spatial_indexes=True,
        )
        self.road_by_id = {road.id: road for road in self.roads}
        self._show_network_components(component_count)
        self.map_view.set_draft_links_visible(self.show_links_var.get())
        self._refresh_blocked_roads()
        self._clear_route()
        self._set_status("Road status updated. Find a new route to recalculate.")

    def _show_network_components(self, count):
        region_word = "region" if count == 1 else "regions"
        self.network_components_label.configure(
            text=f"Network: {count} weak {region_word} (one-way ignored)"
        )

    def _refresh_blocked_roads(self):
        self.blocked_list.delete(0, "end")
        self.blocked_ids = []
        for road in self.roads:
            if not road.blocked:
                continue
            start = self.place_by_id[road.from_id].name
            end = self.place_by_id[road.to_id].name
            self.blocked_ids.append(road.id)
            self.blocked_list.insert("end", f"{start} — {end}")
        self.blocked_count_label.configure(text=f"Blocked roads: {len(self.blocked_ids)}")
        self._toggle_road_controls()
        self._blocked_selection_changed()

    def _toggle_road_controls(self):
        show_details = self.show_links_var.get() or bool(self.blocked_ids) or self.backend is None
        if show_details:
            self.blocked_details.pack(fill="x", pady=(5, 0))
        else:
            self.blocked_details.pack_forget()

    def _show_road_links(self):
        visible = self.show_links_var.get()
        self.map_view.set_draft_links_visible(visible)
        self._toggle_road_controls()

    def _unblock_selected(self):
        selection = self.blocked_list.curselection()
        if selection:
            self._set_road_blocked(self.blocked_ids[selection[0]], False)

    def _blocked_selection_changed(self, event=None):
        if hasattr(self, "unblock_button"):
            self.unblock_button.configure(
                state="normal" if self.blocked_list.curselection() and self.backend else "disabled"
            )

    def _handle_backend_error(self, error):
        self._set_status(str(error))
        self.engine_badge.configure(text="  ENGINE ERROR  ", fg=COLORS["red"])
        failed_backend = self.backend
        self.backend = None
        self.restart_button.configure(state="normal")
        self.blocked_details.pack(fill="x", pady=(5, 0))
        if failed_backend is not None:
            failed_backend.close()
        self._update_action_states()

    def _set_status(self, message):
        self.status_var.set(message)

    def _close(self):
        if hasattr(self, "map_view"):
            self.map_view.close()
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
