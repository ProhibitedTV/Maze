"""Original winter landscape: continuous snow banks, granite, alpine conifers."""
import math
import random
from dataclasses import dataclass
import numpy as np
from jungle import boundary_faces,region

MAX_PINES=144
MAX_BOULDERS=160

def bank_height(x,z,seed):
    # Shared lattice corners keep the snow banks closed at every join.
    rng=random.Random((seed or 0)^(x*73856093)^(z*19349663))
    return .50+.22*(1+math.sin(x*.51+z*.31))+.32*rng.random()

def bank_corner(x,z,seed):
    return x-.5,bank_height(x,z,seed),z-.5

def bank_caps(maze,seed):
    for z,row in enumerate(maze):
        for x,solid in enumerate(row):
            if not solid:continue
            a,b,c,d=(bank_corner(i,j,seed) for i,j in ((x,z),(x+1,z),(x+1,z+1),(x,z+1)))
            yield a,b,c
            yield a,c,d

def bank_faces(maze,seed):
    for x,z,dx,dz in boundary_faces(maze):
        sx,sz=x+dx,z+dz
        if dx==1:a,b=(sx,sz),(sx,sz+1)
        elif dx==-1:a,b=(sx+1,sz+1),(sx+1,sz)
        elif dz==1:a,b=(sx+1,sz),(sx,sz)
        else:a,b=(sx,sz+1),(sx+1,sz+1)
        p,q=bank_corner(*a,seed),bank_corner(*b,seed)
        yield dx,dz,((p[0],0.,p[2]),(q[0],0.,q[2]),q,p)

@dataclass(frozen=True)
class Pine:
    x:int
    z:int
    base:float
    height:float
    radius:float
    seed:int

def plan_pines(maze,seed):
    rng=random.Random((seed or 0)^0x414c5049)
    candidates=sorted({(x+dx,z+dz) for x,z,dx,dz in boundary_faces(maze)})
    rng.shuffle(candidates)
    candidates.sort(key=lambda p:abs(p[0]-1)+abs(p[1]-1)>4)
    used=set()
    for x,z in candidates:
        if any((x+a,z+b) in used for a in range(-1,2) for b in range(-1,2)):
            continue
        used.add((x,z))
        base=min(bank_height(i,j,seed) for i,j in ((x,z),(x+1,z),(x,z+1),(x+1,z+1)))-.04
        yield Pine(x,z,base,rng.uniform(2.8,5.7),rng.uniform(.30,.43),rng.randrange(2**31))
        if len(used)>=MAX_PINES:break

def pine_mesh(tree):
    """Layered boughs, exposed green undersides and snow-tipped upper surfaces.
    Lower boughs stay inside the solid footprint; higher boughs clear the trail.
    """
    rng=random.Random(tree.seed)
    for tier in range(5):
        t=tier/5
        y=tree.base+tree.height*(.28+.13*tier)
        radius=tree.radius*(1-.70*t)
        # Spread only above walking headroom.
        if y>=1.90:radius*=1.65
        if y-.12<1.85:radius=min(radius,.45)
        rise=tree.height*.23
        phase=rng.random()*math.tau
        for i in range(9):
            a,b=phase+i*math.tau/9,phase+(i+1)*math.tau/9
            rr=radius*(.90+.10*math.cos(i*2.4+tier))
            rn=radius*(.90+.10*math.cos(((i+1)%9)*2.4+tier))
            p=(tree.x+rr*math.cos(a),y,tree.z+rr*math.sin(a))
            q=(tree.x+rn*math.cos(b),y,tree.z+rn*math.sin(b))
            tip=(tree.x,y+rise,tree.z)
            mid=(tree.x+(p[0]-tree.x)*.84,y+rise*.18,tree.z+(p[2]-tree.z)*.84)
            nextmid=(tree.x+(q[0]-tree.x)*.84,y+rise*.18,tree.z+(q[2]-tree.z)*.84)
            shade=.72+.22*math.cos(a-.7)
            yield (.22*shade,.42*shade,.34*shade),(p,q,nextmid)
            yield (.22*shade,.42*shade,.34*shade),(p,nextmid,mid)
            yield (.83*shade,.90*shade,.94*shade),(mid,nextmid,tip)

def boulders(maze,seed):
    rng=random.Random((seed or 0)^0x534e4f57)
    cells=sorted({(x+dx,z+dz) for x,z,dx,dz in boundary_faces(maze)})
    rng.shuffle(cells)
    for x,z in cells[:MAX_BOULDERS]:
        h=min(bank_height(i,j,seed) for i,j in ((x,z),(x+1,z),(x,z+1),(x+1,z+1)))
        yield x,z,h-.12,rng.uniform(.23,.42),rng.uniform(.28,.85)

def snow_pixels(size=256):
    rng=np.random.default_rng(6123)
    y,x=np.indices((size,size))
    u=x/size*math.tau;v=y/size*math.tau
    wind=6*np.sin(8*u+3*v+.45*np.sin(2*v))+3*np.cos(21*v-5*u)
    grain=rng.normal(0,1.8,(size,size))
    return np.clip(np.array([224.,231.,236.])+(wind+grain)[:,:,None],0,255).astype(np.uint8)

def granite_pixels(size=256):
    rng=np.random.default_rng(6124)
    y,x=np.indices((size,size))
    u=x/size*math.tau;v=y/size*math.tau
    veins=9*np.sin(7*u+4*v+.5*np.cos(3*v))+5*np.cos(17*v-9*u)
    grain=rng.normal(0,8.,(size,size))
    flecks=np.where(rng.random((size,size))<.04,28.,0.)
    return np.clip(np.array([117.,124.,131.])+(veins+grain+flecks)[:,:,None],0,255).astype(np.uint8)

def mountain_panorama(width=2048,height=1024):
    """Seamless original equirectangular winter sky with three distant ridges."""
    lon=(np.arange(width)/width-.5)*math.tau
    lat=(np.arange(height)/(height-1)-.5)*math.pi
    l=lat[:,None]
    up=np.clip((l+.04)/1.4,0,1)
    horizon=np.array([191.,209.,223.]);zenith=np.array([75.,126.,180.])
    pix=np.broadcast_to(horizon*(1-up[:,:,None])+zenith*up[:,:,None],(height,width,3)).copy()
    cloud=(.5+.5*np.sin(3*lon[None,:]+5*l))*(.5+.5*np.cos(7*lon[None,:]-9*l))
    cloud*=np.exp(-((l-.45)/.38)**2)
    pix=pix*(1-cloud[:,:,None]*.34)+np.array([237.,241.,244.])*cloud[:,:,None]*.34
    for layer,(base,amp,color) in enumerate(((.09,.16,(140.,165.,183.)),(.045,.24,(112.,142.,164.)),(-.02,.29,(91.,120.,145.)))):
        phase=layer*1.13
        ridge=base+amp*(.30+.47*abs(np.sin(3*lon+phase))+.23*abs(np.sin(11*lon-phase)))
        ridge+=.014*np.sin(37*lon+phase)
        cover=np.clip((ridge[None,:]-l)*height/2,0,1)
        snow=np.clip((l-ridge[None,:]+.065)/.045,0,1)
        rock=np.array(color)[None,None,:]*(1-snow[:,:,None])+np.array([224.,232.,239.])*snow[:,:,None]
        pix=pix*(1-cover[:,:,None])+rock*cover[:,:,None]
    below=np.clip((-l-.04)/.35,0,1)
    pix=pix*(1-below[:,:,None])+np.array([180.,193.,203.])*below[:,:,None]
    return np.clip(pix,0,255).astype(np.uint8)
