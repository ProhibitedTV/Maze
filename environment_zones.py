"""Seed-stable architectural zones and conservative ceiling variation."""
from dataclasses import dataclass
import numpy as np

@dataclass(frozen=True)
class Zone:
    floor: tuple
    wall: tuple
    fixture: tuple

ZONES={
    "backrooms":(Zone((.96,.91,.85),(1.,.96,.89),(1.,.94,.77)),Zone((.78,.90,.89),(.84,.98,.94),(.83,.96,1.)),Zone((1.,.87,.73),(1.,.91,.80),(1.,.85,.60))),
    "poolrooms":(Zone((.91,.98,1.),(.93,.99,1.),(.88,1.,.99)),Zone((.78,.94,1.),(.79,.94,1.),(.74,.92,1.)),Zone((.98,.93,.76),(1.,.97,.86),(1.,.93,.74))),
    "hotel":(Zone((1.,.96,.85),(1.,.96,.89),(1.,.87,.66)),Zone((.82,.88,1.),(.90,.95,1.),(.88,.94,1.)),Zone((1.,.92,.79),(1.,.95,.85),(1.,.78,.49))),
    "mall":(Zone((.94,.98,1.),(.93,.98,1.),(.91,1.,.98)),Zone((.88,.96,1.),(.88,.96,1.),(.82,.94,1.)),Zone((1.,.94,.84),(1.,.94,.88),(1.,.87,.67))),
    "transit":(Zone((.93,.98,1.),(.91,.97,1.),(.88,.96,1.)),Zone((.86,.96,1.),(.83,.94,1.),(.78,.91,1.)),Zone((1.,.93,.80),(1.,.92,.83),(1.,.87,.64))),
}
def zone_index(x,z,seed):
    # Broad contiguous regions, no per-frame randomness or Python hash salt.
    k=((x//5)*73856093)^((z//5)*19349663)^((0 if seed is None else seed)*83492791)
    k=(k^(k>>13))*1274126177
    return (k^(k>>16))%3

def zone(theme,x,z,seed):
    return ZONES[theme][zone_index(x,z,seed)]

def tint(color,multiplier):
    return tuple(min(1.,a*b) for a,b in zip(color,multiplier))

def ceiling_heights(maze,theme,base):
    """Raise broad room cells only; maintain at least the original headroom."""
    heights={}
    for z,row in enumerate(maze):
        for x,v in enumerate(row):
            if v:
                continue
            broad=sum(not maze[z+dz][x+dx] for dx,dz in ((1,0),(-1,0),(0,1),(0,-1))) >= (3 if theme=='hotel' else 4)
            heights[x,z]=base+({"mall":.65,"hotel":.36}.get(theme,0.) if broad else 0.)
    return heights

def ceiling_steps(heights):
    """One vertical closure at each unequal neighboring ceiling edge."""
    for (x,z),low in heights.items():
        for dx,dz in ((1,0),(-1,0),(0,1),(0,-1)):
            high=heights.get((x+dx,z+dz),low)
            if high>low:
                yield x,z,dx,dz,low,high


def textile_variant(pixels,kind):
    """Original geometric woven runner or embossed wall covering."""
    h,w,_=pixels.shape
    y,x=np.indices((h,w),dtype=float)
    u=x/w*2*np.pi; v=y/h*2*np.pi
    if kind=="carpet":
        motif=np.exp(-((np.cos(3*u)+np.cos(3*v)-1.28)/.22)**2)
        border=np.exp(-((np.sin(3*u)*np.sin(3*v))/.19)**2)
        offset=motif[:,:,None]*np.array([24.,19.,12.])+border[:,:,None]*np.array([12.,9.,6.])
    elif kind=="wallpaper":
        motif=np.exp(-((np.cos(4*u+2*v)+np.cos(4*u-2*v)-1.38)/.24)**2)
        offset=motif[:,:,None]*np.array([12.,15.,13.])+np.cos(4*u)[:,:,None]*np.array([5.,7.,6.])
    else:
        raise ValueError("unsupported textile")
    return np.clip(pixels.astype(float)+offset,0,255).astype(np.uint8)
