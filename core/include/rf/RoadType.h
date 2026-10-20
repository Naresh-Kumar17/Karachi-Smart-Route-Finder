#ifndef RF_ROAD_TYPE_H
#define RF_ROAD_TYPE_H

#include <string>

namespace rf {

enum class RoadType {
    Street,
    Main,
    Expressway
};

bool parseRoadType(const std::string& text, RoadType& type);
std::string roadTypeName(RoadType type);
double roadSpeedKmh(RoadType type);

}

#endif
