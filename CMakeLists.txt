cmake_minimum_required(VERSION 3.16)

project(KarachiSmartRouteFinder LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

add_executable(route_finder
    app/main.cpp
)

include(CTest)

if(BUILD_TESTING)
    add_executable(dyn_array_tests
        tests/dyn_array_tests.cpp
    )
    target_include_directories(dyn_array_tests PRIVATE core/include)
    add_test(NAME dyn_array_tests COMMAND dyn_array_tests)
endif()
