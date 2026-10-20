#include "rf/CsvLoader.h"
#include "rf/Graph.h"
#include "rf/Route.h"
#include "rf/Stack.h"

#include <cmath>
#include <cstdlib>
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
    if (graph.placeCount() < 40 || graph.placeCount() > 60) {
        cerr << "data check: expected 40-60 places; found " << graph.placeCount() << '\n';
        return false;
    }
    if (graph.roadCount() < 100 || graph.roadCount() > 150) {
        cerr << "data check: expected 100-150 roads; found " << graph.roadCount() << '\n';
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

    DynArray<bool> visited;
    for (size_t i = 0; i < graph.placeCount(); ++i) {
        visited.push_back(false);
    }
    Stack<int> pending;
    pending.push(0);
    visited[0] = true;
    while (!pending.empty()) {
        const int placeId = pending.pop();
        const DynArray<Edge>& edges = graph.neighbors(placeId);
        for (size_t i = 0; i < edges.size(); ++i) {
            if (!visited[static_cast<size_t>(edges[i].to)]) {
                visited[static_cast<size_t>(edges[i].to)] = true;
                pending.push(edges[i].to);
            }
        }
    }

    for (size_t i = 0; i < visited.size(); ++i) {
        if (!visited[i]) {
            cerr << "data check: " << graph.place(static_cast<int>(i)).name << " is unreachable from the first place\n";
            return false;
        }
    }

    cout << "places: " << graph.placeCount() << '\n';
    cout << "roads:  " << graph.roadCount() << '\n';
    cout << "RESULT: data looks fine (verification status is listed in data/DATA_NOTES.md)\n";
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

void handleRequest(Graph& graph, const string& request)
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
            fields[3] == "astar");
        if (!result.found) {
            cout << "NONE\n" << flush;
            return;
        }
        cout << fixed << setprecision(2)
             << "OK|" << result.distanceKm << '|' << result.timeMin << '|'
             << result.placesExplored << '|' << joinIds(result.placeIds) << '|'
             << joinIds(result.roadIds) << '\n' << flush;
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
    const string placesPath = argc > 2 ? argv[2] : "data/places.csv";
    const string roadsPath = argc > 3 ? argv[3] : "data/roads.csv";
    Graph graph;
    if (!loadData(placesPath, roadsPath, graph)) {
        return 1;
    }

    if (argc > 1 && string(argv[1]) == "--check-data") {
        return checkData(graph) ? 0 : 1;
    }

    if (argc > 1 && string(argv[1]) == "--serve") {
        string request;
        while (getline(cin, request)) {
            if (request == "QUIT") {
                handleRequest(graph, request);
                break;
            }
            handleRequest(graph, request);
        }
        return 0;
    }

    cout << "Karachi Smart Route Finder\n";
    cout << "Run with --serve for the Python GUI or --check-data to validate the draft map.\n";
    return 0;
}
