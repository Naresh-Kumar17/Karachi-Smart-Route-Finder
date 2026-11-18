import sys
import unittest
from pathlib import Path


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "gui"))

from backend import Place, Road
from main import (
    PlaceSearchTrie,
    build_osm_search_options,
    search_place_suggestions,
)


class PlaceSearchTests(unittest.TestCase):
    def test_exact_and_prefix_matches_are_prioritized(self):
        names = [
            "Central Avenue",
            "Airport Road",
            "Jinnah Airport",
            "Jinnah Airport Terminal",
        ]

        self.assertEqual(
            search_place_suggestions(names, "jinnah airport"),
            ["Jinnah Airport", "Jinnah Airport Terminal"],
        )

    def test_multi_word_search_is_order_independent(self):
        names = ["North Nazimabad", "Nazimabad North", "Nazimabad"]

        self.assertEqual(
            search_place_suggestions(names, "nazimabad north"),
            ["Nazimabad North", "North Nazimabad"],
        )

    def test_limit_applies_after_relevance_ranking(self):
        names = [f"Jinnah Airport Stop {index}" for index in range(150)]
        names.append("Jinnah Airport")

        self.assertEqual(
            search_place_suggestions(names, "Jinnah Airport", limit=1),
            ["Jinnah Airport"],
        )

    def test_empty_query_returns_initial_suggestions(self):
        names = ["Airport", "Keamari"]

        self.assertEqual(search_place_suggestions(names, "  "), names)

    def test_trie_search_preserves_ranked_prefix_and_substring_results(self):
        names = [
            "North Nazimabad",
            "Nazimabad North",
            "Jinnah Airport",
            "Airport Road",
            "Old Jinnah International Airport",
        ]
        trie = PlaceSearchTrie(names)

        for query in ("jinnah airport", "airport jinnah", "innah", "north naz"):
            with self.subTest(query=query):
                self.assertEqual(
                    search_place_suggestions(names, query),
                    search_place_suggestions(names, query, search_trie=trie),
                )

    def test_trie_search_keeps_top_matches_before_limit(self):
        names = [f"Airport Road {index}" for index in range(150)]
        names.append("Airport Road")
        trie = PlaceSearchTrie(names)

        self.assertEqual(
            search_place_suggestions(names, "Airport Road", limit=1),
            search_place_suggestions(
                names,
                "Airport Road",
                limit=1,
                search_trie=trie,
            ),
        )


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
