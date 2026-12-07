"""Original dense bamboo grove with deterministic jointed culms and leaf sprays."""
import math
import random
from dataclasses import dataclass
import numpy as np
from jungle import boundary_faces,region

MAX_CLUMPS=420
MAX_CULMS=1680
MAX_LEAF_SPRAYS=840
@dataclass(frozen=True)
class Culm:
    x:float
    z:float
    height:float
    radius:float
    lean_x:float
    lean_z:float
    seed:int

def plan_culms(maze,seed):
    rng=random.Random((seed or 0)^0x42414d42)
    cells=sorted({(x+dx,z+dz) for x,z,dx,dz in boundary_faces(maze)})
    rng.shuffle(cells)
    cells.sort(key=lambda p:abs(p[0]-1)+abs(p[1]-1)>4)
    for x,z in cells[:MAX_CLUMPS]:
        for a,b in ((-.23,-.21),(.22,-.20),(-.20,.22),(.21,.23)):
            yield Culm(x+a+rng.uniform(-.045,.045),z+b+rng.uniform(-.045,.045),
                       rng.uniform(2.8,5.2),rng.uniform(.037,.062),
                       rng.uniform(-.19,.19),rng.uniform(-.19,.19),rng.randrange(2**31))

def center(c,t):
    # Keep lower culms upright inside their cell; bend only above headroom.
    bend=max(0.,(t*c.height-1.95)/(c.height-1.95))**2
    return c.x+c.lean_x*bend,c.height*t,c.z+c.lean_z*bend

def culm_quads(c):
    rng=random.Random(c.seed)
    shade=rng.uniform(.76,1.)
    # Stems taper and swell slightly around each characteristic joint.
    n=max(6,int(c.height/.31))
    for i in range(n):
        for a,b,k in ((0.,.075,1.13),(.075,.92,1.),(.92,1.,1.13)):
            lo=(i+a)/n;hi=(i+b)/n
            p=center(c,lo);q=center(c,hi)
            for j in range(6):
                u,v=j*math.tau/6,(j+1)*math.tau/6
                col=shade*(.75+.25*max(0.,math.cos(u-.8)))
                joint=.68 if k>1 else 1.
                rgb=(.49*col*joint,.70*col*joint,.30*col*joint)
                pts=[]
                for origin,t,angle in ((p,lo,u),(p,lo,v),(q,hi,v),(q,hi,u)):
                    r=c.radius*(1-.32*t)*k
                    pts.append((origin[0]+r*math.cos(angle),origin[1],origin[2]+r*math.sin(angle)))
                yield rgb,tuple(pts)

def leaves(c):
    rng=random.Random(c.seed^0x4c454146)
    for j in range(4):
        t=.70+.065*j
        ox,y,oz=center(c,t)
        a=rng.uniform(0,math.tau)
        ux,uz=math.cos(a),math.sin(a)
        vx,vz=-uz,ux
        for i in range(5):
            d=.10+i*.09
            for side in (-1,1):
                length=rng.uniform(.13,.23)
                def p(u,v,h):return (ox+ux*u+vx*v,max(1.90,y+h),oz+uz*u+vz*v)
                root=p(d,0,0)
                mid=p(d+.05,side*length*.54,.035)
                tip=p(d+.12,side*length,-.09)
                left=p(d+.09,side*length*.48,.012)
                c0=rng.uniform(.34,.58)
                yield (c0*.61,c0,c0*.32),(root,mid,tip)
                yield (c0*.47,c0*.83,c0*.26),(root,tip,left)

def ground_pixels(size=256):
    rng=np.random.default_rng(7814)
    y,x=np.indices((size,size))
    u=x/size*math.tau;v=y/size*math.tau
    grain=rng.normal(0,4,(size,size))
    p=np.array([121.,107.,71.])+(grain+5*np.sin(4*u+2*v)+4*np.cos(3*v-u))[:,:,None]
    for _ in range(size*size//60):
        cx,cy=rng.integers(0,size,2)
        dx,dy=rng.choice((-1,1),2)
        color=np.array([147.,130.,74.])*rng.uniform(.65,1.15)
        for k in range(rng.integers(3,11)):
            p[(cy+dy*k)%size,(cx+dx*k//2)%size]=color
    return np.clip(p,0,255).astype(np.uint8)

def dapple(x,z,seed):
    """Continuous canopy-filtered ground color; no dynamic light pass."""
    phase=(seed or 0)%97*.113
    light=.5+.5*math.sin(2.1*x+1.3*z+phase)*math.cos(1.6*z-.7*x)
    tone=.66+.27*light
    return tone,tone*1.02,tone*.88
