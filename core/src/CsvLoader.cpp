#include "rf/CsvLoader.h"

#include <cmath>
#include <cstdlib>
#include <fstream>
#include <sstream>

namespace rf {
namespace {

bool splitRow(const std::string& line, DynArray<std::string>& fields)
{
    std::stringstream stream(line);
    std::string field;
    while (std::getline(stream, field, ',')) {
        fields.push_back(field);
    }
    if (!line.empty() && line.back() == ',') {
        fields.push_back("");
    }
    return !fields.empty();
}

bool parseInteger(const std::string& text, int& value)
{
    char* end = nullptr;
    const long parsed = std::strtol(text.c_str(), &end, 10);
    if (end == text.c_str() || *end != '\0') {
        return false;
    }
    value = static_cast<int>(parsed);
    return true;
}

bool parseNumber(const std::string& text, double& value)
{
    char* end = nullptr;
    value = std::strtod(text.c_str(), &end);
    return end != text.c_str() && *end == '\0' && std::isfinite(value);
}

std::string cleanField(const std::string& value)
{
    std::size_t first = 0;
    while (first < value.size() && (value[first] == ' ' || value[first] == '\t' || value[first] == '\r')) {
        ++first;
    }
    std::size_t last = value.size();
    while (last > first && (value[last - 1] == ' ' || value[last - 1] == '\t' || value[last - 1] == '\r')) {
        --last;
    }
    return value.substr(first, last - first);
}

bool safeProtocolText(const std::string& text)
{
    return text.find_first_of("|;\r\n") == std::string::npos;
}

void addError(std::string& errors, const std::string& file, std::size_t line, const std::string& reason)
{
    if (!errors.empty()) {
        errors += "\n";
    }
    errors += file + ":" + std::to_string(line) + ": " + reason;
}

bool tooManyErrors(const std::string& errors)
{
    std::size_t count = 0;
    for (char character : errors) {
        if (character == '\n') {
            ++count;
        }
    }
    return count >= 49;
}

}

bool loadGraph(const std::string& placesPath,
               const std::string& roadsPath,
               Graph& graph,
               std::string& error)
{
    error.clear();

    std::ifstream placesFile(placesPath.c_str());
    if (!placesFile) {
        error = "cannot open " + placesPath;
        return false;
    }

    std::string line;
    std::size_t lineNumber = 0;
    int expectedId = 0;
    while (std::getline(placesFile, line)) {
        ++lineNumber;
        if (lineNumber == 1 && line.size() >= 3
            && static_cast<unsigned char>(line[0]) == 0xEF
            && static_cast<unsigned char>(line[1]) == 0xBB
            && static_cast<unsigned char>(line[2]) == 0xBF) {
            line.erase(0, 3);
        }

        const std::string trimmed = cleanField(line);
        if (trimmed.empty() || trimmed[0] == '#') {
            continue;
        }

        DynArray<std::string> fields;
        splitRow(line, fields);
        if (fields.size() == 5 && fields[0] == "id") {
            continue;
        }
        if (fields.size() != 5) {
            addError(error, placesPath, lineNumber, "expected 5 columns");
            if (tooManyErrors(error)) {
                break;
            }
            continue;
        }

        for (std::size_t i = 0; i < fields.size(); ++i) {
            fields[i] = cleanField(fields[i]);
        }

        int id = -1;
        double latitude = 0.0;
        double longitude = 0.0;
        if (!parseInteger(fields[0], id) || id != expectedId) {
            addError(error, placesPath, lineNumber, "place ids must start at 0 and increase by 1");
        } else if (fields[1].empty() || !safeProtocolText(fields[1]) || !safeProtocolText(fields[2])) {
            addError(error, placesPath, lineNumber, "place name or category is empty or contains a reserved character");
        } else if (!parseNumber(fields[3], latitude) || latitude < -90.0 || latitude > 90.0
                   || !parseNumber(fields[4], longitude) || longitude < -180.0 || longitude > 180.0) {
            addError(error, placesPath, lineNumber, "invalid latitude or longitude");
        } else if (!graph.addPlace(fields[1], fields[2], latitude, longitude)) {
            addError(error, placesPath, lineNumber, "duplicate place name");
        } else {
            ++expectedId;
            continue;
        }

        if (tooManyErrors(error)) {
            break;
        }
    }

    if (expectedId == 0 && error.empty()) {
        error = placesPath + ": no places found";
    }
    if (!error.empty()) {
        return false;
    }

    std::ifstream roadsFile(roadsPath.c_str());
    if (!roadsFile) {
        error = "cannot open " + roadsPath;
        return false;
    }

    lineNumber = 0;
    while (std::getline(roadsFile, line)) {
        ++lineNumber;
        const std::string trimmed = cleanField(line);
        if (trimmed.empty() || trimmed[0] == '#') {
            continue;
        }

        DynArray<std::string> fields;
        splitRow(line, fields);
        if ((fields.size() == 6 || fields.size() == 7) && fields[0] == "from") {
            continue;
        }
        if (fields.size() != 6 && fields.size() != 7) {
            addError(error, roadsPath, lineNumber, "expected 6 or 7 columns");
            if (tooManyErrors(error)) {
                break;
            }
            continue;
        }

        for (std::size_t i = 0; i < fields.size(); ++i) {
            fields[i] = cleanField(fields[i]);
        }

        double distanceKm = 0.0;
        RoadType type = RoadType::Street;
        int fromId = -1;
        int toId = -1;
        if (!safeProtocolText(fields[2]) || fields[2].empty()) {
            addError(error, roadsPath, lineNumber, "road name is empty or contains a reserved character");
        } else if (fields.size() == 7 && fields[6].find_first_of("|\r\n") != std::string::npos) {
            addError(error, roadsPath, lineNumber, "road geometry contains a reserved character");
        } else if (!parseNumber(fields[3], distanceKm) || distanceKm <= 0.0) {
            addError(error, roadsPath, lineNumber, "distance must be a positive number");
        } else if (!parseRoadType(fields[4], type)) {
            addError(error, roadsPath, lineNumber, "road type must be street, main, or expressway");
        } else if (fields[5] != "yes" && fields[5] != "no") {
            addError(error, roadsPath, lineNumber, "oneway must be yes or no");
        } else if (!graph.findPlace(fields[0], fromId)) {
            addError(error, roadsPath, lineNumber, "unknown place " + fields[0]);
        } else if (!graph.findPlace(fields[1], toId)) {
            addError(error, roadsPath, lineNumber, "unknown place " + fields[1]);
        } else if (graph.addRoad(
                       fields[0],
                       fields[1],
                       fields[2],
                       distanceKm,
                       type,
                       fields[5] == "yes",
                       fields.size() == 7 ? fields[6] : "") < 0) {
            addError(error, roadsPath, lineNumber, "road could not be added");
        }

        if (tooManyErrors(error)) {
            break;
        }
    }

    if (graph.roadCount() == 0 && error.empty()) {
        error = roadsPath + ": no roads found";
    }
    return error.empty();
}

}
