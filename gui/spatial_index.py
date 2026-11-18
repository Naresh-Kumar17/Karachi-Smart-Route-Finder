class _Node:
    __slots__ = ("bounds", "children", "is_leaf")

    def __init__(self, children, is_leaf):
        self.children = children
        self.is_leaf = is_leaf
        self.bounds = _combined_bounds(children, is_leaf)


def _item_bounds(item, is_leaf):
    return item[:4] if is_leaf else item.bounds


def _combined_bounds(items, is_leaf):
    bounds = [_item_bounds(item, is_leaf) for item in items]
    return (
        min(item[0] for item in bounds),
        min(item[1] for item in bounds),
        max(item[2] for item in bounds),
        max(item[3] for item in bounds),
    )


def _intersects(first, second):
    return not (
        first[2] < second[0]
        or first[0] > second[2]
        or first[3] < second[1]
        or first[1] > second[3]
    )


class SpatialIndex:
    """Bulk-loaded R-tree for querying longitude/latitude bounding boxes."""

    def __init__(self, entries=(), max_children=16):
        if max_children < 2:
            raise ValueError("An R-tree node must allow at least two children")
        self.max_children = max_children
        self.root = None
        self.build(entries)

    def build(self, entries):
        items = []
        for entry in entries:
            if len(entry) != 5:
                raise ValueError("Spatial entries must contain bounds and an item ID")
            min_x, min_y, max_x, max_y, item_id = entry
            if min_x > max_x or min_y > max_y:
                raise ValueError("Spatial entry bounds are inverted")
            items.append((min_x, min_y, max_x, max_y, item_id))

        if not items:
            self.root = None
            return

        items.sort(key=lambda item: ((item[0] + item[2]) / 2, (item[1] + item[3]) / 2))
        level = [
            _Node(items[index:index + self.max_children], True)
            for index in range(0, len(items), self.max_children)
        ]
        while len(level) > 1:
            level.sort(
                key=lambda node: (
                    (node.bounds[0] + node.bounds[2]) / 2,
                    (node.bounds[1] + node.bounds[3]) / 2,
                )
            )
            level = [
                _Node(level[index:index + self.max_children], False)
                for index in range(0, len(level), self.max_children)
            ]
        self.root = level[0]

    def query(self, bounds):
        if len(bounds) != 4 or bounds[0] > bounds[2] or bounds[1] > bounds[3]:
            raise ValueError("Query bounds must be an ordered four-value rectangle")
        if self.root is None:
            return []
        if not _intersects(self.root.bounds, bounds):
            return []

        matches = []
        pending = [self.root]
        while pending:
            node = pending.pop()
            if node.is_leaf:
                for item in node.children:
                    if _intersects(item[:4], bounds):
                        matches.append(item[4])
            else:
                pending.extend(
                    child for child in node.children
                    if _intersects(child.bounds, bounds)
                )
        return matches
