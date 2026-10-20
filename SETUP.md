# Setup

Get the project running on your laptop. Do this in the first week, **all three members**.

## 1. Install
| Tool | Why | Check it works |
|------|-----|----------------|
| C++ compiler (MinGW-w64 or MSVC; GCC/Clang on Linux) | builds the code | `g++ --version` |
| CMake 3.16 or newer | build system | `cmake --version` |
| Git | share the code | `git --version` |
| Python 3.10 or newer (python.org installer, tick "Add to PATH" and keep tcl/tk) | the GUI, Phase 13 only | `python tools/gui_hello/hello.py` shows a window |

The python.org Windows installer includes Tkinter. On Linux, install it with `sudo apt install python3-tk`. No `pip install` is needed for the GUI.

## 2. Get the code
```bash
git clone <your-repo-url>
cd karachi-route-finder
```
No repo yet? Create one on GitHub, add the other two members, and push the project folder.

## 3. Build and test the core
```bash
cmake -S . -B build
cmake --build build
ctest --test-dir build --output-on-failure
build/data_check
```
Windows (cmd): use `build\data_check.exe`. If the compiler is MSVC, the exe is in `build\Debug\`.

Expected output:
```
places: 46
roads:  122 (street 43, main 77, expressway 2)
reachable from first place: 46 of 46
RESULT: data looks fine
```

## 4. Test the GUI toolkit (every member, once)
```bash
python tools/gui_hello/hello.py
```
A small window with a blue line must appear. If it does not, fix it now. Do not wait until Phase 13.
On Windows the command may be `py tools\gui_hello\hello.py`.

## 5. Common problems
| Problem | Fix |
|---------|-----|
| `cmake` not found | add the CMake `bin` folder to PATH |
| `No module named tkinter` | reinstall Python from python.org with tcl/tk ticked, or `sudo apt install python3-tk` on Linux |
| `data_check` says `cannot open data/places.csv` | run it from the project folder, or pass the folder: `build/data_check data` |
| Different compiler versions give different warnings | everyone uses the same kit (MinGW or MSVC), not a mix |
| Windows line endings in CSV | the loader accepts both; keep the header line exactly as in `DATA_NOTES.md` |

## 6. Git habits
- Pull before you start, push when a small piece works.
- Do not commit `build/` folders (already in `.gitignore`).
- One feature, one commit, a message that says what changed.
- Never edit the CSV files at the same time as someone else. Tell the group first.
