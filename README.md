# Sundial Circular Maze

Polar (circular) maze generator + BFS shortest-path solver with a Doom-style first-person raycaster and live minimap.

![Circular Maze Screenshot](circular-maze-screenshot.jpg)

*Doom-style first-person view of a 4-ring circular maze. The green line on the minimap is the live BFS shortest path to the center (Ring 0).*

## Features

- **Circular / polar grid** with arbitrary sector counts per ring
- Correct **angular-overlap** neighbor mapping between rings of different sizes
- **BFS** shortest path returning a sequence of `(ring, sector)` coordinates
- **Doom-style raycaster** (Pygame) that converts polar walls into Cartesian segments
- Live minimap that redraws the BFS path every frame

## Requirements

```bash
pip install pygame
```

## Quick Start

```bash
python doom_circular_maze.py
```

**Controls**

| Key            | Action          |
|----------------|-----------------|
| W / ↑          | Move forward    |
| S / ↓          | Move backward   |
| A / ←          | Turn left       |
| D / →          | Turn right      |

## Using the Solver Alone

```python
from circular_maze import CircularMaze

sectors = [1, 6, 12, 12]
cw_walls = [
    [False],
    [True, False, True, False, False, True],
    [False, True, False, True, False, False, True, False, True, False, False, True],
    [False, False, True, False, True, False, False, True, False, True, False, False],
]
out_walls = [
    [False],
    [True, False, True, False, True, False],
    [False, True, True, False, True, False, True, True, False, True, False, True],
]

maze = CircularMaze(sectors, cw_walls, out_walls)
path = maze.shortest_path(start=(3, 0), goal=(0, 0))
print(path)  # list of (ring, sector)
```

## Project Layout

```
mundial-circular-maze/
├── circular_maze.py          # Core polar maze + BFS solver
├── doom_circular_maze.py     # Doom-style raycaster + minimap
├── circular-maze-screenshot.jpg
└── README.md
```

## License

MIT
