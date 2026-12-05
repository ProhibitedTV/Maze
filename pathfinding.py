"""A* over orthogonally adjacent open cells."""
import heapq
import random


def heuristic(a, b):
    return abs(b[0]-a[0])+abs(b[1]-a[1])


def walkable(maze, point):
    x, y = point
    return 0 <= y < len(maze) and 0 <= x < len(maze[y]) and maze[y][x] == 0


def find_neighbors(maze, current):
    x, y = current
    return [(x+dx,y+dy) for dx,dy in ((0,1),(1,0),(0,-1),(-1,0))
            if walkable(maze,(x+dx,y+dy))]


def find_path(start, end, maze):
    if not walkable(maze,start) or not walkable(maze,end):
        return []
    frontier = [(heuristic(start,end),0,start)]
    previous = {start:None}
    cost = {start:0}
    while frontier:
        _, distance, current = heapq.heappop(frontier)
        if distance != cost[current]:
            continue
        if current == end:
            path = []
            while current is not None:
                path.append(current)
                current = previous[current]
            return path[::-1]
        for neighbor in find_neighbors(maze,current):
            candidate = distance+1
            if candidate < cost.get(neighbor,float("inf")):
                cost[neighbor] = candidate
                previous[neighbor] = current
                heapq.heappush(frontier,(candidate+heuristic(neighbor,end),candidate,neighbor))
    return []


def explore_path(start, end, maze, *, seed=None):
    """Depth-first exploration with physical backtracking, not shortest-path knowledge.

    Only adjacent open cells are consulted at a junction. Every new cell is
    marked visited, and exhausted branches are retraced one step at a time.
    A finite connected maze reaches the destination within 2*(V-1) moves.
    """
    if not walkable(maze,start) or not walkable(maze,end):
        return []
    rng=random.Random(seed)
    stack=[start]
    route=[start]
    seen={start}
    while stack:
        current=stack[-1]
        if current==end:
            return route
        options=[p for p in find_neighbors(maze,current) if p not in seen]
        if options:
            next_cell=rng.choice(options)
            seen.add(next_cell)
            stack.append(next_cell)
            route.append(next_cell)
        else:
            stack.pop()
            if stack:
                route.append(stack[-1])
    return []
