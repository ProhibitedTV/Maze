"""Seeded ruined garden geometry. All foliage stays in wall margins or above headroom."""
from dataclasses import dataclass
import math
import random
import numpy as np

@dataclass(frozen=True)
class Vine:
    cell: tuple
    normal: tuple
    offset: float
    height: float
    seed: int


def plan_vines(maze, seed):
    rng=random.Random(seed)
    candidates=[]
    for z,row in enumerate(maze):
        for x,wall in enumerate(row):
            if wall:
                continue
            for dx,dz in ((1,0),(-1,0),(0,1),(0,-1)):
                if maze[z+dz][x+dx]:
                    candidates.append(Vine((x,z),(dx,dz),rng.uniform(-.23,.23),
                                           rng.uniform(.65,1.36),rng.randrange(2**31)))
    rng.shuffle(candidates)
    # The entrance has immediate visible foliage; cap static mesh complexity.
    candidates.sort(key=lambda v: abs(v.cell[0]-1)+abs(v.cell[1]-1)>1)
    return tuple(candidates[:min(320,max(4,len(candidates)//3))])


def vine_mesh(vine):
    """Yield colored triangles, including stems and pointed leaves.
    Inward extent is at most .14 from a wall face; centerline stays clear.
    """
    rng=random.Random(vine.seed)
    x,z=vine.cell
    dx,dz=vine.normal
    def p(u,y,depth):
        return (x+dx*(.5-depth)-dz*u,y,z+dz*(.5-depth)+dx*u)
    for i in range(10):
        y=vine.height*i/10+.03
        next_y=vine.height*(i+1)/10+.03
        u=vine.offset+.025*math.sin(i*1.4)
        v=vine.offset+.025*math.sin((i+1)*1.4)
        a,b,c,d=p(u-.008,y,.024),p(u+.008,y,.024),p(v+.008,next_y,.024),p(v-.008,next_y,.024)
        yield (.21,.26,.105),(a,b,c)
        yield (.21,.26,.105),(a,c,d)
        for sign in (-1,1):
            length=rng.uniform(.065,.12)
            tip=max(-.46,min(.46,u+sign*length))
            center=p((u+tip)/2,y+.04,.095)
            root=p(u,y+.025,.035)
            edge1=p((u+tip)/2,y+.085,.055)
            edge2=p((u+tip)/2,y-.015,.055)
            point=p(tip,y+.08,.045)
            green=rng.uniform(.28,.49)
            color=(green*.65,green,green*.36)
            for tri in ((root,edge1,center),(edge1,point,center),(point,edge2,center),(edge2,root,center)):
                yield color,tri


def stone_pixels(size=128):
    """Original mossy masonry tile: offset stone blocks, mortar and mottled growth."""
    y,x=np.indices((size,size))
    rng=np.random.default_rng(7403)
    row=y//32
    u=(x+(row%2)*32)%64
    v=y%32
    mortar=(u<2)|(v<2)
    grain=rng.normal(0,5,(size,size))
    moss=np.clip(.5+.36*np.sin(x*2*np.pi/size*3)+.28*np.cos(y*2*np.pi/size*2),0,1)
    stone=np.array([133,138,116])[None,None,:]+grain[:,:,None]
    moss_color=np.array([59,82,45])[None,None,:]+grain[:,:,None]*.5
    pixels=stone*(1-moss[:,:,None]*.65)+moss_color*moss[:,:,None]*.65
    pixels[mortar]=[65,72,57]
    return np.clip(pixels,0,255).astype(np.uint8)


def ground_pixels(size=128):
    y,x=np.indices((size,size))
    rng=np.random.default_rng(7404)
    noise=rng.normal(0,6,(size,size))
    patch=10*np.sin(x*2*np.pi/size*2)*np.cos(y*2*np.pi/size*3)
    return np.clip(np.array([90,102,66])[None,None,:]+(noise+patch)[:,:,None],0,255).astype(np.uint8)


def courtyard_trees(maze,seed):
    """Trunks are rooted in existing wall cells; canopy clears the 1.4m walls."""
    rng=random.Random(seed)
    height,width=len(maze),len(maze[0])
    cells=[(x,z) for z in range(1,height-1) for x in range(1,width-1)
           if maze[z][x] and sum(not maze[z+dz][x+dx] for dx,dz in ((1,0),(-1,0),(0,1),(0,-1)))>=2]
    rng.shuffle(cells)
    cells.sort(key=lambda p: abs(p[0]-1)+abs(p[1]-1)>3)
    result=[]
    for x,z in cells:
        if all(abs(x-a)+abs(z-b)>=5 for a,b,_ in result):
            result.append((x,z,rng.uniform(2.2,3.1)))
        if len(result)>=min(40,max(2,len(cells)//20)):
            break
    return tuple(result)
