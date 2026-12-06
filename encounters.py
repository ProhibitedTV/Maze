"""Seeded, non-blocking encounters restricted to verified straight sightlines."""
from dataclasses import dataclass
import math
import random


@dataclass(frozen=True)
class Wanderer:
    start: int
    target: tuple
    direction: tuple

    def pose(self,tour):
        distance=tour.index+tour.progress-self.start
        if not .12<distance<1.65:
            return None
        dx,dz=self.direction
        if math.sin(tour.yaw)*dx-math.cos(tour.yaw)*dz<.995:
            return None
        # Figure appears well ahead and dissolves before the explorer arrives.
        alpha=min(1.,(distance-.12)/.24,(1.65-distance)/.48)
        return self.target,self.direction,max(0.,alpha)*.95


def plan_wanderer(path,seed):
    """At most one encounter in one third of seeded mazes with a suitable corridor.

    Targets are on the actual route, never behind a wall, and have not been
    reached earlier in the same expedition. No changes to topology or movement.
    """
    rng=random.Random(seed ^ 0x57414e44)
    if rng.randrange(3)!=0:
        return None
    candidates=[]
    visited=set()
    for i in range(len(path)-3):
        visited.add(path[i])
        if i<1 or i+3>=len(path)-1:
            continue
        x,z=path[i]
        dx,dz=path[i+1][0]-x,path[i+1][1]-z
        if abs(dx)+abs(dz)!=1:
            continue
        if all(path[i+k]==(x+dx*k,z+dz*k) for k in (1,2,3)) and path[i+3] not in visited:
            candidates.append(Wanderer(i,path[i+3],(dx,dz)))
    if not candidates:
        return None
    # Bias toward earlier encounters without forcing one near the entrance.
    return rng.choice(candidates[:min(len(candidates),6)])
