#include "rf/CsvLoader.h"
#include "rf/Graph.h"
#include "rf/Route.h"

#include <cmath>
#include <cstdlib>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <sstream>
#include <string>

using namespace std;
using namespace rf;

namespace {

bool splitRequest(const string& text, char separator, DynArray<string>& parts)
{
    string part;
    stringstream stream(text);
    while (getline(stream, part, separator)) {
        parts.push_back(part);
    }
    if (!text.empty() && text.back() == separator) {
        parts.push_back("");
    }
    return true;
}

string joinIds(const DynArray<int>& ids)
{
    ostringstream result;
    for (size_t i = 0; i < ids.size(); ++i) {
        if (i > 0) {
            result << ',';
        }
        result << ids[i];
    }
    return result.str();
}

string joinRouteGeometry(const Graph& graph, const DynArray<int>& roadIds)
{
    ostringstream result;
    for (size_t i = 0; i < roadIds.size(); ++i) {
        if (i > 0) {
            result << '~';
        }
        result << graph.road(roadIds[i]).geometry;
    }
    return result.str();
}

bool loadData(const string& placesPath, const string& roadsPath, Graph& graph)
{
    string error;
    if (!loadGraph(placesPath, roadsPath, graph, error)) {
        cerr << error << '\n';
        return false;
    }
    return true;
}

bool checkData(const Graph& graph)
{
    if (graph.placeCount() < 2 || graph.roadCount() == 0) {
        cerr << "data check: at least two places and one road are required\n";
        return false;
    }

    for (size_t roadId = 0; roadId < graph.roadCount(); ++roadId) {
        const Road& road = graph.road(static_cast<int>(roadId));
        const double straightDistance = straightLineKm(graph.place(road.from), graph.place(road.to));
        if (road.distanceKm + 0.001 < straightDistance) {
            cerr << "data check: road " << roadId << " is shorter than the straight-line distance\n";
            return false;
        }
    }

    cout << "places: " << graph.placeCount() << '\n';
    cout << "roads:  " << graph.roadCount() << '\n';
    cout << "RESULT: data format and road distances look valid\n";
    return true;
}

void printPlaces(const Graph& graph)
{
    cout << graph.placeCount() << '\n';
    for (size_t i = 0; i < graph.placeCount(); ++i) {
        const Place& place = graph.place(static_cast<int>(i));
        cout << place.id << '|' << place.name << '|' << place.category << '|'
             << fixed << setprecision(6) << place.latitude << '|' << place.longitude << '\n';
    }
}

void printRoads(const Graph& graph)
{
    cout << graph.roadCount() << '\n';
    for (size_t i = 0; i < graph.roadCount(); ++i) {
        const Road& road = graph.road(static_cast<int>(i));
        cout << road.id << '|' << road.from << '|' << road.to << '|' << road.name << '|'
             << fixed << setprecision(2) << road.distanceKm << '|' << roadTypeName(road.type) << '|'
             << (road.oneWay ? "yes" : "no") << '|' << (road.blocked ? "yes" : "no") << '\n';
    }
}

void handleRequest(Graph& graph, RouteCache& routeCache, const string& request)
{
    if (request == "PLACES") {
        printPlaces(graph);
        cout.flush();
        return;
    }
    if (request == "ROADS") {
        printRoads(graph);
        cout.flush();
        return;
    }
    if (request == "COMPONENTS") {
        cout << graph.weakComponentCount() << '\n' << flush;
        return;
    }

    if (request.compare(0, 6, "ROUTE ") == 0) {
        DynArray<string> fields;
        splitRequest(request.substr(6), '|', fields);
        if (fields.size() != 4) {
            cout << "ERR|ROUTE needs from|to|distance-or-time|dijkstra-or-astar\n" << flush;
            return;
        }

        int startId = -1;
        int endId = -1;
        if (!graph.findPlace(fields[0], startId)) {
            cout << "ERR|Unknown start place: " << fields[0] << '\n' << flush;
            return;
        }
        if (!graph.findPlace(fields[1], endId)) {
            cout << "ERR|Unknown destination: " << fields[1] << '\n' << flush;
            return;
        }
        if (fields[2] != "distance" && fields[2] != "time") {
            cout << "ERR|Mode must be distance or time\n" << flush;
            return;
        }
        if (fields[3] != "dijkstra" && fields[3] != "astar") {
            cout << "ERR|Algorithm must be dijkstra or astar\n" << flush;
            return;
        }

        const RouteResult result = findRoute(
            graph,
            startId,
            endId,
            fields[2] == "time",
            fields[3] == "astar",
            &routeCache);
        if (!result.found) {
            cout << "NONE\n" << flush;
            return;
        }
        cout << fixed << setprecision(2)
             << "OK|" << result.distanceKm << '|' << result.timeMin << '|'
             << result.placesExplored << '|' << joinIds(result.placeIds) << '|'
             << joinIds(result.roadIds) << '|'
             << joinRouteGeometry(graph, result.roadIds) << '|'
             << (result.cacheHit ? "yes" : "no") << '\n' << flush;
        return;
    }

    if (request.compare(0, 6, "BLOCK ") == 0 || request.compare(0, 8, "UNBLOCK ") == 0) {
        const bool block = request.compare(0, 6, "BLOCK ") == 0;
        const string idText = request.substr(block ? 6 : 8);
        char* end = nullptr;
        const long roadId = strtol(idText.c_str(), &end, 10);
        if (end == idText.c_str() || *end != '\0' || roadId < 0
            || !graph.setRoadBlocked(static_cast<int>(roadId), block)) {
            cout << "ERR|Invalid road number\n" << flush;
            return;
        }
        routeCache.clear();
        cout << "OK\n" << flush;
        return;
    }

    if (request == "QUIT") {
        cout << "BYE\n" << flush;
        return;
    }

    cout << "ERR|Unknown command\n" << flush;
}

}

int main(int argc, char* argv[])
{
    string defaultPlacesPath = "data/places.csv";
    string defaultRoadsPath = "data/roads.csv";
    ifstream osmPlaces("data/karachi_osm/places.csv");
    ifstream osmRoads("data/karachi_osm/roads.csv");
    if (osmPlaces && osmRoads) {
        defaultPlacesPath = "data/karachi_osm/places.csv";
        defaultRoadsPath = "data/karachi_osm/roads.csv";
    }
    const string placesPath = argc > 2 ? argv[2] : defaultPlacesPath;
    const string roadsPath = argc > 3 ? argv[3] : defaultRoadsPath;
    Graph graph;
    if (!loadData(placesPath, roadsPath, graph)) {
        return 1;
    }

    if (argc > 1 && string(argv[1]) == "--check-data") {
        return checkData(graph) ? 0 : 1;
    }

    if (argc > 1 && string(argv[1]) == "--serve") {
        RouteCache routeCache;
        string request;
        while (getline(cin, request)) {
            if (request == "QUIT") {
                handleRequest(graph, routeCache, request);
                break;
            }
            handleRequest(graph, routeCache, request);
        }
        return 0;
    }

    cout << "Karachi Smart Route Finder\n";
    cout << "Run with --serve for the Python GUI or --check-data to validate the road data.\n";
    return 0;
}
