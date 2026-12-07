"""Local transactional expedition archive. No credentials, remote services or player identity."""
import sqlite3
from pathlib import Path
from uuid import uuid4

from astral import NORMAL_WORLDS,ORIGINAL_WORLDS,SECRET_WORLD

WORLDS=NORMAL_WORLDS+(SECRET_WORLD,)
KINDS=("common","uncommon","rare")


class Archive:
    def __init__(self,path):
        path=Path(path)
        path.parent.mkdir(parents=True,exist_ok=True)
        self.connection=sqlite3.connect(path,timeout=2)
        self.run=uuid4().hex
        try:
            self.connection.execute("PRAGMA busy_timeout=2000")
            self.connection.execute("PRAGMA journal_mode=WAL")
            version=self.connection.execute("PRAGMA user_version").fetchone()[0]
            if version not in (0,1):
                raise ValueError("Unsupported expedition archive schema")
            with self.connection:
                self.connection.execute("""CREATE TABLE IF NOT EXISTS runs(
                    id TEXT PRIMARY KEY, chapters INTEGER NOT NULL, cleared INTEGER NOT NULL,
                    relics INTEGER NOT NULL, distance REAL NOT NULL, seconds REAL NOT NULL)""")
                self.connection.execute("""CREATE TABLE IF NOT EXISTS discoveries(
                    world TEXT NOT NULL, seed TEXT NOT NULL, width INTEGER NOT NULL,
                    height INTEGER NOT NULL, x INTEGER NOT NULL, z INTEGER NOT NULL,
                    rarity TEXT NOT NULL, name TEXT NOT NULL,
                    PRIMARY KEY(world,seed,width,height,x,z))""")
                self.connection.execute("""CREATE TABLE IF NOT EXISTS clears(
                    run TEXT NOT NULL, chapter INTEGER NOT NULL, world TEXT NOT NULL,
                    PRIMARY KEY(run,chapter))""")
                self.connection.execute("PRAGMA user_version=1")
        except BaseException:
            self.connection.close()
            raise

    def checkpoint(self,expedition):
        """Idempotent cumulative checkpoint plus discoveries observed since last save.

        One transaction makes all counters and collection entries consistent.
        Session IDs prevent multiple sessions from overwriting one another.
        """
        with self.connection:
            self.connection.execute("""INSERT INTO runs VALUES(?,?,?,?,?,?)
                ON CONFLICT(id) DO UPDATE SET chapters=excluded.chapters,
                cleared=excluded.cleared,relics=excluded.relics,
                distance=excluded.distance,seconds=excluded.seconds""",
                (self.run,expedition.chapter,expedition.completed,expedition.total_relics,
                 expedition.total_distance,expedition.total_elapsed))
            self.connection.executemany("INSERT OR IGNORE INTO discoveries VALUES(?,?,?,?,?,?,?,?)",
                                        expedition.pending_discoveries)
            self.connection.executemany("INSERT OR IGNORE INTO clears VALUES(?,?,?)",
                                        ((self.run,chapter,world) for chapter,world in expedition.pending_clears))
        expedition.pending_discoveries.clear()
        expedition.pending_clears.clear()
        return self.summary()

    def summary(self):
        runs,chapters,cleared,relics,distance,seconds=self.connection.execute(
            "SELECT COUNT(*),COALESCE(SUM(chapters),0),COALESCE(SUM(cleared),0),"
            "COALESCE(SUM(relics),0),COALESCE(SUM(distance),0),COALESCE(SUM(seconds),0) FROM runs"
        ).fetchone()
        collection={key:0 for key in KINDS}
        for rarity,count in self.connection.execute("SELECT rarity,COUNT(*) FROM discoveries GROUP BY rarity"):
            if rarity in collection:
                collection[rarity]=count
        worlds={key:0 for key in WORLDS}
        for world,count in self.connection.execute("SELECT world,COUNT(*) FROM clears GROUP BY world"):
            if world in worlds:
                worlds[world]=count
        unique=sum(collection.values())
        goals=[
            ("First passage",cleared,1),
            ("Relic hunter",unique,10),
            ("Astral witness",collection["rare"],1),
            ("World traveler",sum(worlds[w]>0 for w in ORIGINAL_WORLDS),len(ORIGINAL_WORLDS)),
            ("Beyond the stars",worlds[SECRET_WORLD],1),
            ("Still waters",worlds["poolrooms"],1),
            ("Late checkout",worlds["hotel"],1),
            ("After hours",worlds["mall"],1),
            ("Upper landing",worlds["tower"],1),
            ("Last train",worlds["transit"],1),
            ("Grand checkout",worlds["grandhotel"],1),
            ("Deep canopy",worlds["jungle"],1),
            ("Among giants",worlds["redwood"],1),
            ("Beyond the dunes",worlds["desert"],1),
            ("Above the treeline",worlds["alpine"],1),
            ("Through the wetlands",worlds["swamp"],1),
            ("Whispering grove",worlds["bamboo"],1),
            ("The last page",worlds["library"],1),
            ("Long way home",distance,1000),
        ]
        return {"sessions":runs,"chapters":chapters,"cleared":cleared,"relic_visits":relics,
                "unique_relics":unique,"distance":round(distance,1),"seconds":round(seconds,1),
                "collection":collection,"worlds":worlds,
                "milestones":[{"name":n,"progress":round(min(v,t),1),"target":t,"unlocked":v>=t}
                              for n,v,t in goals]}

    def close(self):
        self.connection.close()
