"""Seedable, connected rectangular perfect mazes."""
import random


def generate_maze(width, height, *, seed=None):
    """Return a wall grid, start, end; dimensions must be odd and >= 3."""
    if any(type(n) is not int or n < 3 or n % 2 == 0 for n in (width, height)):
        raise ValueError("maze dimensions must be odd integers >= 3")
    rng = random.Random(seed)
    maze = [[1] * width for _ in range(height)]
    start = (1, 1)
    end = (width - 2, height - 2)
    maze[1][1] = 0
    stack = [start]
    while stack:
        x, y = stack[-1]
        choices = [(x+dx, y+dy) for dx, dy in ((0,-2),(0,2),(-2,0),(2,0))
                   if 0 < x+dx < width-1 and 0 < y+dy < height-1
                   and maze[y+dy][x+dx] == 1]
        if not choices:
            stack.pop()
            continue
        nx, ny = rng.choice(choices)
        maze[(y+ny)//2][(x+nx)//2] = maze[ny][nx] = 0
        stack.append((nx, ny))
    return maze, start, end
