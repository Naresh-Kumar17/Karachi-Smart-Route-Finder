#ifndef RF_GRAPH_H
#define RF_GRAPH_H

#include "rf/DynArray.h"
#include "rf/DisjointSet.h"
#include "rf/HashTable.h"
#include "rf/RoadType.h"

#include <cstddef>
#include <string>

namespace rf {

struct Place {
    int id;
    std::string name;
    std::string category;
    double latitude;
    double longitude;
};

struct Road {
    int id;
    int from;
    int to;
    std::string name;
    std::string geometry;
    double distanceKm;
    double timeMin;
    RoadType type;
    bool oneWay;
    bool blocked;
};

struct Edge {
    int to;
    int roadId;
};

class Graph {
public:
    bool addPlace(const std::string& name, const std::string& category, double latitude, double longitude);
    int addRoad(const std::string& fromName,
                const std::string& toName,
                const std::string& roadName,
                double distanceKm,
                RoadType type,
                bool oneWay,
                const std::string& geometry = "");
    bool findPlace(const std::string& name, int& id) const;
    bool setRoadBlocked(int roadId, bool blocked);
    bool weaklyConnected(int firstPlaceId, int secondPlaceId) const;
    std::size_t weakComponentCount() const;
    std::size_t roadStateVersion() const;

    std::size_t placeCount() const;
    std::size_t roadCount() const;
    const Place& place(int id) const;
    const Road& road(int id) const;
    const DynArray<Edge>& neighbors(int placeId) const;
    double edgeCost(const Road& road, bool fastest) const;

private:
    DynArray<Place> places_;
    DynArray<Road> roads_;
    DynArray<DynArray<Edge>> adjacency_;
    HashTable placeIds_;
    mutable DisjointSet weakComponents_;
    mutable bool weakComponentsDirty_ = false;
    std::size_t roadStateVersion_ = 0;

    void rebuildWeakComponents() const;
};

}

#endif
