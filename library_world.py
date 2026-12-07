"""Original endless library: wall-recessed bookcases, warm wood and reading bays."""
import math
import random
import numpy as np
from jungle import boundary_faces,region

CEILING=2.65
TALL_CEILING=3.45
MAX_DETAIL=420
SHELF_LEVELS=(.19,.61,1.03,1.45,1.87,2.29)
COLORS=((.36,.13,.10),(.19,.29,.20),(.19,.23,.33),(.49,.35,.17),(.36,.27,.23),(.25,.20,.29))

def ceiling_plan(maze):
    return {(x,z):TALL_CEILING if sum(not maze[z+dz][x+dx] for dx,dz in ((1,0),(-1,0),(0,1),(0,-1)))>=3 else CEILING
            for z,row in enumerate(maze) for x,v in enumerate(row) if not v}

def case_kind(x,z,dx,dz,seed):
    rng=random.Random((seed or 0)^((x*73856093+z*19349663+dx*1619+dz*3583)))
    return rng.randrange(8)

def detailed_faces(maze,seed):
    rng=random.Random((seed or 0)^0x4c494252)
    faces=list(boundary_faces(maze))
    rng.shuffle(faces)
    faces.sort(key=lambda p:abs(p[0]-1)+abs(p[1]-1)>4)
    return tuple(faces[:MAX_DETAIL])

def books(x,z,dx,dz,seed):
    rng=random.Random((seed or 0)^((x*73856093+z*19349663+dx*1619+dz*3583)))
    for y in SHELF_LEVELS[:-1]:
        u=-.40
        while u<.36:
            w=min(.40-u,rng.uniform(.034,.095))
            h=rng.uniform(.22,.35)
            yield u+w/2,y+h/2,w-.005,h,rng.choice(COLORS)
            u+=w+.008

def parquet_pixels(size=256):
    rng=np.random.default_rng(6821)
    y,x=np.indices((size,size))
    u=x/size*math.tau;v=y/size*math.tau
    row=(y*8//size)
    seam=np.minimum(y*8%size,size-1-y*8%size)
    joint=(x*3+row*(size//2))%size
    grain=7*np.sin(21*v+.6*np.sin(3*u))+4*np.cos(43*v+u)+rng.normal(0,2.4,(size,size))
    tone=rng.uniform(-9,9,8)[row]
    p=np.array([130.,91.,58.])+(grain+tone)[:,:,None]
    p=np.where(((seam<5)|(joint<5))[:,:,None],p*.62,p)
    return np.clip(p,0,255).astype(np.uint8)

def case_pixels(size=256):
    """Four authored colorways of packed books with shelf rails and spine bands."""
    rng=np.random.default_rng(6822)
    p=np.empty((size,size,3),dtype=float)
    p[:]=[43,30,22]
    for row in range(5):
        y0=round(row*size/5)
        y1=round((row+1)*size/5)
        x=3
        while x<size-4:
            w=int(rng.integers(7,20));w=min(w,size-4-x)
            h=int(rng.integers(max(6,y1-y0-18),max(7,y1-y0-5)))
            base=np.array(COLORS[int(rng.integers(0,len(COLORS)))])*255
            p[y0+4:y0+4+h,x:x+w-1]=base
            p[y0+4:y0+4+h,x:x+1]=base*.68
            if w>=9:
                for off in (7,h-4):
                    if 1<off<h:p[y0+4+off:y0+5+off,x+2:x+w-2]=[152,118,65]
            x+=w+1
        p[y0:y0+4]=[104,66,36]
    p[:,:3]=[93,57,31];p[:,-3:]=[93,57,31]
    p+=rng.normal(0,1.8,p.shape[:2])[:,:,None]
    return np.clip(p,0,255).astype(np.uint8)
