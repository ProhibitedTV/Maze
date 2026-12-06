"""Seed-stable architectural zones and conservative ceiling variation."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Zone:
    floor: tuple
    wall: tuple
    fixture: tuple

ZONES={
    "backrooms":(Zone((1.,1.,1.),(1.,1.,1.),(.99,.97,.83)),Zone((.78,.90,.89),(.84,.98,.94),(.83,.96,1.)),Zone((1.,.87,.73),(1.,.91,.80),(1.,.85,.60))),
    "poolrooms":(Zone((1.,1.,1.),(1.,1.,1.),(.98,1.,.98)),Zone((.78,.94,1.),(.79,.94,1.),(.74,.92,1.)),Zone((.98,.93,.76),(1.,.97,.86),(1.,.93,.74))),
    "hotel":(Zone((1.,1.,1.),(1.,1.,1.),(1.,.87,.66)),Zone((.82,.88,1.),(.90,.95,1.),(.88,.94,1.)),Zone((1.,.92,.79),(1.,.95,.85),(1.,.78,.49))),
    "mall":(Zone((1.,1.,1.),(1.,1.,1.),(.97,1.,.98)),Zone((.88,.96,1.),(.88,.96,1.),(.82,.94,1.)),Zone((1.,.94,.84),(1.,.94,.88),(1.,.87,.67))),
    "transit":(Zone((1.,1.,1.),(1.,1.,1.),(.95,.98,.91)),Zone((.86,.96,1.),(.83,.94,1.),(.78,.91,1.)),Zone((1.,.93,.80),(1.,.92,.83),(1.,.87,.64))),
}
def zone(theme,x,z,seed):
    # Broad contiguous regions, no per-frame randomness or Python hash salt.
    k=((x//5)*73856093)^((z//5)*19349663)^((0 if seed is None else seed)*83492791)
    k=(k^(k>>13))*1274126177
    return ZONES[theme][(k^(k>>16))%3]

def tint(color,multiplier):
    return tuple(min(1.,a*b) for a,b in zip(color,multiplier))

def ceiling_heights(maze,theme,base):
    """Raise broad room cells only; maintain at least the original headroom."""
    heights={}
    for z,row in enumerate(maze):
        for x,v in enumerate(row):
            if v:
                continue
            broad=all(not maze[z+dz][x+dx] for dx,dz in ((1,0),(-1,0),(0,1),(0,-1)))
            heights[x,z]=base+({"mall":.65,"hotel":.36}.get(theme,0.) if broad else 0.)
    return heights

def ceiling_steps(heights):
    """One vertical closure at each unequal neighboring ceiling edge."""
    for (x,z),low in heights.items():
        for dx,dz in ((1,0),(-1,0),(0,1),(0,-1)):
            high=heights.get((x+dx,z+dz),low)
            if high>low:
                yield x,z,dx,dz,low,high
