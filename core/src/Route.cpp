#include "rf/Route.h"

#include "rf/MinHeap.h"
#include "rf/Stack.h"

#include <cmath>
#include <functional>
#include <limits>

namespace rf {
namespace {

double heuristic(const Graph& graph, int placeId, int endId, bool fastest)
{
    const double distance = straightLineKm(graph.place(placeId), graph.place(endId));
    return fastest ? distance : distance;
}

}

RouteCache::RouteCache(std::size_t capacity)
    : capacity_(capacity)
{
}

bool RouteCache::Key::operator==(const Key& other) const
{
    return graph == other.graph
        && graphVersion == other.graphVersion
        && startId == other.startId
        && endId == other.endId
        && fastest == other.fastest
        && useAStar == other.useAStar;
}

std::size_t RouteCache::KeyHash::operator()(const Key& key) const
{
    std::size_t hash = std::hash<const Graph*>()(key.graph);
    const std::size_t values[] = {
        key.graphVersion,
        static_cast<std::size_t>(key.startId),
        static_cast<std::size_t>(key.endId),
        static_cast<std::size_t>(key.fastest),
        static_cast<std::size_t>(key.useAStar),
    };
    for (std::size_t value : values) {
        hash ^= value + 0x9e3779b9 + (hash << 6) + (hash >> 2);
    }
    return hash;
}

RouteCache::Key RouteCache::makeKey(const Graph& graph,
                                    int startId,
                                    int endId,
                                    bool fastest,
                                    bool useAStar) const
{
    Key key;
    key.graph = &graph;
    key.graphVersion = graph.roadStateVersion();
    key.startId = startId;
    key.endId = endId;
    key.fastest = fastest;
    key.useAStar = useAStar;
    return key;
}

bool RouteCache::get(const Graph& graph,
                     int startId,
                     int endId,
                     bool fastest,
                     bool useAStar,
                     RouteResult& result)
{
    const Key key = makeKey(graph, startId, endId, fastest, useAStar);
    const auto found = index_.find(key);
    if (found == index_.end()) {
        return false;
    }

    entries_.splice(entries_.begin(), entries_, found->second);
    result = found->second->result;
    result.cacheHit = true;
    return true;
}

void RouteCache::put(const Graph& graph,
                     int startId,
                     int endId,
                     bool fastest,
                     bool useAStar,
                     const RouteResult& result)
{
    if (capacity_ == 0) {
        return;
    }

    const Key key = makeKey(graph, startId, endId, fastest, useAStar);
    for (auto entry = entries_.begin(); entry != entries_.end();) {
        if (entry->key.graph == &graph
            && entry->key.graphVersion != key.graphVersion) {
            index_.erase(entry->key);
            entry = entries_.erase(entry);
        } else {
            ++entry;
        }
    }

    const auto found = index_.find(key);
    if (found != index_.end()) {
        found->second->result = result;
        found->second->result.cacheHit = false;
        entries_.splice(entries_.begin(), entries_, found->second);
        return;
    }

    Entry entry;
    entry.key = key;
    entry.result = result;
    entry.result.cacheHit = false;
    entries_.push_front(entry);
    index_[key] = entries_.begin();
    if (entries_.size() > capacity_) {
        index_.erase(entries_.back().key);
        entries_.pop_back();
    }
}

void RouteCache::clear()
{
    entries_.clear();
    index_.clear();
}

std::size_t RouteCache::size() const
{
    return entries_.size();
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

RouteResult findRoute(const Graph& graph,
                      int startId,
                      int endId,
                      bool fastest,
                      bool useAStar,
                      RouteCache* cache)
{
    RouteResult result;
    if (startId < 0 || endId < 0
        || static_cast<std::size_t>(startId) >= graph.placeCount()
        || static_cast<std::size_t>(endId) >= graph.placeCount()) {
        return result;
    }

    if (cache != nullptr && cache->get(graph, startId, endId, fastest, useAStar, result)) {
        return result;
    }
    if (!graph.weaklyConnected(startId, endId)) {
        if (cache != nullptr) {
            cache->put(graph, startId, endId, fastest, useAStar, result);
        }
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
        if (cache != nullptr) {
            cache->put(graph, startId, endId, fastest, useAStar, result);
        }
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
    if (cache != nullptr) {
        cache->put(graph, startId, endId, fastest, useAStar, result);
    }
    return result;
}

}
