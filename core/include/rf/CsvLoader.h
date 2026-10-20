#ifndef RF_CSV_LOADER_H
#define RF_CSV_LOADER_H

#include "rf/Graph.h"

#include <string>

namespace rf {

bool loadGraph(const std::string& placesPath,
               const std::string& roadsPath,
               Graph& graph,
               std::string& error);

}

#endif
