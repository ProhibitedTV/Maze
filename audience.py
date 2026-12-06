"""Thread-safe chapter-scoped audience voting with local operator precedence."""
from collections import Counter
import hashlib
import secrets
from threading import Lock
from astral import NORMAL_WORLDS

PLATFORMS=("twitch","youtube","kick")
MAX_VOTERS=10000


class WorldPoll:
    def __init__(self,chat=False):
        self.chapter=0
        self.options=()
        self.selected=None
        self.chat=chat
        self.voters={}
        self.salt=secrets.token_bytes(32)
        self.lock=Lock()

    def begin(self,world,chapter):
        with self.lock:
            self.chapter=chapter
            self.selected=None
            self.voters.clear()
            if world not in NORMAL_WORLDS:
                self.options=()
                return
            start=NORMAL_WORLDS.index(world)
            self.options=tuple(NORMAL_WORLDS[(start+i)%len(NORMAL_WORLDS)]
                               for i in (1,2,3))

    def select(self,number):
        with self.lock:
            if not self.options:
                return False
            if number==0:
                self.selected=None
            elif 1<=number<=len(self.options):
                self.selected=self.options[number-1]
            else:
                return False
            return True

    def vote(self,platform,user,chapter,number):
        if (not self.chat or platform not in PLATFORMS or not isinstance(user,str)
                or not 0<len(user)<=256 or type(chapter) is not int or type(number) is not int):
            return False
        try:
            key=hashlib.sha256(self.salt+(platform+":"+user).encode("utf-8")).digest()
        except UnicodeError:
            return False
        with self.lock:
            if (chapter!=self.chapter or not 1<=number<=len(self.options)
                    or key in self.voters or len(self.voters)>=MAX_VOTERS):
                return False
            self.voters[key]=number
            return True

    def consume(self,cleared):
        with self.lock:
            choice=self.selected
            if cleared and choice is None and self.chat and self.voters:
                ranking=Counter(self.voters.values()).most_common()
                if len(ranking)==1 or ranking[0][1]>ranking[1][1]:
                    choice=self.options[ranking[0][0]-1]
            self.options=()
            self.selected=None
            self.voters.clear()
            return choice if cleared else None

    def snapshot(self):
        with self.lock:
            if not self.options:
                return None
            result={"chapter":self.chapter,"options":list(self.options),
                    "selected":self.selected,"source":"chat" if self.chat else "operator"}
            if self.chat:
                counts=Counter(self.voters.values())
                result["votes"]=[counts[i] for i in range(1,len(self.options)+1)]
            return result
