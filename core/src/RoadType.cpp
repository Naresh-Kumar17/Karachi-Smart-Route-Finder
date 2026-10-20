#include "rf/RoadType.h"

namespace rf {

bool parseRoadType(const std::string& text, RoadType& type)
{
    if (text == "street") {
        type = RoadType::Street;
        return true;
    }
    if (text == "main") {
        type = RoadType::Main;
        return true;
    }
    if (text == "expressway") {
        type = RoadType::Expressway;
        return true;
    }
    return false;
}

std::string roadTypeName(RoadType type)
{
    switch (type) {
    case RoadType::Street:
        return "street";
    case RoadType::Main:
        return "main";
    case RoadType::Expressway:
        return "expressway";
    }
    return "street";
}

double roadSpeedKmh(RoadType type)
{
    switch (type) {
    case RoadType::Street:
        return 25.0;
    case RoadType::Main:
        return 40.0;
    case RoadType::Expressway:
        return 60.0;
    }
    return 25.0;
}

}
