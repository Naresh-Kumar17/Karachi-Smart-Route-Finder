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

    places_.push_back(std::move(newPlace));
    adjacency_.push_back(DynArray<Edge>());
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
    roads_[static_cast<std::size_t>(roadId)].blocked = blocked;
    return true;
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
