#ifndef RF_ROUTE_H
#define RF_ROUTE_H

#include "rf/DynArray.h"
#include "rf/Graph.h"

namespace rf {

struct RouteResult {
    bool found;
    double distanceKm;
    double timeMin;
    int placesExplored;
    DynArray<int> placeIds;
    DynArray<int> roadIds;

    RouteResult()
        : found(false), distanceKm(0.0), timeMin(0.0), placesExplored(0)
    {
    }
};

RouteResult findRoute(const Graph& graph, int startId, int endId, bool fastest, bool useAStar);
double straightLineKm(const Place& from, const Place& to);

}

#endif
