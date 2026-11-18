import subprocess
from dataclasses import dataclass
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class BackendError(RuntimeError):
    pass


class BackendProtocolError(BackendError):
    pass


def _parse_route_geometry(shape, response):
    if not shape:
        return ()

    points = []
    for point in shape.split(";"):
        coordinates = point.split(":")
        if len(coordinates) != 2:
            raise BackendProtocolError(f"Invalid road geometry in route response: {response}")
        try:
            latitude, longitude = (float(value) for value in coordinates)
        except ValueError as error:
            raise BackendProtocolError(
                f"Invalid road geometry in route response: {response}"
            ) from error
        if not -90 <= latitude <= 90 or not -180 <= longitude <= 180:
            raise BackendProtocolError(f"Invalid road geometry in route response: {response}")
        points.append((latitude, longitude))

    if len(points) < 2:
        raise BackendProtocolError(f"Invalid road geometry in route response: {response}")
    return tuple(points)


@dataclass(frozen=True)
class Place:
    id: int
    name: str
    category: str
    latitude: float
    longitude: float


@dataclass(frozen=True)
class Road:
    id: int
    from_id: int
    to_id: int
    name: str
    distance_km: float
    road_type: str
    one_way: bool
    blocked: bool


@dataclass(frozen=True)
class Route:
    distance_km: float
    time_min: float
    explored: int
    place_ids: tuple
    road_ids: tuple
    road_geometries: tuple
    cache_hit: bool


class RouteBackend:
    def __init__(self):
        self.process = None
        self.executable = self._find_executable()
        osm_data = ROOT / "data" / "karachi_osm"
        if (osm_data / "places.csv").is_file() and (osm_data / "roads.csv").is_file():
            self.places_path = osm_data / "places.csv"
            self.roads_path = osm_data / "roads.csv"
            self.uses_osm_data = True
        else:
            self.places_path = ROOT / "data" / "places.csv"
            self.roads_path = ROOT / "data" / "roads.csv"
            self.uses_osm_data = False
        self.start()

    def _find_executable(self):
        candidates = (
            ROOT / "build" / "Release" / "route_finder.exe",
            ROOT / "build" / "Debug" / "route_finder.exe",
            ROOT / "build" / "Release" / "route_finder",
            ROOT / "build" / "route_finder.exe",
            ROOT / "build" / "route_finder",
        )
        for candidate in candidates:
            if candidate.is_file():
                return candidate

        checked = "\n".join(f"  {path}" for path in candidates)
        raise BackendError(
            "The C++ route engine was not found. Build it with "
            "`cmake -S . -B build` and `cmake --build build`.\n"
            f"Checked:\n{checked}"
        )

    @property
    def running(self):
        return self.process is not None and self.process.poll() is None

    def start(self):
        if self.running:
            return

        try:
            self.process = subprocess.Popen(
                [
                    str(self.executable),
                    "--serve",
                    str(self.places_path),
                    str(self.roads_path),
                ],
                cwd=str(ROOT),
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding="utf-8",
                errors="replace",
                bufsize=1,
            )
        except OSError as error:
            raise BackendError(f"Could not start the C++ route engine: {error}") from error

    def close(self):
        process = self.process
        if process is None:
            return

        try:
            if process.poll() is None:
                try:
                    process.stdin.write("QUIT\n")
                    process.stdin.flush()
                    process.wait(timeout=2)
                except (BrokenPipeError, OSError, subprocess.TimeoutExpired):
                    process.terminate()
                    try:
                        process.wait(timeout=2)
                    except subprocess.TimeoutExpired:
                        process.kill()
                        process.wait()
        finally:
            process.stdin.close()
            process.stdout.close()
            process.stderr.close()
            self.process = None

    def places(self):
        count = self._read_count("PLACES")
        result = []
        for _ in range(count):
            fields = self._read_fields(5, "place")
            try:
                place = Place(
                    id=int(fields[0]),
                    name=fields[1],
                    category=fields[2],
                    latitude=float(fields[3]),
                    longitude=float(fields[4]),
                )
            except ValueError as error:
                raise BackendProtocolError(f"Invalid values in place record: {'|'.join(fields)}") from error
            result.append(place)
        return result

    def roads(self):
        count = self._read_count("ROADS")
        result = []
        for _ in range(count):
            fields = self._read_fields(8, "road")
            if fields[6] not in ("yes", "no") or fields[7] not in ("yes", "no"):
                raise BackendProtocolError(f"Invalid direction or blocked status in road record: {'|'.join(fields)}")
            try:
                road = Road(
                    id=int(fields[0]),
                    from_id=int(fields[1]),
                    to_id=int(fields[2]),
                    name=fields[3],
                    distance_km=float(fields[4]),
                    road_type=fields[5],
                    one_way=fields[6] == "yes",
                    blocked=fields[7] == "yes",
                )
            except ValueError as error:
                raise BackendProtocolError(f"Invalid values in road record: {'|'.join(fields)}") from error
            result.append(road)
        return result

    def route(self, start, end, mode, algorithm):
        response = self._request(f"ROUTE {start}|{end}|{mode}|{algorithm}")
        if response == "NONE":
            return None

        fields = response.split("|")
        if len(fields) != 8 or fields[0] != "OK":
            raise BackendProtocolError(f"Unexpected route response: {response}")
        if fields[7] not in ("yes", "no"):
            raise BackendProtocolError(f"Invalid route cache status: {response}")

        try:
            place_ids = tuple(int(item) for item in fields[4].split(",") if item)
            road_ids = tuple(int(item) for item in fields[5].split(",") if item)
            geometry_parts = fields[6].split("~") if road_ids else ()
            if len(geometry_parts) != len(road_ids):
                raise BackendProtocolError(f"Route response has mismatched road geometry: {response}")
            road_geometries = tuple(
                _parse_route_geometry(geometry, response)
                for geometry in geometry_parts
            )
            route = Route(
                distance_km=float(fields[1]),
                time_min=float(fields[2]),
                explored=int(fields[3]),
                place_ids=place_ids,
                road_ids=road_ids,
                road_geometries=road_geometries,
                cache_hit=fields[7] == "yes",
            )
        except ValueError as error:
            raise BackendProtocolError(f"Invalid values in route response: {response}") from error

        if len(route.place_ids) != len(route.road_ids) + 1:
            raise BackendProtocolError(f"Route response has mismatched places and roads: {response}")
        return route

    def weak_component_count(self):
        response = self._request("COMPONENTS")
        try:
            count = int(response)
        except ValueError as error:
            raise BackendProtocolError(f"Unexpected connectivity response: {response}") from error
        if count < 0:
            raise BackendProtocolError(f"Invalid connectivity component count: {count}")
        return count

    def set_blocked(self, road_id, blocked):
        command = "BLOCK" if blocked else "UNBLOCK"
        response = self._request(f"{command} {road_id}")
        if response != "OK":
            raise BackendProtocolError(f"Unexpected {command} response: {response}")

    def _read_count(self, command):
        response = self._request(command)
        try:
            count = int(response)
        except ValueError as error:
            raise BackendProtocolError(f"Unexpected {command} count: {response}") from error
        if count < 0:
            raise BackendProtocolError(f"Invalid {command} count: {count}")
        return count

    def _read_fields(self, expected_count, record_name):
        line = self.process.stdout.readline()
        if not line:
            raise BackendError(f"The C++ route engine stopped while sending {record_name} data.")
        fields = line.rstrip("\r\n").split("|")
        if len(fields) != expected_count:
            raise BackendProtocolError(f"Unexpected {record_name} record: {line.rstrip()}")
        return fields

    def _request(self, command):
        if not self.running:
            raise BackendError("The C++ route engine is not running. Restart it and try again.")

        try:
            self.process.stdin.write(command + "\n")
            self.process.stdin.flush()
            response = self.process.stdout.readline()
        except (BrokenPipeError, OSError) as error:
            raise BackendError(f"Could not communicate with the C++ route engine: {error}") from error

        if not response:
            exit_code = self.process.poll()
            error_output = self.process.stderr.read().strip()
            details = f" (exit code {exit_code})" if exit_code is not None else ""
            if error_output:
                details += f": {error_output}"
            raise BackendError(f"The C++ route engine stopped unexpectedly{details}.")

        response = response.rstrip("\r\n")
        if response.startswith("ERR|"):
            raise BackendError(response[4:])
        return response
