"""Seeded redwood woodland: tall trunks, fern understory, needle litter."""
import math
import random
from dataclasses import dataclass
import numpy as np
from jungle import boundary_faces,fern_mesh,Fern,region
from liminal import open_rooms

MAX_REDWOODS=180
MAX_FERNS=420
CANOPY_BOTTOM=3.2

@dataclass(frozen=True)
class Redwood:
    x:int
    z:int
    height:float
    radius:float
    seed:int

def plan_forest(maze,seed):
    rng=random.Random((seed or 0)^0x52454457)
    faces=list(boundary_faces(maze))
    rng.shuffle(faces)
    faces.sort(key=lambda p:abs(p[0]-1)+abs(p[1]-1)>4)
    ferns=tuple(Fern(*p,rng.randrange(2**31)) for p in faces[:MAX_FERNS])
    candidates=sorted({(x+dx,z+dz) for x,z,dx,dz in faces})
    rng.shuffle(candidates)
    candidates.sort(key=lambda p:abs(p[0]-1)+abs(p[1]-1)>4)
    trees=[]
    used=set()
    for x,z in candidates:
        if any((x+dx,z+dz) in used for dx in range(-1,2) for dz in range(-1,2)):
            continue
        used.add((x,z))
        trees.append(Redwood(x,z,rng.uniform(5.2,9.8),rng.uniform(.24,.40),rng.randrange(2**31)))
        if len(trees)>=MAX_REDWOODS:break
    return ferns,tuple(trees)

def brush_height(x,z,seed):
    return .55+.5*random.Random((seed or 0)^(x*73856093+z*19349663)).random()

def crown_mesh(tree):
    rng=random.Random(tree.seed)
    # Irregular horizontal sprays of needles high above the trail.
    for i in range(22):
        a=i*2.399963
        ux,uz=math.cos(a),math.sin(a)
        vx,vz=-uz,ux
        t=i/22
        y=tree.height*(.58+.40*t)
        length=(1.3-.7*t)*rng.uniform(.75,1.25)
        width=.24*rng.uniform(.8,1.3)
        def p(d,w,h):return (tree.x+ux*d+vx*w,max(CANOPY_BOTTOM,y+h),tree.z+uz*d+vz*w)
        c=rng.uniform(.23,.43)
        for j in range(5):
            start=length*j/5
            end=length*(j+1)/5
            spread=width*(1-.7*j/5)
            a0=p(start,0,0);a1=p(end,0,-.15*j/5)
            l=p((start+end)/2,spread,-.07);rr=p((start+end)/2,-spread,-.09)
            yield (c*.62,c,c*.56),(a0,l,a1)
            yield (c*.47,c*.78,c*.44),(a0,a1,rr)

def forest_floor_pixels(size=256):
    rng=np.random.default_rng(5712)
    y,x=np.indices((size,size))
    u=x/size*math.tau;v=y/size*math.tau
    soil=7*np.sin(3*u+2*v)+5*np.cos(7*u-v)+rng.normal(0,4,(size,size))
    p=np.array([107.,76.,48.])+soil[:,:,None]
    for _ in range(size*size//22):
        a,b=rng.integers(0,size,2)
        dx,dy=rng.choice((-1,0,1),2)
        color=np.array([142.,102.,62.])*rng.uniform(.65,1.2)
        for k in range(rng.integers(2,8)):
            p[(b+dy*k)%size,(a+dx*k)%size]=color
    return np.clip(p,0,255).astype(np.uint8)

def redwood_bark_pixels(size=256):
    rng=np.random.default_rng(5713)
    y,x=np.indices((size,size))
    u=x/size*math.tau;v=y/size*math.tau
    a=np.sin(13*u+.4*np.sin(2*v))+ .4*np.sin(31*u+v)
    ridges=18*a-19*np.maximum(0,-a)**2+rng.normal(0,3,(size,size))
    return np.clip(np.array([133.,78.,48.])+ridges[:,:,None],0,255).astype(np.uint8)
