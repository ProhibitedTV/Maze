"""Time-based corridor tour; turns in place before entering the next cell."""
import math


def heading(a, b):
    return math.atan2(b[0]-a[0], -(b[1]-a[1]))


def angle_delta(a, b):
    return (b-a+math.pi) % (2*math.pi)-math.pi


class Tour:
    def __init__(self, path, speed=2.2, turn_speed=math.pi):
        if not path or any(abs(b[0]-a[0])+abs(b[1]-a[1]) != 1
                           for a,b in zip(path,path[1:])):
            raise ValueError("tour requires a nonempty cardinal path")
        if not all(math.isfinite(v) and v > 0 for v in (speed,turn_speed)):
            raise ValueError("speeds must be positive and finite")
        self.path = tuple(path)
        self.speed = speed
        self.turn_speed = turn_speed
        self.index = 0
        self.progress = 0.0
        self.yaw = heading(path[0],path[1]) if len(path)>1 else 0.0
        self.position = tuple(map(float,path[0]))

    @property
    def finished(self):
        return self.index == len(self.path)-1

    def advance(self, dt):
        if not math.isfinite(dt) or dt < 0:
            raise ValueError("invalid elapsed time")
        while dt > 1e-9 and not self.finished:
            a,b = self.path[self.index:self.index+2]
            target = heading(a,b)
            delta = angle_delta(self.yaw,target)
            turn_time = abs(delta)/self.turn_speed
            if turn_time > 1e-9:
                spent = min(dt,turn_time)
                self.yaw += math.copysign(spent*self.turn_speed,delta)
                dt -= spent
                if spent < turn_time:
                    break
            self.yaw = target
            remaining = (1-self.progress)/self.speed
            spent = min(dt,remaining)
            self.progress += spent*self.speed
            dt -= spent
            if spent >= remaining:
                self.index += 1
                self.progress = 0.0
                self.position = tuple(map(float,b))
            else:
                self.position = tuple(x+(y-x)*self.progress for x,y in zip(a,b))
        return self.position,self.yaw
