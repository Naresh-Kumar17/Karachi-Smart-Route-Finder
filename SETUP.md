# Setup

Follow these steps to build the starter program. Phase 1 is still in progress; the map data, data checker, and Qt test program are not in the project yet.

## 1. Install

| Tool | Why | Check it works |
|------|-----|----------------|
| C++ compiler (MinGW-w64 or MSVC; GCC/Clang on Linux) | Builds the program | `g++ --version` |
| CMake 3.16 or newer | Builds the project | `cmake --version` |
| Git | Gets the project | `git --version` |
| Qt 6 with Widgets | Used later for the GUI | Not needed for the starter program |

On Windows, Qt Creator with a MinGW kit is one option for installing the compiler and CMake.

## 2. Get the code

```text
git clone https://github.com/Naresh-Kumar17/Karachi-Smart-Route-Finder.git
cd Karachi-Smart-Route-Finder
```

## 3. Build and run

Run these commands from the project folder:

```text
cmake -S . -B build
cmake --build build
ctest --test-dir build -C Debug --output-on-failure
build\route_finder.exe
```

With MSVC, the program may be at `build\Debug\route_finder.exe`.

Expected output:

```text
Karachi Smart Route Finder
Project setup is ready. Routing features are coming next.
```

## 4. Common problems

| Problem | Fix |
|---------|-----|
| `cmake` not found | Install CMake or add its `bin` folder to PATH |
| `g++` not found | Install a C++ compiler or use a configured Qt Creator kit |
| Build files are out of date | Delete only the project's `build` folder, then run the CMake commands again |

## 5. Git habits

- Work on a feature branch, not directly on `main`.
- Do not commit `build/` folders; `.gitignore` excludes them.
- Keep each commit about one meaningful change.
- Ask the project owner before pushing or opening a pull request for a completed phase.
- Do not edit the CSV files at the same time as someone else. Coordinate first.
