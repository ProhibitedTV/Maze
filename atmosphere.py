"""Deterministic, low-frequency atmosphere independent of geometry and movement."""
from dataclasses import dataclass
import math
import random


# (fog density range, sky multiplier range, ambient dim maximum, period seconds)
PROFILES = {
    "twilight": ((.046,.084),(.76,1.08),.025,80.),
    "sanctuary": ((.052,.074),(.88,1.08),.065,60.),
    "backrooms": ((.054,.079),(1.,1.),.10,40.),
    "desert": ((.035,.085),(.82,1.08),.022,120.),
    "swamp": ((.085,.150),(.76,1.04),.032,120.),
    "library": ((.045,.075),(1.,1.),.045,120.),
    "bamboo": ((.055,.108),(.81,1.09),.025,120.),
    "alpine": ((.042,.097),(.79,1.08),.018,120.),
    "redwood": ((.068,.125),(.76,1.04),.028,120.),
    "jungle": ((.082,.145),(.78,1.06),.035,120.),
    "overgrowth": ((.038,.086),(.78,1.10),.025,120.),
    "transit": ((.045,.080),(1.,1.),.045,80.),
    "tower": ((.037,.070),(1.,1.),.045,80.),
    "mall": ((.032,.063),(1.,1.),.045,120.),
    "grandhotel": ((.040,.070),(1.,1.),.055,80.),
    "hotel": ((.040,.070),(1.,1.),.055,80.),
    "poolrooms": ((.042,.073),(1.,1.),.035,80.),
    "observatory": ((.042,.077),(.74,1.04),.025,120.),
}


@dataclass(frozen=True)
class AtmosphereFrame:
    fog_density: float = .065
    sky_multiplier: float = 1.
    dim: float = 0.
    water_offset: float = 0.
    lamp_time: float | None = None
    transit_time: float | None = None


NEUTRAL = AtmosphereFrame()


class Atmosphere:
    def __init__(self,theme,seed,enabled=True):
        self.profile=PROFILES.get(theme) if enabled else None
        self.water=theme in ("poolrooms","swamp") and enabled
        self.lamps=theme=="backrooms" and enabled
        self.transit=theme=="transit"
        self.elapsed=0.
        rng=random.Random(seed ^ 0x41544d4f)
        self.phase=rng.random()*math.tau
        self.secondary=rng.random()*math.tau

    def advance(self,dt):
        if not math.isfinite(dt) or dt<0:
            raise ValueError("invalid atmosphere timestep")
        # All periods divide 240; wrap to avoid precision loss in long broadcasts.
        self.elapsed=(self.elapsed+dt)%240.

    def sample(self):
        if self.profile is None:
            return AtmosphereFrame(transit_time=self.elapsed) if self.transit else NEUTRAL
        fog,sky,dim,period=self.profile
        angle=math.tau*self.elapsed/period
        wave=.5+.5*math.sin(angle+self.phase)
        secondary=.5+.5*math.sin(2*angle+self.secondary)
        density=fog[0]+(fog[1]-fog[0])*wave
        brightness=sky[0]+(sky[1]-sky[0])*(1-wave)
        return AtmosphereFrame(density,brightness,dim*secondary**2,(self.elapsed/30.)%1. if self.water else 0.,self.elapsed if self.lamps else None,self.elapsed if self.transit else None)
