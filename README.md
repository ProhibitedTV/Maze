# Maze

A recreation of the classic Windows 95 3D Maze screensaver with an autonomous corridor tour, original repository brick and sky textures, and a foundation for future visual improvements.

## Run

Requires Python 3.11 or 3.12 and an OpenGL 3.3 compatibility context (desktop graphics drivers). From the repository:

```sh
python -m pip install -r requirements.txt
python main.py
```

Space pauses/resumes; R generates another maze; Escape closes the window. Use `--fullscreen`, `--seed 95`, or `--size 41` (odd 5–201). The default explorer discovers corridors, remembers visited cells and physically backtracks from dead ends. Use `--mode direct` for the shortest route. Both turn at cell centers and start another maze after completion. `--theme twilight` uses cooler brick and floor tones, subdued sky and distance fog; the default classic palette remains unchanged. It is a standalone application, not yet a Windows .scr installer.

## Tests and native evidence

```sh
python -m unittest discover -s tests
python main.py --seed 95 --frames 120 --capture maze.png
```

Hosted CI runs topology, path, timing and camera checks, then renders real frames under Mesa/Xvfb and uploads the PNG. Software-rendered evidence is not a benchmark of GPU performance. Existing textures are preserved as supplied; original provenance/redistribution rights have not been independently established.

## The endless labyrinth

`--theme sanctuary` adds a warm amber palette, brass-and-stone threshold gates and an inlaid destination seal. Gates are seeded, spaced, and restricted to straight corridor cells; a checked 0.60 m central strip remains clear. `--theme journey` cycles Classic → Twilight → Sanctuary → Backrooms with each completed maze. The destination holds for a moment, then a smooth fade to black hides the geometry swap; manual R also fades. The fixed-step frame capture mode is only available with `--frames`, for reproducible native review. These are original geometry details, not new sourced texture assets.

### The Backrooms

`--theme backrooms` is a distinct enclosed office labyrinth, not a brick color swap. Seeded 3×3 chambers introduce loops while retaining the original connected grid and outer boundary. The original generated wallpaper and carpet tiles require no downloads. Suspended ceiling tiles, fluorescent panels and static corridor-aware light pools replace the open sky. The route uses the same collision-free cardinal tour, with fixtures above the eye-level walking volume. Lighting is vertex-colored, not physically simulated; it adds no per-frame light evaluation.
