"""Deterministic discovery and bounded spectator telemetry, independent of rendering."""
import random
from community import CommunityExpedition
from pathfinding import find_neighbors

RELICS = (
    ("Wayfarer seal", "common", (0.76,0.65,0.31)),
    ("Lost compass", "uncommon", (0.35,0.81,0.75)),
    ("Astral fragment", "rare", (0.71,0.48,0.96)),
)


def plan_relics(maze,start,end,seed):
    rng=random.Random(seed ^ 0x4d415a45)
    candidates=[(x,z) for z,row in enumerate(maze) for x,v in enumerate(row)
                if not v and (x,z) not in (start,end)]
    rng.shuffle(candidates)
    selected={}
    for cell in candidates:
        if any(abs(cell[0]-p[0])+abs(cell[1]-p[1])<4 for p in selected):
            continue
        kind=rng.choices(range(3),weights=(70,25,5))[0]
        selected[cell]=kind
        if len(selected)>=min(12,max(1,len(candidates)//18)):
            break
    return selected


class Expedition:
    def __init__(self,on_event=None):
        self.on_event=on_event
        self.chapter=0
        self.completed=0
        self.total_relics=0
        self.total_distance=0.
        self.total_elapsed=0.
        self.events=[]
        self.serial=0
        self.pending_discoveries=[]
        self.pending_clears=[]
        self.archive_summary=None
        self.community=CommunityExpedition()

    def event(self,message,kind="info"):
        self.serial+=1
        self.events.append({"id":self.serial,"text":message,"kind":kind})
        self.events=self.events[-6:]
        if self.on_event:
            self.on_event(kind)

    def begin(self,maze,tour,theme,seed):
        self.chapter+=1
        self.maze=maze
        self.theme=theme
        self.seed=seed
        self.relics=plan_relics(maze,tour.path[0],tour.path[-1],seed)
        if tour.layout:
            self.relics={p:k for p,k in self.relics.items() if tour.layout.floor(p)>=0}
        self.floor=tour.layout.floor(tour.path[0]) if tour.layout else None
        self.found=set()
        self.visited=set()
        self.dead_ends=0
        self.junctions=0
        self.cursor=-1
        self.distance=0.
        self.elapsed=0.
        self.done=False
        self.event("Entered "+theme.title(),"world")
        self.observe(tour,0.)

    def observe(self,tour,dt):
        self.elapsed+=dt
        self.total_elapsed+=dt
        distance=tour.distance_traveled
        self.total_distance+=max(0.,distance-self.distance)
        self.distance=distance
        for i in range(self.cursor+1,tour.index+1):
            p=tour.path[i]
            if tour.layout:
                floor=tour.layout.floor(p)
                if floor!=self.floor:
                    self.floor=floor
                    self.event('Entered stairwell' if floor<0 else 'Reached floor '+str(floor+1),'world')
            if p not in self.visited:
                self.visited.add(p)
                degree=len(find_neighbors(self.maze,p))
                self.dead_ends+=int(degree==1 and i>0 and p!=tour.path[-1])
                self.junctions+=int(degree>=3)
                if p in self.relics:
                    self.found.add(p)
                    self.total_relics+=1
                    name,rarity,_=RELICS[self.relics[p]]
                    self.pending_discoveries.append((self.theme,str(self.seed),len(self.maze[0]),len(self.maze),p[0],p[1],rarity,name))
                    self.event("Discovered "+name,rarity)
            self.cursor=i
        if tour.finished and not self.done:
            self.done=True
            self.completed+=1
            self.pending_clears.append((self.chapter,self.theme))
            self.event("Labyrinth cleared","complete")
        if self.community.observe(self.completed,self.total_relics,self.total_distance):
            self.event("Community expedition "+str(self.community.completed)+" completed","complete")

    @property
    def rare_found(self):
        return any(RELICS[self.relics[p]][1]=='rare' for p in self.found)

    def snapshot(self,tour,phase,paused):
        # Local 25x25 crop, reveal only visited cells. No solution or unreached relic locations.
        x,z=tour.position
        cx,cz=round(x),round(z)
        radius=12
        floor=tour.layout.floor((cx,cz)) if tour.layout else None
        cells=[[dx,dz] for dx in range(-radius,radius+1) for dz in range(-radius,radius+1)
               if (cx+dx,cz+dz) in self.visited and (not tour.layout or floor<0 or tour.layout.floor((cx+dx,cz+dz))==floor)]
        return {"schema":1,"chapter":self.chapter,"world":self.theme,
                "seed":self.seed,"cleared":self.completed,"relics":self.total_relics,
                "distance":round(self.total_distance,1),"seconds":round(self.total_elapsed,1),
                "discovered":len(self.visited),"dead_ends":self.dead_ends,"junctions":self.junctions,
                "phase":"paused" if paused else phase,"floor":floor,"map":{"radius":radius,"cells":cells,
                "position":[round(x-cx,3),round(z-cz,3)],"yaw":round(tour.map_yaw,4)},
                "events":list(self.events),"archive":self.archive_summary,
                "community":self.community.snapshot()}
