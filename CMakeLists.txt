cmake_minimum_required(VERSION 3.16)

project(KarachiSmartRouteFinder LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

add_executable(route_finder
    app/main.cpp
    core/src/CsvLoader.cpp
    core/src/Graph.cpp
    core/src/HashTable.cpp
    core/src/RoadType.cpp
    core/src/Route.cpp
)
target_include_directories(route_finder PRIVATE core/include)

if(MSVC)
    target_compile_options(route_finder PRIVATE /W4)
else()
    target_compile_options(route_finder PRIVATE -Wall -Wextra -Wpedantic)
endif()

include(CTest)

if(BUILD_TESTING)
    add_executable(dyn_array_tests
        tests/dyn_array_tests.cpp
    )
    target_include_directories(dyn_array_tests PRIVATE core/include)
    add_test(NAME dyn_array_tests COMMAND dyn_array_tests)

    add_executable(core_tests
        tests/core_tests.cpp
        core/src/Graph.cpp
        core/src/HashTable.cpp
        core/src/RoadType.cpp
        core/src/Route.cpp
    )
    target_include_directories(core_tests PRIVATE core/include)
    add_test(NAME core_tests COMMAND core_tests)

    add_test(
        NAME draft_data_check
        COMMAND route_finder --check-data
            "${CMAKE_CURRENT_SOURCE_DIR}/data/places.csv"
            "${CMAKE_CURRENT_SOURCE_DIR}/data/roads.csv"
    )

    add_test(
        NAME karachi_osm_data_check
        COMMAND route_finder --check-data
            "${CMAKE_CURRENT_SOURCE_DIR}/data/karachi_osm/places.csv"
            "${CMAKE_CURRENT_SOURCE_DIR}/data/karachi_osm/roads.csv"
    )
endif()
