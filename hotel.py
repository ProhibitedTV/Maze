"""Original liminal hotel surfaces and non-obstructing corridor decor."""
import random
import numpy as np

CEILING=2.4
DOOR_DEPTH=.035
MAX_DOORS=1200


def door_plan(maze,seed):
    """One door on a solid side of a corridor, with bounded decoration count."""
    rng=random.Random(seed ^ 0x484f5445)
    h,w=len(maze),len(maze[0])
    candidates=[]
    for z in range(1,h-1):
        for x in range(1,w-1):
            if maze[z][x]:
                continue
            for dx,dz in ((1,0),(-1,0),(0,1),(0,-1)):
                if maze[z+dz][x+dx] and (x+z)%2==0:
                    candidates.append((x,z,dx,dz))
    rng.shuffle(candidates)
    selected=[]
    cells=set()
    for x,z,dx,dz in candidates:
        if (x,z) in cells:
            continue
        cells.add((x,z))
        selected.append((x,z,dx,dz,100+len(selected)))
        if len(selected)>=MAX_DOORS:
            break
    return tuple(selected)


def carpet_pixels(size=128):
    y,x=np.indices((size,size))
    u=x/size*2*np.pi
    v=y/size*2*np.pi
    rng=np.random.default_rng(971)
    motif=np.exp(-((np.cos(4*u)+np.cos(4*v)-1.35)/.23)**2)
    lattice=np.exp(-((np.sin(2*u+2*v)*np.sin(2*u-2*v))/.14)**2)
    grain=rng.normal(0,3,(size,size))+2*np.cos(x*2*np.pi/4)+2*np.cos(y*2*np.pi/4)
    result=np.array([84,24,33])+motif[:,:,None]*np.array([78,55,23])+lattice[:,:,None]*np.array([26,14,8])+grain[:,:,None]
    return np.clip(result,0,255).astype(np.uint8)


def wallpaper_pixels(size=128):
    y,x=np.indices((size,size))
    rng=np.random.default_rng(972)
    stripe=4*np.cos(x*2*np.pi/16)+2*np.cos(x*2*np.pi/4)+1.5*np.cos(y*2*np.pi/8)
    grain=rng.normal(0,1.2,(size,size))
    return np.clip(np.array([194,171,136])+(stripe+grain)[:,:,None],0,255).astype(np.uint8)
