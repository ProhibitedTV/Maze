"""Bounded, session-local cooperative goals based only on observed exploration."""
import math


class CommunityExpedition:
    TARGETS=(("Labyrinths cleared",3),("Relics discovered",5),("Distance traveled (m)",300))

    def __init__(self):
        self.completed=0
        self.baseline=(0,0,0.)
        self.progress=(0,0,0.)

    def observe(self,clears,relics,distance):
        totals=(clears,relics,distance)
        self.progress=tuple(max(0,v-b) for v,b in zip(totals,self.baseline))
        if all(v>=target for v,(_,target) in zip(self.progress,self.TARGETS)):
            self.completed+=1
            self.baseline=totals
            self.progress=(0,0,0.)
            return True
        return False

    def snapshot(self):
        return {"round":self.completed+1,"completed":self.completed,
                "goals":[{"name":name,"progress":math.floor(min(v,target)*10)/10,"target":target}
                         for v,(name,target) in zip(self.progress,self.TARGETS)]}
