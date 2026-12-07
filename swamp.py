"""Original cypress wetland with dry boardwalks and rooted trees."""
import math
import random
from dataclasses import dataclass
import numpy as np
from jungle import boundary_faces

WATER=-.24
BED=-.64
MAX_TREES=144
MAX_REEDS=520

def water_cells(maze):
    return tuple((x,z) for z,row in enumerate(maze) for x,v in enumerate(row) if v)

def boardwalk_cells(maze):
    return tuple((x,z) for z,row in enumerate(maze) for x,v in enumerate(row) if not v)

@dataclass(frozen=True)
class Cypress:
    x:int
    z:int
    height:float
    radius:float
    seed:int

def plan_trees(maze,seed):
    rng=random.Random((seed or 0)^0x43595052)
    cells=sorted({(x+dx,z+dz) for x,z,dx,dz in boundary_faces(maze)})
    rng.shuffle(cells)
    cells.sort(key=lambda p:abs(p[0]-1)+abs(p[1]-1)>4)
    used=set()
    for x,z in cells:
        if any((x+a,z+b) in used for a in range(-1,2) for b in range(-1,2)):continue
        used.add((x,z))
        yield Cypress(x,z,rng.uniform(3.2,6.5),rng.uniform(.14,.24),rng.randrange(2**31))
        if len(used)>=MAX_TREES:break

def root_mesh(tree):
    for i in range(7):
        a=i*math.tau/7
        ux,uz=math.cos(a),math.sin(a)
        vx,vz=-uz,ux
        p=(tree.x+ux*.43,WATER-.15,tree.z+uz*.43)
        q=(tree.x+ux*.17,.68,tree.z+uz*.17)
        l=(tree.x+ux*.23+vx*.08,WATER-.10,tree.z+uz*.23+vz*.08)
        rr=(tree.x+ux*.23-vx*.08,WATER-.10,tree.z+uz*.23-vz*.08)
        yield (.30,.25,.16),(p,l,q)
        yield (.22,.20,.14),(p,q,rr)

def crown_mesh(tree):
    rng=random.Random(tree.seed)
    for i in range(24):
        a=i*2.399963
        ux,uz=math.cos(a),math.sin(a)
        vx,vz=-uz,ux
        y=tree.height*rng.uniform(.76,.98)
        length=rng.uniform(.55,1.18)
        w=rng.uniform(.14,.30)
        def p(t,side,h):return tree.x+ux*t+vx*side,max(1.90,y+h),tree.z+uz*t+vz*side
        a0=p(.05,0,0);a1=p(length,0,-.20);m=p(length*.48,w,.08);n=p(length*.48,-w,.03)
        c=rng.uniform(.28,.44)
        yield (c*.56,c,c*.47),(a0,m,a1)
        yield (c*.42,c*.80,c*.36),(a0,a1,n)
        for j in range(3):
            t=length*(.35+.20*j)
            drop=rng.uniform(.35,.85)
            l=p(t,-.035,-.07);rr=p(t,.035,-.07)
            tip=p(t+.04,0,-drop)
            yield (.39,.46,.34),(l,rr,tip)

def reed_mesh(maze,seed):
    rng=random.Random((seed or 0)^0x52454544)
    faces=list(boundary_faces(maze));rng.shuffle(faces)
    faces.sort(key=lambda p:abs(p[0]-1)+abs(p[1]-1)>4)
    for x,z,dx,dz in faces[:MAX_REEDS]:
        for j in range(6):
            u=rng.uniform(-.40,.40)
            d=rng.uniform(.59,.77)
            h=rng.uniform(.12,.63)
            bend=rng.uniform(-.10,.10)
            def p(side,y):return x+dx*d-dz*side,y,z+dz*d+dx*side
            c=rng.uniform(.24,.43)
            yield (c*.76,c,c*.41),(p(u-.022,WATER-.07),p(u+.022,WATER-.07),p(max(-.48,min(.48,u+bend)),h))

def wood_pixels(size=256):
    rng=np.random.default_rng(8281)
    y,x=np.indices((size,size))
    u=x/size*math.tau;v=y/size*math.tau
    groove=6*np.sin(31*u+.44*np.sin(3*v))+4*np.sin(57*u+v)
    grain=rng.normal(0,3,(size,size))
    # Five board seams over exactly one repeat.
    step=y*5%size
    seam=np.minimum(step,size-1-step)
    p=np.array([116.,99.,73.])+(groove+grain)[:,:,None]
    p=np.where((seam<8)[:,:,None],p*.48,p)
    return np.clip(p,0,255).astype(np.uint8)

def swamp_ripples(size=128):
    y,x=np.indices((size,size))
    u=x/size*math.tau;v=y/size*math.tau
    wave=.5+.25*np.sin(3*u+2*v)+.25*np.cos(2*u-4*v+.4*np.sin(u))
    return np.clip(np.array([30.,52.,37.])+wave[:,:,None]*np.array([38.,51.,31.]),0,255).astype(np.uint8)
