import tkinter as tk


COLORS = {
    "background": "#111820",
    "map": "#242D3B",
    "block": "#554A4B",
    "block_light": "#695452",
    "park": "#34493F",
    "road": "#687484",
    "road_edge": "#303B4B",
    "route": "#218BFF",
    "route_edge": "#0D3E78",
    "white": "#FFFFFF",
    "muted": "#B9C3D0",
    "panel": "#111820",
    "outline": "#374354",
    "green": "#18BC8B",
}


class RouteFinderApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Karachi Smart Route Finder")
        self.root.geometry("1200x760")
        self.root.minsize(850, 580)
        self.root.configure(background=COLORS["background"])

        self.status_message = "DEMO NAVIGATION  ·  NO VERIFIED MAP DATA LOADED"
        self.zoom = 1.0
        self.pan_x = 0
        self.pan_y = 0
        self.drag_position = None
        self.status_item = None
        self.map_canvas = tk.Canvas(
            root,
            background=COLORS["map"],
            highlightthickness=0,
            borderwidth=0,
        )
        self.map_canvas.pack(fill="both", expand=True)
        self.map_canvas.bind("<Configure>", self._draw_map)
        self.map_canvas.bind("<MouseWheel>", self._zoom_with_wheel)
        self.map_canvas.bind("<Button-4>", lambda event: self._change_zoom(1.15))
        self.map_canvas.bind("<Button-5>", lambda event: self._change_zoom(1 / 1.15))
        self.map_canvas.bind("<ButtonPress-1>", self._start_pan)
        self.map_canvas.bind("<B1-Motion>", self._pan_map)
        self.map_canvas.bind("<ButtonRelease-1>", self._stop_pan)
        self.root.bind("<KeyPress-r>", lambda event: self._control_action(0))
        self.root.bind("<KeyPress-R>", lambda event: self._control_action(0))

    def _draw_map(self, event):
        canvas = self.map_canvas
        canvas.delete("all")
        width = event.width if event is not None else canvas.winfo_width()
        height = event.height if event is not None else canvas.winfo_height()
        if width < 250 or height < 250:
            return

        self._draw_city_blocks(width, height)
        self._draw_streets(width, height)
        self._draw_route(width, height)
        self._draw_place_labels(width, height)
        self._draw_navigation_marker(width, height)
        canvas.addtag_withtag("map-scene", "all")
        canvas.scale("map-scene", width / 2, height / 2, self.zoom, self.zoom)
        canvas.move("map-scene", self.pan_x, self.pan_y)
        self._draw_navigation_card()
        self._draw_trip_panel(width, height)
        self._draw_side_controls(width)
        self._draw_demo_badge(width, height)

    def _draw_city_blocks(self, width, height):
        canvas = self.map_canvas
        canvas.create_rectangle(
            0,
            0,
            width,
            height,
            fill=COLORS["map"],
            outline="",
        )

        for row in range(6):
            y = height * (0.06 + row * 0.145)
            depth = 0.045 + row * 0.009
            for column in range(11):
                x = width * (column * 0.105 - 0.025 + (row % 2) * 0.025)
                block_width = width * (0.075 + ((row + column) % 3) * 0.009)
                block_height = height * depth
                if (row, column) in ((1, 2), (3, 8), (4, 1)):
                    fill = COLORS["park"]
                else:
                    fill = (
                        COLORS["block_light"]
                        if (row + column) % 4 == 0
                        else COLORS["block"]
                    )
                self._draw_building(
                    x,
                    y,
                    block_width,
                    block_height,
                    height * 0.014,
                    fill,
                )

        for row, column in ((1, 2), (3, 8), (4, 1)):
            x = width * (column * 0.105 + 0.01)
            y = height * (0.09 + row * 0.145)
            for tree in range(5):
                tx = x + width * (0.012 + tree * 0.009)
                ty = y + height * (0.01 if tree % 2 else 0.035)
                canvas.create_oval(
                    tx - 4,
                    ty - 3,
                    tx + 4,
                    ty + 3,
                    fill="#708873",
                    outline="#263C37",
                    width=1,
                )

    def _draw_building(self, x, y, block_width, block_height, depth, fill):
        canvas = self.map_canvas
        canvas.create_polygon(
            x,
            y,
            x + depth,
            y - depth * 0.55,
            x + block_width + depth,
            y - depth * 0.55,
            x + block_width,
            y,
            fill="#8B7770",
            outline="#303744",
            width=1,
        )
        canvas.create_polygon(
            x + block_width,
            y,
            x + block_width + depth,
            y - depth * 0.55,
            x + block_width + depth,
            y + block_height - depth * 0.55,
            x + block_width,
            y + block_height,
            fill="#393A45",
            outline="#303744",
            width=1,
        )
        canvas.create_rectangle(
            x,
            y,
            x + block_width,
            y + block_height,
            fill=fill,
            outline="#373B47",
            width=1,
        )

    def _draw_streets(self, width, height):
        canvas = self.map_canvas
        for row in range(7):
            y = height * (0.02 + row * 0.145)
            self._draw_road((0, y, width, y - height * 0.025), width * 0.009)

        for column in range(12):
            x = width * (column * 0.095 + 0.025)
            shift = width * 0.055
            self._draw_road(
                (x, 0, x - shift, height),
                width * 0.008,
            )

        self._draw_road(
            (width * 0.02, height * 0.36, width * 0.97, height * 0.45),
            width * 0.025,
        )
        self._draw_road(
            (width * 0.47, height * 0.04, width * 0.49, height * 0.91),
            width * 0.028,
        )

    def _draw_road(self, coords, line_width):
        canvas = self.map_canvas
        canvas.create_line(
            *coords,
            fill=COLORS["road_edge"],
            width=line_width + 4,
            capstyle="round",
        )
        canvas.create_line(
            *coords,
            fill=COLORS["road"],
            width=line_width,
            capstyle="round",
        )

    def _draw_route(self, width, height):
        path = (
            (0.05, 0.79),
            (0.30, 0.76),
            (0.46, 0.68),
            (0.47, 0.46),
            (0.51, 0.36),
            (0.70, 0.19),
            (0.95, 0.02),
        )
        coords = [value for x, y in path for value in (x * width, y * height)]
        self.map_canvas.create_line(
            coords,
            fill=COLORS["route_edge"],
            width=max(13, width * 0.014),
            capstyle="round",
            joinstyle="round",
            smooth=True,
        )
        self.map_canvas.create_line(
            coords,
            fill=COLORS["route"],
            width=max(8, width * 0.008),
            capstyle="round",
            joinstyle="round",
            smooth=True,
        )

    def _draw_navigation_marker(self, width, height):
        x = width * 0.50
        y = height * 0.67
        points = (
            x,
            y - 26,
            x + 24,
            y + 16,
            x,
            y + 7,
            x - 24,
            y + 16,
        )
        self.map_canvas.create_polygon(
            points,
            fill=COLORS["route"],
            outline=COLORS["white"],
            width=5,
            joinstyle="round",
        )

    def _draw_place_labels(self, width, height):
        places = (
            ("KEAMARI", 0.13, 0.61),
            ("LYARI", 0.32, 0.69),
            ("SADDAR", 0.57, 0.56),
            ("CLIFTON", 0.68, 0.27),
            ("GULSHAN-E-IQBAL", 0.83, 0.47),
        )

        for index, (name, x, y) in enumerate(places):
            tag = f"place-{index}"
            self.map_canvas.create_oval(
                x * width - 5,
                y * height - 5,
                x * width + 5,
                y * height + 5,
                fill=COLORS["green"],
                outline=COLORS["white"],
                width=2,
                tags=(tag, "place"),
            )
            self.map_canvas.create_text(
                x * width + 9,
                y * height - 13,
                text=name,
                anchor="sw",
                fill=COLORS["white"],
                font=("Segoe UI", 8, "bold"),
                tags=(tag, "place"),
            )
            self.map_canvas.tag_bind(
                tag,
                "<Enter>",
                lambda event, place=name: self._set_status(
                    f"{place} · sample marker, not verified map data."
                ),
            )
            self.map_canvas.tag_bind(
                tag,
                "<Leave>",
                lambda event: self._set_status(
                    "DEMO NAVIGATION · NO VERIFIED MAP DATA LOADED"
                ),
            )

    def _draw_navigation_card(self):
        canvas = self.map_canvas
        self._round_panel(canvas, 17, 18, 365, 142, COLORS["route"], radius=16)
        canvas.create_text(
            43,
            40,
            text="↱",
            anchor="nw",
            fill=COLORS["white"],
            font=("Segoe UI Symbol", 42, "bold"),
        )
        canvas.create_text(
            93,
            36,
            text="0.3 km",
            anchor="nw",
            fill=COLORS["white"],
            font=("Segoe UI", 34, "bold"),
        )
        canvas.create_text(
            95,
            91,
            text="Continue toward Saddar",
            anchor="nw",
            fill=COLORS["white"],
            font=("Segoe UI", 16),
        )
        canvas.create_text(
            342,
            126,
            text="SAMPLE",
            anchor="se",
            fill="#DCEAFF",
            font=("Segoe UI", 8, "bold"),
        )

    def _draw_trip_panel(self, width, height):
        left = 18
        top = height - 116
        right = 365
        bottom = height - 16
        self._round_panel(
            self.map_canvas,
            left,
            top,
            right,
            bottom,
            COLORS["panel"],
            radius=14,
            outline=COLORS["outline"],
        )

        metrics = (
            ("12:18", "arrival"),
            ("8.4 km", "distance"),
            ("~22 min", "estimate"),
        )
        for index, (value, label) in enumerate(metrics):
            x = left + 22 + index * 103
            self.map_canvas.create_text(
                x,
                top + 23,
                text=value,
                anchor="nw",
                fill=COLORS["white"],
                font=("Segoe UI", 17, "bold"),
            )
            self.map_canvas.create_text(
                x,
                top + 51,
                text=label,
                anchor="nw",
                fill=COLORS["muted"],
                font=("Segoe UI", 10),
            )

        bar_y = bottom - 20
        self.map_canvas.create_line(
            left + 22,
            bar_y,
            right - 20,
            bar_y,
            fill="#526071",
            width=4,
            capstyle="round",
        )
        self.map_canvas.create_line(
            left + 22,
            bar_y,
            (left + right) / 2,
            bar_y,
            fill=COLORS["route"],
            width=4,
            capstyle="round",
        )
        for x in (left + 125, left + 235):
            self.map_canvas.create_oval(
                x - 7,
                bar_y - 7,
                x + 7,
                bar_y + 7,
                fill=COLORS["green"],
                outline=COLORS["panel"],
                width=2,
            )

    def _draw_side_controls(self, width):
        controls = (
            ("+", "Zoom in", 1.2),
            ("−", "Zoom out", 1 / 1.2),
            ("⌖", "Reset map", 0),
        )
        x = width - 54
        for index, (symbol, label, factor) in enumerate(controls):
            y = 35 + index * 69
            self._round_panel(
                self.map_canvas,
                x - 28,
                y - 24,
                x + 28,
                y + 24,
                COLORS["panel"],
                radius=12,
                outline=COLORS["outline"],
                tags=(f"control-{index}",),
            )
            self.map_canvas.create_text(
                x,
                y,
                text=symbol,
                fill=COLORS["white"],
                font=("Segoe UI Symbol", 20, "bold"),
                tags=(f"control-{index}",),
            )
            self.map_canvas.tag_bind(
                f"control-{index}",
                "<Enter>",
                lambda event, control=label: self._set_status(f"{control} · schematic map preview."),
            )
            self.map_canvas.tag_bind(
                f"control-{index}",
                "<Leave>",
                lambda event: self._set_status(self.status_message),
            )
            self.map_canvas.tag_bind(
                f"control-{index}",
                "<Button-1>",
                lambda event, factor=factor: self._control_action(factor),
            )

    def _draw_demo_badge(self, width, height):
        text = "DEMO ROUTE · NOT LIVE NAVIGATION"
        x1 = width - 281
        y1 = height - 50
        x2 = width - 17
        y2 = height - 16
        self._round_panel(
            self.map_canvas,
            x1,
            y1,
            x2,
            y2,
            COLORS["panel"],
            radius=10,
            outline=COLORS["outline"],
        )
        self.status_item = self.map_canvas.create_text(
            (x1 + x2) / 2,
            (y1 + y2) / 2,
            text=self.status_message or text,
            fill=COLORS["muted"],
            font=("Segoe UI", 8, "bold"),
        )

    def _round_panel(self, canvas, x1, y1, x2, y2, fill, radius=10, outline="", tags=()):
        radius = min(radius, (x2 - x1) / 2, (y2 - y1) / 2)
        points = (
            x1 + radius, y1,
            x2 - radius, y1,
            x2, y1,
            x2, y1 + radius,
            x2, y2 - radius,
            x2, y2,
            x2 - radius, y2,
            x1 + radius, y2,
            x1, y2,
            x1, y2 - radius,
            x1, y1 + radius,
            x1, y1,
        )
        return canvas.create_polygon(
            points,
            smooth=True,
            splinesteps=12,
            fill=fill,
            outline=outline,
            width=1 if outline else 0,
            tags=tags,
        )

    def _set_status(self, message):
        self.status_message = message
        if self.status_item is not None:
            self.map_canvas.itemconfigure(self.status_item, text=message)

    def _control_action(self, factor):
        if factor == 0:
            self.zoom = 1.0
            self.pan_x = 0
            self.pan_y = 0
            self._draw_map(None)
            self._set_status("Map reset · schematic preview.")
            return

        self._change_zoom(factor)

    def _change_zoom(self, factor):
        new_zoom = max(0.8, min(2.4, self.zoom * factor))
        if new_zoom == self.zoom:
            return

        self.zoom = new_zoom
        self._draw_map(None)
        self._set_status(f"Map zoom · {round(self.zoom * 100)}% · schematic preview.")

    def _zoom_with_wheel(self, event):
        factor = 1.15 if event.delta > 0 else 1 / 1.15
        self._change_zoom(factor)

    def _start_pan(self, event):
        for item in self.map_canvas.find_overlapping(event.x, event.y, event.x, event.y):
            if "control-0" in self.map_canvas.gettags(item):
                return
            if "control-1" in self.map_canvas.gettags(item):
                return
            if "control-2" in self.map_canvas.gettags(item):
                return

        self.drag_position = (event.x, event.y)
        self.map_canvas.configure(cursor="fleur")

    def _pan_map(self, event):
        if self.drag_position is None:
            return

        last_x, last_y = self.drag_position
        self.pan_x += event.x - last_x
        self.pan_y += event.y - last_y
        self.drag_position = (event.x, event.y)
        self.map_canvas.move("map-scene", event.x - last_x, event.y - last_y)

    def _stop_pan(self, event):
        self.drag_position = None
        self.map_canvas.configure(cursor="")


def main():
    root = tk.Tk()
    RouteFinderApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
