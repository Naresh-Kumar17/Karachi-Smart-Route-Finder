#include "rf/Graph.h"
#include "rf/MinHeap.h"
#include "rf/Route.h"
#include "rf/Stack.h"

#include <cassert>
#include <iostream>

using namespace std;
using namespace rf;

void makeTestGraph(Graph& graph)
{
    assert(graph.addPlace(" Alpha ", "town", 24.9000, 67.0000));
    assert(graph.addPlace("Bravo", "town", 24.9000, 67.0010));
    assert(graph.addPlace("Charlie", "hospital", 24.9010, 67.0000));
    assert(graph.addPlace("Delta", "town", 24.9010, 67.0010));

    assert(graph.addRoad("Alpha", "Bravo", "Slow street", 1.0, RoadType::Street, false) == 0);
    assert(graph.addRoad("Bravo", "Delta", "Fast road", 1.0, RoadType::Expressway, false) == 1);
    assert(graph.addRoad("Alpha", "Charlie", "Quick road", 1.5, RoadType::Expressway, false) == 2);
    assert(graph.addRoad("Charlie", "Delta", "Quick road 2", 1.5, RoadType::Expressway, false) == 3);
}

void testHashLookup()
{
    Graph graph;
    makeTestGraph(graph);
    int placeId = -1;
    assert(graph.findPlace(" alpha ", placeId));
    assert(placeId == 0);
    assert(graph.findPlace("CHARLIE", placeId));
    assert(placeId == 2);
    assert(!graph.findPlace("Unknown", placeId));
    assert(!graph.addPlace("alpha", "town", 24.0, 67.0));
}

void testRoadDirectionsAndBlocking()
{
    Graph graph;
    makeTestGraph(graph);
    assert(graph.neighbors(0).size() == 2);
    assert(graph.setRoadBlocked(0, true));
    assert(graph.road(0).blocked);
    assert(!graph.setRoadBlocked(50, true));

    const int oneWayRoad = graph.addRoad("Delta", "Alpha", "One way", 2.0, RoadType::Main, true);
    assert(oneWayRoad == 4);
    assert(graph.neighbors(3).size() == 3);
    assert(graph.neighbors(0).size() == 2);
}

void testWeakConnectivityAndDisjointSetUpdates()
{
    Graph graph;
    assert(graph.addPlace("Alpha", "town", 24.9, 67.0));
    assert(graph.addPlace("Bravo", "town", 24.9, 67.1));
    assert(graph.addPlace("Charlie", "town", 24.9, 67.2));
    assert(graph.addPlace("Delta", "town", 24.9, 67.3));
    assert(graph.addRoad("Alpha", "Bravo", "One way", 1.0, RoadType::Main, true) == 0);
    assert(graph.addRoad("Bravo", "Charlie", "Bridge", 1.0, RoadType::Main, true) == 1);

    assert(graph.weakComponentCount() == 2);
    assert(graph.weaklyConnected(0, 2));
    assert(!graph.weaklyConnected(0, 3));

    assert(graph.setRoadBlocked(1, true));
    assert(graph.weakComponentCount() == 3);
    assert(!graph.weaklyConnected(0, 2));
    assert(graph.setRoadBlocked(1, false));
    assert(graph.weakComponentCount() == 2);
    assert(graph.weaklyConnected(0, 2));
}

void testDistanceAndTimeRoutes()
{
    Graph graph;
    makeTestGraph(graph);
    int startId = -1;
    int endId = -1;
    assert(graph.findPlace("Alpha", startId));
    assert(graph.findPlace("Delta", endId));

    const RouteResult shortest = findRoute(graph, startId, endId, false, false);
    const RouteResult fastest = findRoute(graph, startId, endId, true, false);
    assert(shortest.found);
    assert(fastest.found);
    assert(shortest.distanceKm == 2.0);
    assert(fastest.distanceKm == 3.0);
    assert(fastest.timeMin < shortest.timeMin);
    assert(shortest.placeIds.size() == 3);
    assert(shortest.placeIds[0] == startId);
    assert(shortest.placeIds[2] == endId);
    assert(shortest.roadIds.size() == 2);
}

void testRouteCacheAndRoadStateInvalidation()
{
    Graph graph;
    makeTestGraph(graph);
    RouteCache cache(2);

    const RouteResult first = findRoute(graph, 0, 3, false, false, &cache);
    assert(first.found);
    assert(!first.cacheHit);

    const RouteResult cached = findRoute(graph, 0, 3, false, false, &cache);
    assert(cached.found);
    assert(cached.cacheHit);
    assert(cached.distanceKm == first.distanceKm);

    assert(graph.setRoadBlocked(0, true));
    const RouteResult afterBlock = findRoute(graph, 0, 3, false, false, &cache);
    assert(afterBlock.found);
    assert(!afterBlock.cacheHit);
    assert(afterBlock.distanceKm == 3.0);
    assert(cache.size() == 1);
}

void testRouteCacheLeastRecentlyUsedEviction()
{
    Graph graph;
    makeTestGraph(graph);
    RouteCache cache(2);

    assert(findRoute(graph, 0, 3, false, false, &cache).found);
    assert(findRoute(graph, 0, 1, false, false, &cache).found);
    assert(findRoute(graph, 0, 3, false, false, &cache).cacheHit);
    assert(findRoute(graph, 0, 2, false, false, &cache).found);
    assert(cache.size() == 2);
    assert(findRoute(graph, 0, 3, false, false, &cache).cacheHit);
    assert(!findRoute(graph, 0, 1, false, false, &cache).cacheHit);
}

void testAStarMatchesDijkstraForAllPairs()
{
    Graph graph;
    makeTestGraph(graph);
    for (int start = 0; start < static_cast<int>(graph.placeCount()); ++start) {
        for (int end = 0; end < static_cast<int>(graph.placeCount()); ++end) {
            for (int mode = 0; mode < 2; ++mode) {
                const RouteResult dijkstra = findRoute(graph, start, end, mode == 1, false);
                const RouteResult astar = findRoute(graph, start, end, mode == 1, true);
                assert(dijkstra.found == astar.found);
                if (dijkstra.found) {
                    const double dijkstraCost = mode == 1 ? dijkstra.timeMin : dijkstra.distanceKm;
                    const double astarCost = mode == 1 ? astar.timeMin : astar.distanceKm;
                    assert(dijkstraCost == astarCost);
                }
            }
        }
    }
}

void testNoRouteAndStartEqualsEnd()
{
    Graph graph;
    makeTestGraph(graph);
    assert(graph.setRoadBlocked(0, true));
    assert(graph.setRoadBlocked(2, true));
    const RouteResult missing = findRoute(graph, 0, 3, false, false);
    assert(!missing.found);

    const RouteResult samePlace = findRoute(graph, 0, 0, false, true);
    assert(samePlace.found);
    assert(samePlace.distanceKm == 0.0);
    assert(samePlace.timeMin == 0.0);
    assert(samePlace.placeIds.size() == 1);
}

void testHeapAndStack()
{
    MinHeap heap;
    heap.push(5.0, 5);
    heap.push(1.0, 1);
    heap.push(3.0, 3);
    assert(heap.pop().priority == 1.0);
    assert(heap.pop().priority == 3.0);
    assert(heap.pop().priority == 5.0);
    assert(heap.empty());

    Stack<int> stack;
    stack.push(4);
    stack.push(7);
    assert(stack.pop() == 7);
    assert(stack.pop() == 4);
    assert(stack.empty());
}

int main()
{
    testHashLookup();
    testRoadDirectionsAndBlocking();
    testWeakConnectivityAndDisjointSetUpdates();
    testDistanceAndTimeRoutes();
    testRouteCacheAndRoadStateInvalidation();
    testRouteCacheLeastRecentlyUsedEviction();
    testAStarMatchesDijkstraForAllPairs();
    testNoRouteAndStartEqualsEnd();
    testHeapAndStack();
    cout << "Core tests passed.\n";
    return 0;
}
