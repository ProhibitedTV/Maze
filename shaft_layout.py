"""Bounded cell-local light volumes tied to existing ceiling fixtures."""
import math
from liminal import light_plan,LAMP_BOTTOM
from poolrooms import CEILING as POOL_CEILING
from mall import CEILING as MALL_CEILING

MAX_BEAMS=4
PROFILES={"backrooms":(LAMP_BOTTOM-.002,(1.,.90,.63),.13),
          "poolrooms":(POOL_CEILING-.01,(.68,.91,1.),.12),
          "mall":(MALL_CEILING-.012,(.87,1.,.94),.11)}

def fixture_cells(maze,theme,seed):
    if theme=="backrooms":
        return light_plan(maze,seed)[0]
    if theme not in PROFILES:
        return frozenset()
    return frozenset((x,z) for z,row in enumerate(maze) for x,v in enumerate(row)
                     if not v and ((x+2*z)%5==3 if theme=="poolrooms" else (x+z)%3==0))

def nearby_beams(fixtures,eye):
    """Look up at most 49 cells; use stable order and at most four volumes."""
    x,_,z=eye
    cx,cz=round(x),round(z)
    candidates=[(a,b) for a in range(cx-3,cx+4) for b in range(cz-3,cz+4)
                if (a,b) in fixtures and math.hypot(a-x,b-z)<=3.1]
    return tuple(sorted(candidates,key=lambda p:((p[0]-x)**2+(p[1]-z)**2,p))[:MAX_BEAMS])


def viewer_weight(cell,eye):
    """Avoid flooding the entire view when the camera stands inside a beam.
    Fade smoothly on entering and leaving the nearby-fixture range.
    """
    distance=math.hypot(cell[0]-eye[0],cell[1]-eye[2])
    def smooth(a,b,v):
        t=max(0.,min(1.,(v-a)/(b-a)))
        return t*t*(3.-2.*t)
    return smooth(.55,1.05,distance)*(1.-smooth(2.5,3.1,distance))
