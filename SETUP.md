# Setup

Get the project running on your laptop. Do this in the first week, **all three members**.

## 1. Install
| Tool | Why | Check it works |
|------|-----|----------------|
| C++ compiler (MinGW-w64 or MSVC; GCC/Clang on Linux) | builds the code | `g++ --version` |
| CMake 3.16 or newer | build system | `cmake --version` |
| Git | share the code | `git --version` |
| Python 3.10 or newer (python.org installer, tick "Add to PATH" and keep tcl/tk) | Tkinter GUI | `python gui/main.py` opens the application |

The python.org Windows installer includes Tkinter. On Linux, install it with `sudo apt install python3-tk`. No `pip install` is needed for the GUI.

## 2. Get the code
```bash
git clone https://github.com/Naresh-Kumar17/Karachi-Smart-Route-Finder.git
cd Karachi-Smart-Route-Finder
```

## 3. Build and test the core
```bash
cmake -S . -B build
cmake --build build --config Release
ctest --test-dir build -C Release --output-on-failure
```
To check the datasets, run `build/route_finder --check-data data/karachi_osm/places.csv data/karachi_osm/roads.csv` on Linux/macOS, or `build\Release\route_finder.exe --check-data data\karachi_osm\places.csv data\karachi_osm\roads.csv` with MSVC on Windows.

Expected output:
```
places: <number of graph vertices>
roads:  <number of road segments>
RESULT: data format and road distances look valid
```
The GUI prefers the imported graph in `data/karachi_osm/`; if it is missing, the original demo graph is used instead.

## Optional: refresh the Geofabrik data

The GUI does not need PyOsmium. To regenerate the included Karachi CSV graph, install the optional importer dependency, download the current Pakistan extract from [Geofabrik](https://download.geofabrik.de/asia/pakistan.html), then run:

```bash
python -m pip install -r requirements-data.txt
python tools/import_geofabrik_karachi.py data/osm-source/pakistan-latest.osm.pbf
```

The importer writes to `data/karachi_osm/`. The source PBF is intentionally not tracked by Git. See `data/OSM_ATTRIBUTION.md` before redistributing OSM-derived data.

## 4. Run the GUI
```bash
python gui/main.py
```
On Windows the command may be `py gui\main.py`. The GUI starts the C++ engine automatically. Build it first using step 3. Routes use OSM-derived roads when the imported dataset is present; estimated travel time is not live traffic, and the data is not suitable for safety-critical navigation.

## 5. Common problems
| Problem | Fix |
|---------|-----|
| `cmake` not found | add the CMake `bin` folder to PATH |
| `No module named tkinter` | reinstall Python from python.org with tcl/tk ticked, or `sudo apt install python3-tk` on Linux |
| `route_finder` says it cannot open a CSV | run it from the project folder or pass the CSV paths explicitly; the GUI sets paths automatically |
| Different compiler versions give different warnings | everyone uses the same kit (MinGW or MSVC), not a mix |
| Windows line endings in CSV | the loader accepts both; keep the documented CSV header format |

## 6. Git habits
- Pull before you start, push when a small piece works.
- Do not commit `build/` folders (already in `.gitignore`).
- One feature, one commit, a message that says what changed.
- Never edit the CSV files at the same time as someone else. Tell the group first.
