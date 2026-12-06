"""Operator-mediated audience polls. No network control or fabricated vote totals."""
from astral import NORMAL_WORLDS,SECRET_WORLD


class WorldPoll:
    def __init__(self):
        self.chapter=0
        self.options=()
        self.selected=None

    def begin(self,world,chapter):
        self.chapter=chapter
        self.selected=None
        if world not in NORMAL_WORLDS:
            self.options=()
            return
        start=NORMAL_WORLDS.index(world)
        self.options=tuple(NORMAL_WORLDS[(start+i)%len(NORMAL_WORLDS)]
                           for i in (1,2,3))

    def select(self,number):
        if not self.options:
            return False
        if number==0:
            self.selected=None
        elif 1<=number<=len(self.options):
            self.selected=self.options[number-1]
        else:
            return False
        return True

    def consume(self,cleared):
        choice=self.selected if cleared else None
        self.options=()
        self.selected=None
        return choice

    def snapshot(self):
        if not self.options:
            return None
        return {"chapter":self.chapter,"options":list(self.options),
                "selected":self.selected,"source":"operator"}
