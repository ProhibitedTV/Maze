"""Seeded, wall-bound storefronts and original terrazzo for a liminal mall."""
import random
import numpy as np

CEILING=3.2
MAX_SHOPS=512
PALETTES=((.58,.81,.78),(.84,.66,.68),(.65,.70,.87),(.81,.76,.59))


def storefronts(maze,seed):
    rng=random.Random(seed ^ 0x4d414c4c)
    candidates=[]
    for z in range(1,len(maze)-1):
        for x in range(1,len(maze[0])-1):
            if maze[z][x]:
                continue
            for dx,dz in ((1,0),(-1,0),(0,1),(0,-1)):
                if maze[z+dz][x+dx] and (x+z)%2==0:
                    candidates.append((x,z,dx,dz))
    rng.shuffle(candidates)
    result=[]
    used=set()
    for x,z,dx,dz in candidates:
        if (x,z) in used:
            continue
        used.add((x,z))
        result.append((x,z,dx,dz,rng.randrange(len(PALETTES)),rng.random()<.55))
        if len(result)>=MAX_SHOPS:
            break
    return tuple(result)


def terrazzo_pixels(size=128):
    y,x=np.indices((size,size))
    rng=np.random.default_rng(1995)
    base=np.broadcast_to(np.array([185.,184.,169.]),(size,size,3)).copy()
    base+=rng.normal(0,2,(size,size,1))
    for _ in range(size*size//7):
        a,b=rng.integers(0,size,2)
        color=rng.choice((.55,.73,1.12))
        base[b,a]*=color
        if rng.random()<.3:
            base[b,(a+1)%size]*=color
    edge=(x%64==0)|(y%64==0)
    base[edge]*=.68
    return np.clip(base,0,255).astype(np.uint8)
