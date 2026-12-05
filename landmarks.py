"""Deterministic architectural landmarks with explicit centerline clearance.

Landmarks occupy only straight corridor cells. Their posts sit outside
the 0.60 m walkable strip; overhead beams clear the camera and walking volume.
The portal at the destination is a floor medallion, not a blocking object.
"""
from dataclasses import dataclass
import random
from pathfinding import find_neighbors


@dataclass(frozen=True)
class Threshold:
    cell: tuple
    axis: str
    accent: int


def plan_thresholds(maze, start, end, seed):
    rng = random.Random(seed)
    candidates = []
    for z,row in enumerate(maze):
        for x,value in enumerate(row):
            if value or (x,z) in (start,end):
                continue
            ns = set(find_neighbors(maze,(x,z)))
            if ns == {(x-1,z),(x+1,z)}:
                candidates.append(Threshold((x,z),"x",rng.randrange(3)))
            elif ns == {(x,z-1),(x,z+1)}:
                candidates.append(Threshold((x,z),"z",rng.randrange(3)))
    rng.shuffle(candidates)
    selected = []
    # At most 24 thresholds even on the largest supported maze.
    # Keep nearby landmarks separated so the skyline remains readable.
    # Give the entrance a threshold when its first corridor is straight.
    candidates.sort(key=lambda t: abs(t.cell[0]-start[0])+abs(t.cell[1]-start[1])>1)
    for item in candidates:
        if all(abs(item.cell[0]-other.cell[0])+abs(item.cell[1]-other.cell[1])>=4
               for other in selected):
            selected.append(item)
        if len(selected) >= min(24,max(2,len(candidates)//12)):
            break
    return tuple(selected)


def threshold_boxes(threshold):
    """Return boxes in local coordinates: (center, size, material).
    Local travel is along z; x is perpendicular. No box intersects the
    central clearance rectangle at human/camera height.
    """
    pieces=[]
    for side in (-1,1):
        pieces.extend([
            ((side*.435,.72,0),(.13,1.44,.18),"stone"),
            ((side*.435,.095,0),(.13,.19,.26),"bronze"),
            ((side*.435,1.33,0),(.13,.14,.25),"bronze"),
            ((side*.435,.91,-.101),(.085,.39,.022),"accent"),
            ((side*.435,.91,.101),(.085,.39,.022),"accent"),
        ])
    pieces.extend([
        ((0,1.52,0),(1.0,.20,.22),"stone"),
        ((0,1.46,-.123),(.84,.045,.025),"bronze"),
        ((0,1.46,.123),(.84,.045,.025),"bronze"),
        ((0,1.52,-.123),(.18,.075,.025),"accent"),
        ((0,1.52,.123),(.18,.075,.025),"accent"),
    ])
    x,z=threshold.cell
    for (px,py,pz),(sx,sy,sz),material in pieces:
        if threshold.axis=="x":
            px,pz=pz,px
            sx,sz=sz,sx
        yield ((x+px,py,z+pz),(sx,sy,sz),material)


class Passage:
    """A completed maze holds, fades to black, swaps once and fades in."""
    HOLD=1.25
    OUT=.85
    IN=1.0

    def __init__(self):
        self.phase="walk"
        self.elapsed=0.0

    def request(self, immediate=False):
        if self.phase=="walk":
            self.phase="out" if immediate else "hold"
            self.elapsed=0.0

    @property
    def opacity(self):
        if self.phase=="out":
            t=min(1.,self.elapsed/self.OUT)
            return t*t*(3-2*t)
        if self.phase=="in":
            t=min(1.,self.elapsed/self.IN)
            return 1-t*t*(3-2*t)
        return 0.

    def advance(self,dt):
        """Return True at the black frame. Never skip the black swap."""
        if dt<0:
            raise ValueError("negative time")
        if self.phase=="walk":
            return False
        self.elapsed+=dt
        if self.phase=="hold" and self.elapsed>=self.HOLD:
            self.phase="out"
            self.elapsed=0.
        elif self.phase=="out" and self.elapsed>=self.OUT:
            self.phase="in"
            self.elapsed=0.
            return True
        elif self.phase=="in" and self.elapsed>=self.IN:
            self.phase="walk"
            self.elapsed=0.
        return False
