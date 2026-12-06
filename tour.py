"""Time-based corridor tour; turns in place before entering the next cell."""
import math


def heading(a, b):
    return math.atan2(b[0]-a[0], -(b[1]-a[1]))


def angle_delta(a, b):
    return (b-a+math.pi) % (2*math.pi)-math.pi


class Tour:
    def __init__(self, path, speed=2.2, turn_speed=math.pi, layout=None):
        if not path or any(abs(b[0]-a[0])+abs(b[1]-a[1]) != 1
                           for a,b in zip(path,path[1:])):
            raise ValueError("tour requires a nonempty cardinal path")
        if not all(math.isfinite(v) and v > 0 for v in (speed,turn_speed)):
            raise ValueError("speeds must be positive and finite")
        self.path = tuple(path)
        self.layout=layout
        self.points=tuple(layout.world(p) if layout else (float(p[0]),0.,float(p[1])) for p in path)
        self.lengths=tuple(math.dist(a,b) for a,b in zip(self.points,self.points[1:]))
        self.distances=[0.]
        for length in self.lengths:
            self.distances.append(self.distances[-1]+length)
        self.speed = speed
        self.turn_speed = turn_speed
        self.index = 0
        self.progress = 0.0
        self.yaw = self.segment_heading(0) if len(path)>1 else 0.0
        self.position = tuple(map(float,path[0]))

    def segment_heading(self,index):
        a,b=self.points[index:index+2]
        return heading((a[0],a[2]),(b[0],b[2]))

    @property
    def world_position(self):
        a=self.points[self.index]
        if self.finished:
            return a
        b=self.points[self.index+1]
        return tuple(x+(y-x)*self.progress for x,y in zip(a,b))

    @property
    def distance_traveled(self):
        return self.distances[self.index]+(0. if self.finished else self.progress*self.lengths[self.index])

    @property
    def map_yaw(self):
        if not self.layout or len(self.path)<2:
            return self.yaw
        i=min(self.index,len(self.path)-2)
        return heading(self.path[i],self.path[i+1])

    @property
    def finished(self):
        return self.index == len(self.path)-1

    def advance(self, dt):
        if not math.isfinite(dt) or dt < 0:
            raise ValueError("invalid elapsed time")
        while dt > 1e-9 and not self.finished:
            a,b = self.path[self.index:self.index+2]
            target = self.segment_heading(self.index)
            delta = angle_delta(self.yaw,target)
            turn_time = abs(delta)/self.turn_speed
            if turn_time > 1e-9:
                spent = min(dt,turn_time)
                self.yaw += math.copysign(spent*self.turn_speed,delta)
                dt -= spent
                if spent < turn_time:
                    break
            self.yaw = target
            length=self.lengths[self.index]
            remaining = (1-self.progress)*length/self.speed
            spent = min(dt,remaining)
            self.progress += spent*self.speed/length
            dt -= spent
            if spent >= remaining:
                self.index += 1
                self.progress = 0.0
                self.position = tuple(map(float,b))
            else:
                self.position = tuple(x+(y-x)*self.progress for x,y in zip(a,b))
        return self.position,self.yaw
