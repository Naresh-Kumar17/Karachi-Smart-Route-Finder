#include "rf/Graph.h"

namespace rf {

bool Graph::addPlace(const std::string& name, const std::string& category, double latitude, double longitude)
{
    Place newPlace;
    newPlace.id = static_cast<int>(places_.size());
    newPlace.name = name;
    newPlace.category = category;
    newPlace.latitude = latitude;
    newPlace.longitude = longitude;

    if (!placeIds_.insert(name, newPlace.id)) {
        return false;
    }

    if (weakComponentsDirty_) {
        rebuildWeakComponents();
    }
    places_.push_back(std::move(newPlace));
    adjacency_.push_back(DynArray<Edge>());
    weakComponents_.addElement();
    ++roadStateVersion_;
    return true;
}

int Graph::addRoad(const std::string& fromName,
                   const std::string& toName,
                   const std::string& roadName,
                   double distanceKm,
                   RoadType type,
                   bool oneWay,
                   const std::string& geometry)
{
    int fromId = -1;
    int toId = -1;
    if (!findPlace(fromName, fromId) || !findPlace(toName, toId)
        || fromId == toId || distanceKm <= 0.0) {
        return -1;
    }

    if (weakComponentsDirty_) {
        rebuildWeakComponents();
    }

    Road newRoad;
    newRoad.id = static_cast<int>(roads_.size());
    newRoad.from = fromId;
    newRoad.to = toId;
    newRoad.name = roadName;
    newRoad.geometry = geometry;
    newRoad.distanceKm = distanceKm;
    newRoad.timeMin = distanceKm / roadSpeedKmh(type) * 60.0;
    newRoad.type = type;
    newRoad.oneWay = oneWay;
    newRoad.blocked = false;

    roads_.push_back(std::move(newRoad));

    Edge forward;
    forward.to = toId;
    forward.roadId = static_cast<int>(roads_.size() - 1);
    adjacency_[static_cast<std::size_t>(fromId)].push_back(forward);

    if (!oneWay) {
        Edge reverse;
        reverse.to = fromId;
        reverse.roadId = static_cast<int>(roads_.size() - 1);
        adjacency_[static_cast<std::size_t>(toId)].push_back(reverse);
    }

    weakComponents_.unite(fromId, toId);
    ++roadStateVersion_;
    return static_cast<int>(roads_.size() - 1);
}

bool Graph::findPlace(const std::string& name, int& id) const
{
    return placeIds_.find(name, id);
}

bool Graph::setRoadBlocked(int roadId, bool blocked)
{
    if (roadId < 0 || static_cast<std::size_t>(roadId) >= roads_.size()) {
        return false;
    }
    Road& road = roads_[static_cast<std::size_t>(roadId)];
    if (road.blocked != blocked) {
        road.blocked = blocked;
        weakComponentsDirty_ = true;
        ++roadStateVersion_;
    }
    return true;
}

bool Graph::weaklyConnected(int firstPlaceId, int secondPlaceId) const
{
    if (firstPlaceId < 0 || secondPlaceId < 0
        || static_cast<std::size_t>(firstPlaceId) >= places_.size()
        || static_cast<std::size_t>(secondPlaceId) >= places_.size()) {
        return false;
    }
    rebuildWeakComponents();
    const int firstRoot = weakComponents_.find(firstPlaceId);
    const int secondRoot = weakComponents_.find(secondPlaceId);
    return firstRoot == secondRoot;
}

std::size_t Graph::weakComponentCount() const
{
    rebuildWeakComponents();
    return weakComponents_.componentCount();
}

std::size_t Graph::roadStateVersion() const
{
    return roadStateVersion_;
}

void Graph::rebuildWeakComponents() const
{
    if (!weakComponentsDirty_) {
        return;
    }

    weakComponents_ = DisjointSet();
    for (std::size_t i = 0; i < places_.size(); ++i) {
        weakComponents_.addElement();
    }
    for (std::size_t i = 0; i < roads_.size(); ++i) {
        const Road& road = roads_[i];
        if (!road.blocked) {
            weakComponents_.unite(road.from, road.to);
        }
    }
    weakComponentsDirty_ = false;
}

std::size_t Graph::placeCount() const
{
    return places_.size();
}

std::size_t Graph::roadCount() const
{
    return roads_.size();
}

const Place& Graph::place(int id) const
{
    return places_.at(static_cast<std::size_t>(id));
}

const Road& Graph::road(int id) const
{
    return roads_.at(static_cast<std::size_t>(id));
}

const DynArray<Edge>& Graph::neighbors(int placeId) const
{
    return adjacency_.at(static_cast<std::size_t>(placeId));
}

double Graph::edgeCost(const Road& road, bool fastest) const
{
    return fastest ? road.timeMin : road.distanceKm;
}

}
