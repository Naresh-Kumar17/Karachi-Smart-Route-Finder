import sys
import unittest
from pathlib import Path


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "gui"))

from spatial_index import SpatialIndex


class SpatialIndexTests(unittest.TestCase):
    def test_query_returns_intersecting_items_across_tree_levels(self):
        entries = [
            (float(index), float(index), float(index), float(index), index)
            for index in range(100)
        ]
        index = SpatialIndex(entries, max_children=4)

        self.assertEqual(
            set(index.query((20.5, 20.5, 27.5, 27.5))),
            set(range(21, 28)),
        )

    def test_query_includes_boundary_intersections_and_bounding_boxes(self):
        index = SpatialIndex(
            [
                (0.0, 0.0, 2.0, 2.0, 1),
                (2.0, 2.0, 4.0, 4.0, 2),
                (5.0, 5.0, 5.0, 5.0, 3),
            ]
        )

        self.assertEqual(set(index.query((2.0, 2.0, 3.0, 3.0))), {1, 2})

    def test_empty_tree_and_rebuild(self):
        index = SpatialIndex()
        self.assertEqual(index.query((-1.0, -1.0, 1.0, 1.0)), [])

        index.build([(10.0, 20.0, 10.0, 20.0, 7)])
        self.assertEqual(index.query((9.0, 19.0, 11.0, 21.0)), [7])

    def test_invalid_bounds_are_rejected(self):
        with self.assertRaises(ValueError):
            SpatialIndex([(2.0, 0.0, 1.0, 1.0, 1)])

        with self.assertRaises(ValueError):
            SpatialIndex().query((1.0, 0.0, 0.0, 1.0))


if __name__ == "__main__":
    unittest.main()
