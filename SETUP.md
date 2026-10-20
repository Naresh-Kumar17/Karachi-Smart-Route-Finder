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
cmake --build build --config Debug
ctest --test-dir build -C Debug --output-on-failure
```
To check the draft data, run `build/route_finder --check-data` on Linux/macOS, or `build\Debug\route_finder.exe --check-data` with MSVC on Windows.

Expected output:
```
places: 46
roads:  122
RESULT: data looks fine (verification status is listed in data/DATA_NOTES.md)
```
These counts are from the current draft data and can change if the CSV files are updated.

## 4. Run the GUI
```bash
python gui/main.py
```
On Windows the command may be `py gui\main.py`. The GUI starts the C++ engine automatically. Build it first using step 3. The map data is still draft, so do not use route results for real navigation.

## 5. Common problems
| Problem | Fix |
|---------|-----|
| `cmake` not found | add the CMake `bin` folder to PATH |
| `No module named tkinter` | reinstall Python from python.org with tcl/tk ticked, or `sudo apt install python3-tk` on Linux |
| `route_finder` says `cannot open data/places.csv` | run it from the project folder; the GUI sets this directory automatically |
| Different compiler versions give different warnings | everyone uses the same kit (MinGW or MSVC), not a mix |
| Windows line endings in CSV | the loader accepts both; keep the header line exactly as in `DATA_NOTES.md` |

## 6. Git habits
- Pull before you start, push when a small piece works.
- Do not commit `build/` folders (already in `.gitignore`).
- One feature, one commit, a message that says what changed.
- Never edit the CSV files at the same time as someone else. Tell the group first.
