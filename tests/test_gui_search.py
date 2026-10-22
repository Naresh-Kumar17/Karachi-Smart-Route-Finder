import sys
import unittest
from pathlib import Path


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "gui"))

from backend import Place, Road
from main import build_osm_search_options


class OSMSearchOptionsTests(unittest.TestCase):
    def setUp(self):
        self.places = [
            Place(0, "Keamari", "neighborhood", 24.8, 67.0),
            Place(1, "Named junction", "osm_place", 24.8, 67.1),
            Place(2, "Junction 2", "junction", 24.8, 67.2),
            Place(3, "Junction 3", "junction", 24.8, 67.3),
            Place(4, "Junction 4", "junction", 24.8, 67.4),
        ]
        self.roads = [
            Road(0, 2, 3, "Central Avenue", 1.0, "main", False, False),
            Road(1, 3, 4, "Central Avenue", 1.0, "main", False, False),
            Road(2, 1, 2, "Unnamed residential road", 1.0, "street", False, False),
        ]

    def test_includes_named_osm_places_and_searchable_roads(self):
        options = build_osm_search_options(self.places, self.roads)

        self.assertEqual(options["Keamari"], 0)
        self.assertEqual(options["Named junction"], 1)
        self.assertEqual(options["Road: Central Avenue"], 3)
        self.assertNotIn("Junction 2", options)
        self.assertNotIn("Road: Unnamed residential road", options)

    def test_every_road_search_result_maps_to_a_graph_node(self):
        options = build_osm_search_options(self.places, self.roads)
        graph_node_ids = {place.id for place in self.places}

        self.assertTrue(set(options.values()).issubset(graph_node_ids))


if __name__ == "__main__":
    unittest.main()
