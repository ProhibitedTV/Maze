"""Original canyon geometry and materials; route graph stays in the sealed grid.

Each solid cell is an irregular, shared-corner rock mass. Exposed faces
have continuous stratified layers, and adjacent cap triangles meet exactly.
"""
import math
import random
import numpy as np
from jungle import boundary_faces
from liminal import open_rooms

LAYERS=(0.,.12,.30,.51,.73,.88,1.)
MAX_OUTCROPS=160

def corner_height(x,z,seed):
    # x,z are integer lattice corners (world coordinates minus 0.5).
    k=(seed or 0)^((x*73856093)^(z*19349663))
    rng=random.Random(k)
    broad=.65*math.sin(x*.34+z*.23)+.42*math.cos(z*.41-x*.19)
    return 2.1+broad+rng.uniform(.15,.65)

def corner(x,z,seed):
    return x-.5,corner_height(x,z,seed),z-.5

def rock_faces(maze,seed):
    """Yield world-space triangles with continuous UV coordinates.
    Geometry never extends outside the original solid cell footprint.
    """
    for x,z,dx,dz in boundary_faces(maze):
        sx,sz=x+dx,z+dz
        if dx==1: a,b=(sx,sz),(sx,sz+1)
        elif dx==-1: a,b=(sx+1,sz+1),(sx+1,sz)
        elif dz==1: a,b=(sx+1,sz),(sx,sz)
        else: a,b=(sx,sz+1),(sx+1,sz+1)
        ax,ah,az=corner(*a,seed)
        bx,bh,bz=corner(*b,seed)
        # Subdivide into geologic bands rather than a single featureless quad.
        for lo,hi in zip(LAYERS,LAYERS[1:]):
            p=(ax,ah*lo,az);q=(bx,bh*lo,bz)
            rr=(bx,bh*hi,bz);t=(ax,ah*hi,az)
            shade=(.74 if dx else .91)*(.78+.22*hi)
            yield shade,(p,q,rr),dx,dz
            yield shade,(p,rr,t),dx,dz

def rock_caps(maze,seed):
    for z,row in enumerate(maze):
        for x,solid in enumerate(row):
            if not solid:continue
            a,b,c,d=(corner(i,j,seed) for i,j in ((x,z),(x+1,z),(x+1,z+1),(x,z+1)))
            yield a,b,c
            yield a,c,d

def outcrops(maze,seed):
    rng=random.Random((seed or 0)^0x43414e59)
    candidates=[(x,z) for z,row in enumerate(maze) for x,solid in enumerate(row) if solid
                and 0<x<len(row)-1 and 0<z<len(maze)-1]
    rng.shuffle(candidates)
    candidates.sort(key=lambda p:abs(p[0]-1)+abs(p[1]-1)>5)
    used=set()
    for x,z in candidates:
        if any((x+a,z+b) in used for a in range(-1,2) for b in range(-1,2)):continue
        used.add((x,z))
        height=max(corner_height(i,j,seed) for i,j in ((x,z),(x+1,z),(x,z+1),(x+1,z+1)))
        yield x,z,height-.25,rng.uniform(.32,.45),rng.uniform(.75,2.4),rng.random()*math.tau
        if len(used)>=MAX_OUTCROPS:break

def sandstone_pixels(size=256):
    y,x=np.indices((size,size))
    rng=np.random.default_rng(9410)
    u=x/size*math.tau;v=y/size*math.tau
    bands=14*np.sin(8*v+.32*np.sin(3*u))+6*np.sin(23*v+.18*np.cos(5*u))
    grain=rng.normal(0,3.8,(size,size))
    cracks=np.exp(-((np.sin(5*u+.4*np.sin(3*v)))/.07)**2)*9
    return np.clip(np.array([193.,122.,76.])+(bands+grain-cracks)[:,:,None],0,255).astype(np.uint8)

def sand_pixels(size=256):
    y,x=np.indices((size,size))
    rng=np.random.default_rng(9411)
    u=x/size*math.tau;v=y/size*math.tau
    ripples=5*np.sin(9*u+4*v+.3*np.sin(2*v))+3*np.cos(2*u-3*v)
    grain=rng.normal(0,4.5,(size,size))
    p=np.array([174.,132.,88.])+(ripples+grain)[:,:,None]
    for _ in range(size*size//65):
        a,b=rng.integers(0,size,2)
        p[b,a]*=rng.uniform(.55,.9)
    return np.clip(p,0,255).astype(np.uint8)
