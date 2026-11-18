import sys
import unittest
from pathlib import Path


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "gui"))

from backend import BackendProtocolError, RouteBackend


class BackendRouteProtocolTests(unittest.TestCase):
    def setUp(self):
        self.backend = RouteBackend.__new__(RouteBackend)

    def test_route_parses_cache_status(self):
        self.backend._request = lambda command: (
            "OK|1.00|2.00|3|0,1|0|24.8:67.0;24.8:67.1|yes"
        )

        route = self.backend.route("Alpha", "Bravo", "distance", "dijkstra")

        self.assertTrue(route.cache_hit)
        self.assertEqual(route.road_ids, (0,))

    def test_route_rejects_invalid_cache_status(self):
        self.backend._request = lambda command: (
            "OK|1.00|2.00|3|0,1|0|24.8:67.0;24.8:67.1|cached"
        )

        with self.assertRaises(BackendProtocolError):
            self.backend.route("Alpha", "Bravo", "distance", "dijkstra")

    def test_reads_weak_component_count(self):
        self.backend._request = lambda command: "4"

        self.assertEqual(self.backend.weak_component_count(), 4)


if __name__ == "__main__":
    unittest.main()
