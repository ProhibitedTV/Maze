"""Secret world routing and original celestial architecture."""
import math
import random
import numpy as np
from pathfinding import find_neighbors

ORIGINAL_WORLDS=("classic","twilight","sanctuary","backrooms","overgrowth")
NORMAL_WORLDS=ORIGINAL_WORLDS+("poolrooms","hotel","mall","tower","transit","grandhotel","jungle","redwood","desert","alpine","swamp","bamboo","library")
SECRET_WORLD="observatory"
MONUMENT_LIMIT=24


class Journey:
    """Insert one secret detour after a completed rare-relic chapter.

    The normal rotation resumes at its next world. Manual restarts, standalone
    themes and a rare find inside the secret world cannot trigger a detour.
    """
    def __init__(self,theme,broadcast=False,secret_worlds=True):
        self.worlds=NORMAL_WORLDS if theme=="journey" else (theme,)
        self.allow_secret=theme=="journey" and broadcast and secret_worlds
        self.index=0
        self.in_secret=False
        self.return_index=None

    @property
    def current(self):
        return SECRET_WORLD if self.in_secret else self.worlds[self.index]

    def advance(self,cleared=False,rare=False,choice=None):
        if self.in_secret:
            self.in_secret=False
            self.index=self.return_index
            self.return_index=None
            return self.current
        next_index=(self.index+1)%len(self.worlds)
        # Only an ordinary completed journey chapter may select a different world.
        if (cleared and len(self.worlds)>1 and choice in self.worlds
                and choice!=self.current):
            next_index=self.worlds.index(choice)
        if self.allow_secret and cleared and rare:
            self.in_secret=True
            self.return_index=next_index
        else:
            self.index=next_index
        return self.current


def sky_pixels(width=1024,height=512):
    """Original equirectangular star field, with a subtle galactic band."""
    rng=np.random.default_rng(88095)
    y,x=np.indices((height,width))
    lat=(y/(height-1)-.5)*math.pi
    lon=x/width*math.tau
    band=np.exp(-((lat-.26*np.sin(lon*2))/.18)**2)
    clouds=(.5+.5*np.sin(lon*5+lat*8))*(.5+.5*np.cos(lon*11-lat*5))
    pix=np.zeros((height,width,3),dtype=np.float64)
    pix[:]=[8,12,27]
    pix+=band[:,:,None]*(.25+clouds[:,:,None]) * np.array([18,23,39])
    pix+=rng.uniform(0,2,(height,width,1))
    for _ in range(1800):
        sy=rng.integers(2,height-2)
        sx=rng.integers(0,width)
        intensity=rng.integers(50,215)
        pix[sy,sx]+=intensity*np.array([.90,.95,1.])
        if intensity>185:
            pix[sy,(sx+1)%width]+=intensity*.22
            pix[sy,(sx-1)%width]+=intensity*.22
            pix[sy-1,sx]+=intensity*.18
            pix[sy+1,sx]+=intensity*.18
    return np.clip(pix,0,255).astype(np.uint8)


def marble_pixels(size=128):
    y,x=np.indices((size,size))
    rng=np.random.default_rng(88096)
    u=x/size*math.tau
    v=y/size*math.tau
    vein=np.exp(-((np.sin(u*2+v+.65*np.sin(v*3)))/.14)**2)
    fine=rng.normal(0,2,(size,size))
    pixels=np.array([183,190,204])[None,None,:]+fine[:,:,None]-vein[:,:,None]*np.array([54,48,36])
    return np.clip(pixels,0,255).astype(np.uint8)


def monuments(maze,seed):
    """Root astronomical instruments in solid cells adjacent to corridors."""
    h,w=len(maze),len(maze[0])
    rng=random.Random(seed)
    cells=[]
    for z,row in enumerate(maze):
        for x,value in enumerate(row):
            if not value:
                continue
            if any(0<=x+dx<w and 0<=z+dz<h and maze[z+dz][x+dx]==0
                   for dx,dz in ((1,0),(-1,0),(0,1),(0,-1))):
                cells.append((x,z))
    rng.shuffle(cells)
    cells.sort(key=lambda p:abs(p[0]-1)+abs(p[1]-1)>2)
    result=[]
    for x,z in cells:
        if all(abs(x-a)+abs(z-b)>=4 for a,b,_ in result):
            result.append((x,z,rng.uniform(0,math.tau)))
        if len(result)>=min(MONUMENT_LIMIT,max(2,len(cells)//15)):
            break
    return tuple(result)


def armillary_rings(x,z,angle,segments=48):
    """Three tilted ring ribbons; lowest point remains above 1.4m walls."""
    center=np.array([x,2.04,z])
    for i,tilt in enumerate((.15,1.0,1.52)):
        azimuth=angle+i*math.tau/3
        u=np.array([math.cos(azimuth),0,math.sin(azimuth)])
        v=np.array([-math.sin(azimuth)*math.cos(tilt),math.sin(tilt),
                    math.cos(azimuth)*math.cos(tilt)])
        radius=.38-i*.048
        points=[]
        for j in range(segments+1):
            t=math.tau*j/segments
            direction=math.cos(t)*u+math.sin(t)*v
            for r in (radius-.018,radius):
                points.append(tuple(center+direction*r))
        yield tuple(points)
