"""Original tiled liminal pool architecture and seamless surface materials."""
import numpy as np

CEILING=2.35
BASIN=-.16
WATER=-.035


def wet_cells(maze):
    # Only open chamber interiors are submerged; one-cell corridors stay dry.
    h,w=len(maze),len(maze[0])
    return frozenset((x,z) for z in range(1,h-1) for x in range(1,w-1)
                     if not maze[z][x] and sum(not maze[z+dz][x+dx]
                     for dx,dz in ((1,0),(-1,0),(0,1),(0,-1)))>=3)


def tile_pixels(size=128):
    y,x=np.indices((size,size))
    rng=np.random.default_rng(9507)
    # Four ceramic tiles per repeat, with recessed grout and beveled edges.
    step=size//4
    edge=np.minimum.reduce((x%step,y%step,step-1-x%step,step-1-y%step))
    grain=rng.normal(0,1.2,(size,size))
    glaze=2*np.cos(x*2*np.pi/size)+2*np.sin(y*2*np.pi/size)
    shade=rng.uniform(-5,5,(4,4))[(y//step)%4,(x//step)%4]
    base=np.array([211,224,220])[None,None,:]+(grain+glaze+shade)[:,:,None]
    base=np.where((edge<2)[:,:,None],np.array([116,145,145])+grain[:,:,None]*2,base)
    base=np.where((edge==2)[:,:,None],base*.88,base)
    base=np.where(((x%step==3)|(y%step==3))[:,:,None],base*1.05,base)
    return np.clip(base,0,255).astype(np.uint8)


def water_pixels(size=128):
    y,x=np.indices((size,size))
    u=x/size*2*np.pi
    v=y/size*2*np.pi
    veins=np.exp(-((np.sin(3*u+2*v+.85*np.sin(2*v)))/.23)**2)
    veins2=np.exp(-((np.cos(2*u-3*v+.75*np.cos(u)))/.29)**2)
    a=(veins+veins2)*.5
    return np.clip(np.array([49,119,126])[None,None,:]+a[:,:,None]*np.array([75,95,91]),0,255).astype(np.uint8)


def reflection_matrix():
    """Reflect world coordinates about the shared horizontal water plane."""
    matrix=np.identity(4,dtype=np.float32)
    matrix[1,1]=-1.
    matrix[1,3]=2*WATER
    return matrix


def caustic_faces(maze):
    """Only the exact visible basin floor and bordering wall/riser faces.

    Full wall quads match the opaque depth pass; the shader clips at WATER.
    No dry floor, ceiling, relic or water surface is emitted.
    """
    wet=wet_cells(maze)
    for x,z in sorted(wet):
        yield tuple((x+a,BASIN,z+b) for a,b in ((-.5,-.5),(-.5,.5),(.5,.5),(.5,-.5)))
        for dx,dz in ((1,0),(-1,0),(0,1),(0,-1)):
            n=(x+dx,z+dz)
            wall=maze[n[1]][n[0]]
            if not wall and n in wet:
                continue
            top=CEILING if wall else 0.
            a=(x+dx*.5-dz*.5,z+dz*.5+dx*.5)
            b=(x+dx*.5+dz*.5,z+dz*.5-dx*.5)
            yield tuple((px,y,pz) for (px,pz),y in ((a,BASIN),(b,BASIN),(b,top),(a,top)))
