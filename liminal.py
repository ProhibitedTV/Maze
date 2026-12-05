"""Original liminal office architecture, seeded room carving and light layout."""
from collections import deque
import random

from pathfinding import find_neighbors

CEILING_HEIGHT = 1.68
LAMP_BOTTOM = 1.60


def open_rooms(maze, seed):
    """Carve connected 3x3 rooms into an already connected odd-grid maze.

    All rooms lie within the sealed outer boundary and include existing
    odd-grid corridors. Removing walls never disconnects the original maze.
    """
    height,width=len(maze),len(maze[0])
    if min(width,height)<5:
        return ()
    rng=random.Random(seed)
    candidates=[(x,z) for z in range(2,height-2,4) for x in range(2,width-2,4)]
    rng.shuffle(candidates)
    # Keep the entrance room as a readable architectural reveal.
    candidates.remove((2,2))
    centers=[(2,2)]+candidates[:max(0,min(48,len(candidates)//5)-1)]
    for x,z in centers:
        for dz in (-1,0,1):
            for dx in (-1,0,1):
                maze[z+dz][x+dx]=0
    return tuple(centers)


def light_plan(maze, seed):
    """Static ceiling fixtures and corridor-aware distance to their light pools."""
    rng=random.Random(seed)
    cells=[(x,z) for z,row in enumerate(maze) for x,cell in enumerate(row) if not cell]
    lamps={(x,z) for x,z in cells if (x+2*z)%5==1 and rng.random()<.8}
    lamps.add((1,1))
    distance={p:0 for p in lamps}
    queue=deque(sorted(lamps))
    while queue:
        p=queue.popleft()
        for n in find_neighbors(maze,p):
            if n not in distance:
                distance[n]=distance[p]+1
                queue.append(n)
    # A dark passage remains legible; distance never bleeds through walls.
    return frozenset(lamps),{p:max(.43,1.0-.115*distance.get(p,8)) for p in cells}


def wallpaper_pixels(size=128):
    """Original seamless repeating wallpaper tile, no external asset dependency."""
    import numpy as np
    y,x=np.indices((size,size))
    rng=np.random.default_rng(9501)
    weave=2.0*np.cos(x*2*np.pi/8)+1.8*np.cos(y*2*np.pi/16)
    stripe=3.5*np.cos(x*2*np.pi/32)
    diamond=np.maximum(0,np.cos(x*2*np.pi/32)+np.cos(y*2*np.pi/32)-1.55)*9
    noise=rng.normal(0,1.4,(size,size))
    base=np.array([211,199,155])
    return np.clip(base[None,None,:]+(weave+stripe-diamond+noise)[:,:,None],0,255).astype(np.uint8)


def carpet_pixels(size=128):
    """Original tightly woven carpet tile with muted brown fibers."""
    import numpy as np
    y,x=np.indices((size,size))
    rng=np.random.default_rng(9502)
    grain=rng.normal(0,5,(size,size))+3*((x+y)%2)
    return np.clip(np.array([112,97,67])[None,None,:]+grain[:,:,None],0,255).astype(np.uint8)
