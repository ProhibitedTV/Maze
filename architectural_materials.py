"""Original repeatable architectural materials and bounded wall details."""
import numpy as np


def concrete_pixels(size=256):
    y,x=np.indices((size,size))
    rng=np.random.default_rng(981)
    u=x/size*2*np.pi
    v=y/size*2*np.pi
    clouds=3*np.sin(3*u+2*v)+4*np.cos(u-2*v)+2*np.sin(7*u+5*v)
    grain=rng.normal(0,2.4,(size,size))
    pits=np.where(rng.random((size,size))<.028,-rng.uniform(8,23,(size,size)),0)
    seams=np.where((x%128<2)|(y%128<2),-18,0)
    base=np.array([175.,179.,176.])+(clouds+grain+pits+seams)[:,:,None]
    return np.clip(base,0,255).astype(np.uint8)


def tread_pixels(size=256):
    y,x=np.indices((size,size))
    rng=np.random.default_rng(982)
    grain=rng.normal(0,4.,(size,size))
    ribs=4*np.cos(y*2*np.pi/8)
    flecks=np.where(rng.random((size,size))<.05,-12,0)
    return np.clip(np.array([120.,127.,128.])+(grain+ribs+flecks)[:,:,None],0,255).astype(np.uint8)


def wall_faces(maze):
    """Expose only existing interior solid wall boundaries."""
    for z,row in enumerate(maze):
        for x,v in enumerate(row):
            if v:
                continue
            for dx,dz in ((1,0),(-1,0),(0,1),(0,-1)):
                if maze[z+dz][x+dx]:
                    yield x,z,dx,dz


def rail_spans(layout):
    """Continuous wall-side handrail spans; never cross a walking exit."""
    for cell in layout.cells():
        if not layout.ramp(cell):
            continue
        x,y,z=layout.world(cell)
        for side in (-1,1):
            if (side,0) in layout.open_dirs(cell):
                continue
            a,b=z-.5,z+.5
            yield ((x+side*.425,layout.height_at(a)+.88,a),
                   (x+side*.425,layout.height_at(b)+.88,b),side)
