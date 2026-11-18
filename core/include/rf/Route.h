#ifndef RF_ROUTE_H
#define RF_ROUTE_H

#include "rf/DynArray.h"
#include "rf/Graph.h"

#include <cstddef>
#include <list>
#include <unordered_map>

namespace rf {

struct RouteResult {
    bool found;
    double distanceKm;
    double timeMin;
    int placesExplored;
    bool cacheHit;
    DynArray<int> placeIds;
    DynArray<int> roadIds;

    RouteResult()
        : found(false), distanceKm(0.0), timeMin(0.0), placesExplored(0), cacheHit(false)
    {
    }
};

class RouteCache {
public:
    explicit RouteCache(std::size_t capacity = 64);

    bool get(const Graph& graph,
             int startId,
             int endId,
             bool fastest,
             bool useAStar,
             RouteResult& result);
    void put(const Graph& graph,
             int startId,
             int endId,
             bool fastest,
             bool useAStar,
             const RouteResult& result);
    void clear();
    std::size_t size() const;

private:
    struct Key {
        const Graph* graph;
        std::size_t graphVersion;
        int startId;
        int endId;
        bool fastest;
        bool useAStar;

        bool operator==(const Key& other) const;
    };

    struct KeyHash {
        std::size_t operator()(const Key& key) const;
    };

    struct Entry {
        Key key;
        RouteResult result;
    };

    typedef std::list<Entry> Entries;
    std::size_t capacity_;
    Entries entries_;
    std::unordered_map<Key, Entries::iterator, KeyHash> index_;

    Key makeKey(const Graph& graph,
                int startId,
                int endId,
                bool fastest,
                bool useAStar) const;
};

RouteResult findRoute(const Graph& graph,
                      int startId,
                      int endId,
                      bool fastest,
                      bool useAStar,
                      RouteCache* cache = nullptr);
double straightLineKm(const Place& from, const Place& to);

}

#endif
