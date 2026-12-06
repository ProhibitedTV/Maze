"""Two stacked labyrinth floors joined by a continuous external stair flight.

The navigation atlas is a sealed 2D graph, independent of physical placement.
Both floors occupy overlapping world footprints; only the stair corridor
connects them. Atlas coordinates remain stable for existing archive storage.
"""
import math
import random
from maze_generator import generate_maze
from pathfinding import find_neighbors

RISE=2.8
RUN=6
HEADROOM=2.2
TREADS=4


def generate_tower(width,height,seed):
    rng=random.Random(seed)
    lower,_,_=generate_maze(width,height,seed=rng.randrange(2**31))
    upper,_,_=generate_maze(width,height,seed=rng.randrange(2**31))
    offset=width+RUN+1
    atlas=[[1]*(offset+width) for _ in range(height)]
    for z in range(height):
        atlas[z][:width]=lower[z]
        atlas[z][offset:offset+width]=upper[z]
    for x in range(width-2,offset+2):
        atlas[1][x]=0
    return atlas,(1,1),(offset+width-2,height-2)


class TowerLayout:
    def __init__(self,maze):
        self.maze=maze
        self.width=(len(maze[0])-RUN-1)//2
        self.offset=self.width+RUN+1

    def floor(self,cell):
        x,z=cell
        return 0 if x<self.width-1 else 1 if x>self.offset else -1

    def world(self,cell):
        x,z=cell
        w=self.width
        floor=self.floor(cell)
        if floor==0:
            return float(x),0.,float(z)
        if floor==1:
            return float(w-1-(x-self.offset)),RISE,float(z+RUN)
        if x==w-1:
            return float(w-1),0.,1.
        if x==self.offset:
            return float(w-1),RISE,float(1+RUN)
        zz=1+x-w
        return float(w),self.height_at(zz),float(zz)

    @staticmethod
    def height_at(z):
        return RISE*max(0.,min(1.,(z-1.5)/(RUN-1)))

    def ramp(self,cell):
        return self.width<=cell[0]<self.offset and self.floor(cell)==-1

    def open_dirs(self,cell):
        x,_,z=self.world(cell)
        return {(round(self.world(n)[0]-x),round(self.world(n)[2]-z))
                for n in find_neighbors(self.maze,cell)}

    def cells(self):
        return ((x,z) for z,row in enumerate(self.maze) for x,v in enumerate(row) if not v)
