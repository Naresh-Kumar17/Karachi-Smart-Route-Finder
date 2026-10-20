# Setup

Follow these steps to build the C++ starter and run the Python GUI. Phase 1 is still in progress; the map data and data checker are not in the project yet.

## 1. Install

| Tool | Why | Check it works |
|------|-----|----------------|
| C++ compiler (MinGW-w64 or MSVC; GCC/Clang on Linux) | Builds the program | `g++ --version` |
| CMake 3.16 or newer | Builds the project | `cmake --version` |
| Git | Gets the project | `git --version` |
| Python 3.10 or newer with Tkinter | Runs the GUI | `python --version` and `python -c "import tkinter; print('Tkinter is ready')"` |

Tkinter is part of Python's standard library, so no extra Python packages are needed. Some minimal Python installations may not include Tkinter; install a regular Python build that includes Tcl/Tk if the check fails.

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
python gui\main.py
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
| `g++` not found | Install a C++ compiler |
| `No module named tkinter` | Install Python with Tcl/Tk support enabled |
| Build files are out of date | Delete only the project's `build` folder, then run the CMake commands again |

## 5. Git habits

- Work on a feature branch, not directly on `main`.
- Do not commit `build/` folders; `.gitignore` excludes them.
- Keep each commit about one meaningful change.
- Ask the project owner before pushing or opening a pull request for a completed phase.
- Do not edit the CSV files at the same time as someone else. Coordinate first.
