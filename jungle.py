"""Original natural trail scenery, deterministic and bounded.

Solid cells remain non-navigable. Leaf meshes stay within the outer 0.14 m
of open cells, or above the trail at >= 1.85 m. No physics or alpha overdraw.
"""
from dataclasses import dataclass
import math
import random
import numpy as np
from liminal import open_rooms

MAX_FERNS=680
MAX_TREES=160
LEAF_MARGIN=.14
CANOPY_BOTTOM=1.85
DIRS=((1,0),(-1,0),(0,1),(0,-1))

def carve_glades(maze,seed):
    return open_rooms(maze,seed)

def boundary_faces(maze):
    for z,row in enumerate(maze):
        for x,wall in enumerate(row):
            if not wall:
                for dx,dz in DIRS:
                    if maze[z+dz][x+dx]:
                        yield x,z,dx,dz

def region(x,z,seed):
    k=((x//6)*73856093)^((z//6)*19349663)^((seed or 0)*83492791)
    return ((k^(k>>13))*1274126177)%3

def edge_height(x,z,dx,dz,seed):
    rng=random.Random((seed or 0)^((x*59359+z*4871+dx*1619+dz*3583)))
    return rng.uniform(1.25,1.85)+(.14 if region(x,z,seed)==1 else 0.)

@dataclass(frozen=True)
class Fern:
    x:int
    z:int
    dx:int
    dz:int
    seed:int

@dataclass(frozen=True)
class Tree:
    x:int
    z:int
    height:float
    radius:float
    seed:int

def plan_plants(maze,seed):
    rng=random.Random((seed or 0)^0x4a554e47)
    faces=list(boundary_faces(maze))
    rng.shuffle(faces)
    # A readable entrance; distribute remaining detail across the whole maze.
    faces.sort(key=lambda p:abs(p[0]-1)+abs(p[1]-1)>3)
    ferns=tuple(Fern(*p,rng.randrange(2**31)) for p in faces[:MAX_FERNS])
    candidates=sorted({(x+dx,z+dz) for x,z,dx,dz in faces
                       if 0<x+dx<len(maze[0])-1 and 0<z+dz<len(maze)-1})
    rng.shuffle(candidates)
    candidates.sort(key=lambda p:abs(p[0]-1)+abs(p[1]-1)>4)
    chosen=set()
    trees=[]
    for x,z in candidates:
        if any((x+a,z+b) in chosen for a in range(-1,2) for b in range(-1,2)):
            continue
        chosen.add((x,z))
        trees.append(Tree(x,z,rng.uniform(2.65,4.1),rng.uniform(.12,.23),rng.randrange(2**31)))
        if len(trees)>=MAX_TREES:
            break
    return ferns,tuple(trees)

def fern_mesh(fern):
    rng=random.Random(fern.seed)
    # Curved fronds with separate folded leaflets, all clipped to wall margins.
    def p(u,y,depth):
        u=max(-.48,min(.48,u))
        depth=max(-.12,min(LEAF_MARGIN,depth))
        return (fern.x+fern.dx*(.5-depth)-fern.dz*u,y,
                fern.z+fern.dz*(.5-depth)+fern.dx*u)
    for j in range(6):
        root=rng.uniform(-.22,.22)
        bend=rng.choice((-1,1))*rng.uniform(.18,.38)
        length=rng.uniform(.36,.92)
        base=rng.uniform(.04,.38)
        green=rng.uniform(.28,.56)
        def stem(t):
            return root+bend*t,base+length*(t-.34*t*t),.035+.08*math.sin(math.pi*t)
        for i in range(1,6):
            t=i/6
            u,y,d=stem(t)
            u1,y1,d1=stem(t+.12)
            for side in (-1,1):
                spread=(1-t)*.13+.022
                a=p(u,y,d); b=p(u1,y1,d1)
                tip=p(u+side*spread,y+.045,d-.035)
                ridge=p(u+side*spread*.47,y+.035,d+.035)
                yield (green*.53,green,green*.34),(a,ridge,tip)
                yield (green*.40,green*.78,green*.29),(ridge,b,tip)

def canopy_mesh(tree):
    rng=random.Random(tree.seed)
    # Layered broad tropical leaves rather than a single polygonal crown.
    for j in range(24):
        az=j*2.399963+rng.uniform(-.23,.23)
        ux,uz=math.cos(az),math.sin(az)
        vx,vz=-uz,ux
        length=rng.uniform(.58,1.26)
        width=rng.uniform(.13,.29)
        y=tree.height-rng.uniform(.05,.48)
        def p(t,w,drop):
            return (tree.x+ux*length*t+vx*w,max(CANOPY_BOTTOM,y-drop),tree.z+uz*length*t+vz*w)
        green=rng.uniform(.30,.55)
        root=p(.06,0,0); tip=p(1,0,.48)
        middle=p(.5,0,-.10)
        left=p(.47,width,.05); right=p(.47,-width,.05)
        for color,tri in (((green*.49,green,green*.35),(root,left,middle)),
                          ((green*.36,green*.72,green*.26),(root,middle,right)),
                          ((green*.56,green,green*.40),(middle,left,tip)),
                          ((green*.42,green*.84,green*.30),(middle,tip,right))):
            yield color,tri

def trail_pixels(size=256):
    rng=np.random.default_rng(7311)
    y,x=np.indices((size,size))
    u=x/size*math.tau; v=y/size*math.tau
    grain=rng.normal(0,5,(size,size))
    mud=8*np.sin(3*u+2*v)+5*np.cos(5*v-u)+3*np.sin(13*u+9*v)
    pixels=np.array([117.,87.,55.])+(grain+mud)[:,:,None]
    for _ in range(size*size//85):
        cx,cy=rng.integers(0,size,2)
        a,b=rng.integers(1,5),rng.integers(2,8)
        color=np.array(rng.choice([[74,70,35],[138,103,43],[93,65,35],[153,117,63]]))
        for dy in range(-b,b+1):
            for dx in range(-a,a+1):
                if (dx/a)**2+(dy/b)**2<=1:
                    pixels[(cy+dy)%size,(cx+dx+dy//3)%size]=color
    return np.clip(pixels,0,255).astype(np.uint8)

def foliage_pixels(size=256):
    rng=np.random.default_rng(7312)
    y,x=np.indices((size,size))
    pixels=np.broadcast_to([25.,55.,28.],(size,size,3)).copy()
    pixels+=rng.normal(0,3,(size,size,1))
    # Overlapping tapered leaf silhouettes with distinct central veins.
    for _ in range(170):
        cx,cy=rng.integers(0,size,2)
        angle=rng.uniform(0,math.tau)
        a,b=rng.uniform(8,26),rng.uniform(3,10)
        dx=(x-cx+size/2)%size-size/2
        dy=(y-cy+size/2)%size-size/2
        u=dx*math.cos(angle)+dy*math.sin(angle)
        v=-dx*math.sin(angle)+dy*math.cos(angle)
        mask=(abs(u)/a+(.92*v/b)**2)<1
        shade=rng.uniform(.75,1.25)
        color=np.array([53.,103.,43.])*shade
        pixels[mask]=color+(np.abs(v[mask])/b*5)[:,None]
        pixels[mask&(abs(v)<.65)]=color*1.28
    return np.clip(pixels,0,255).astype(np.uint8)

def bark_pixels(size=256):
    rng=np.random.default_rng(7313)
    y,x=np.indices((size,size))
    u=x/size*math.tau
    v=y/size*math.tau
    ridges=9*np.sin(18*u+.6*np.sin(3*v))+5*np.sin(37*u+v)
    grain=rng.normal(0,3,(size,size))
    return np.clip(np.array([91.,70.,47.])+(ridges+grain)[:,:,None],0,255).astype(np.uint8)
