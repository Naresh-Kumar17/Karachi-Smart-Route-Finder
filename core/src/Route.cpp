#include "rf/Route.h"

#include "rf/MinHeap.h"
#include "rf/Stack.h"

#include <cmath>
#include <limits>

namespace rf {
namespace {

double heuristic(const Graph& graph, int placeId, int endId, bool fastest)
{
    const double distance = straightLineKm(graph.place(placeId), graph.place(endId));
    return fastest ? distance : distance;
}

}

double straightLineKm(const Place& from, const Place& to)
{
    const double pi = 3.14159265358979323846;
    const double earthRadiusKm = 6371.0;
    const double fromLat = from.latitude * pi / 180.0;
    const double toLat = to.latitude * pi / 180.0;
    const double deltaLat = (to.latitude - from.latitude) * pi / 180.0;
    const double deltaLon = (to.longitude - from.longitude) * pi / 180.0;

    const double value = std::sin(deltaLat / 2.0) * std::sin(deltaLat / 2.0)
        + std::cos(fromLat) * std::cos(toLat)
            * std::sin(deltaLon / 2.0) * std::sin(deltaLon / 2.0);
    return earthRadiusKm * 2.0 * std::atan2(std::sqrt(value), std::sqrt(1.0 - value));
}

RouteResult findRoute(const Graph& graph, int startId, int endId, bool fastest, bool useAStar)
{
    RouteResult result;
    if (startId < 0 || endId < 0
        || static_cast<std::size_t>(startId) >= graph.placeCount()
        || static_cast<std::size_t>(endId) >= graph.placeCount()) {
        return result;
    }

    if (!graph.weaklyConnected(startId, endId)) {
        return result;
    }

    const std::size_t placeCount = graph.placeCount();
    const double infinity = std::numeric_limits<double>::infinity();
    DynArray<double> costs;
    DynArray<int> previousPlace;
    DynArray<int> previousRoad;
    DynArray<bool> finished;
    for (std::size_t i = 0; i < placeCount; ++i) {
        costs.push_back(infinity);
        previousPlace.push_back(-1);
        previousRoad.push_back(-1);
        finished.push_back(false);
    }

    costs[static_cast<std::size_t>(startId)] = 0.0;
    MinHeap pending;
    pending.push(0.0, startId);

    while (!pending.empty()) {
        const HeapItem current = pending.pop();
        const std::size_t currentIndex = static_cast<std::size_t>(current.placeId);
        if (finished[currentIndex]) {
            continue;
        }

        finished[currentIndex] = true;
        ++result.placesExplored;
        if (current.placeId == endId) {
            break;
        }

        const DynArray<Edge>& edges = graph.neighbors(current.placeId);
        for (std::size_t i = 0; i < edges.size(); ++i) {
            const Edge& edge = edges[i];
            const Road& road = graph.road(edge.roadId);
            if (road.blocked || finished[static_cast<std::size_t>(edge.to)]) {
                continue;
            }

            const double newCost = costs[currentIndex] + graph.edgeCost(road, fastest);
            const std::size_t nextIndex = static_cast<std::size_t>(edge.to);
            if (newCost < costs[nextIndex]) {
                costs[nextIndex] = newCost;
                previousPlace[nextIndex] = current.placeId;
                previousRoad[nextIndex] = edge.roadId;

                double priority = newCost;
                if (useAStar) {
                    priority += heuristic(graph, edge.to, endId, fastest);
                }
                pending.push(priority, edge.to);
            }
        }
    }

    if (!finished[static_cast<std::size_t>(endId)]) {
        return result;
    }

    Stack<int> placeStack;
    Stack<int> roadStack;
    int currentPlace = endId;
    placeStack.push(currentPlace);
    while (currentPlace != startId) {
        const int roadId = previousRoad[static_cast<std::size_t>(currentPlace)];
        const int parentId = previousPlace[static_cast<std::size_t>(currentPlace)];
        if (roadId < 0 || parentId < 0) {
            return RouteResult();
        }
        roadStack.push(roadId);
        currentPlace = parentId;
        placeStack.push(currentPlace);
    }

    while (!placeStack.empty()) {
        result.placeIds.push_back(placeStack.pop());
    }
    while (!roadStack.empty()) {
        const int roadId = roadStack.pop();
        result.roadIds.push_back(roadId);
        const Road& road = graph.road(roadId);
        result.distanceKm += road.distanceKm;
        result.timeMin += road.timeMin;
    }
    result.found = true;
    return result;
}

}
