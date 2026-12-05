"""A* over orthogonally adjacent open cells."""
import heapq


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
