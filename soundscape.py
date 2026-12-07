"""Optional offline PCM soundscapes. Missing or invalid assets are silent."""
import json
import math
from pathlib import Path
import wave
from maze_audio import CUES, digest, inspect_wav


def verified_bank(directory):
    directory=Path(directory)
    manifest=directory/"bank.json"
    try:
        if manifest.stat().st_size>256*1024:
            return {}
        data=json.loads(manifest.read_text(encoding="utf-8"))
        if data.get("schema")!=1 or data.get("reviewed") is not True or data.get("rights_checked") is not True:
            return {}
        entries=data["assets"]
        if not isinstance(entries,dict):
            return {}
    except (OSError,ValueError,TypeError,KeyError,AttributeError):
        return {}
    result={}
    for ident in CUES:
        try:
            record=entries[ident]
            path=directory/(ident+".wav")
            if (record["id"]!=ident or not record["provenance"] or
                path.stat().st_size>8*1024*1024 or
                record["sha256"]!=digest(path) or record["metrics"]!=inspect_wav(path,ident)):
                continue
            result[ident]=path
        except (OSError,ValueError,TypeError,KeyError,AttributeError,EOFError,wave.Error):
            continue
    return result


class Footsteps:
    """Contact cadence driven by cumulative actual route distance, not FPS."""
    STRIDE=.76

    def __init__(self):
        self.reset()

    def reset(self):
        self.last=0.
        self.next=self.STRIDE
        self.left=True

    def advance(self,distance):
        if not math.isfinite(distance) or distance<self.last:
            self.reset()
            return None
        self.last=distance
        if distance+1e-8<self.next:
            return None
        # Never emit a burst of queued footsteps after a hitch.
        count=max(1,int((distance-self.next+1e-8)//self.STRIDE)+1)
        self.next+=count*self.STRIDE
        left=self.left if count%2 else not self.left
        if count%2:
            self.left=not self.left
        return "left" if left else "right"


class Soundscape:
    def __init__(self,directory,volume=0.7):
        self.volume=volume
        self.sounds={}
        self.bed=None
        self.step=None
        self.clock=Footsteps()
        self.theme=None
        self.paused=False
        self.backend=None
        self.enabled=False
        assets=verified_bank(directory)
        if not assets:
            print("MAZE AUDIO: no reviewed bank; silent",flush=True)
            return
        import pygame
        try:
            pygame.mixer.quit()
            pygame.mixer.init(frequency=48000,size=-16,channels=2,buffer=1024)
            self.backend=pygame.mixer
            pygame.mixer.set_num_channels(2)
            pygame.mixer.set_reserved(2)
            self.bed=pygame.mixer.Channel(0)
            self.step=pygame.mixer.Channel(1)
            for ident,path in assets.items():
                try:
                    self.sounds[ident]=pygame.mixer.Sound(str(path))
                except pygame.error:
                    print("MAZE AUDIO: rejected "+ident,flush=True)
            self.enabled=True
        except pygame.error as exc:
            print("MAZE AUDIO unavailable; silent:",exc,flush=True)
        print(f"MAZE AUDIO: {len(self.sounds)}/{len(CUES)} reviewed clips loaded",flush=True)

    def change(self,theme):
        self.theme=theme
        self.clock.reset()
        if not self.enabled:
            return
        self.bed.stop()
        self.step.stop()
        self.bed.set_volume(0.)
        cue=self.sounds.get(theme+"_bed")
        if cue is not None:
            self.bed.play(cue,loops=-1)
        if self.paused:
            self.bed.pause()

    def update(self,distance,fade,walking,paused):
        if not self.enabled:
            return
        if self.paused!=paused:
            self.paused=paused
            if paused:
                self.bed.pause()
                self.step.stop()
            else:
                self.bed.unpause()
        if paused:
            return
        gain=max(0.,min(1.,1.-fade))*self.volume
        self.bed.set_volume(.58*gain)
        self.step.set_volume(.72*gain)
        if walking:
            side=self.clock.advance(distance)
            if side and self.theme!="poolrooms":
                surface={"backrooms":"carpet","hotel":"carpet","grandhotel":"carpet","overgrowth":"earth","jungle":"earth","redwood":"earth","desert":"earth","alpine":"earth","swamp":"wood","bamboo":"earth","library":"wood"}.get(self.theme,"stone")
                cue=self.sounds.get(surface+"_"+side)
                if cue is not None:
                    self.step.play(cue)

    def close(self):
        if self.enabled:
            self.bed.stop()
            self.step.stop()
        if self.backend:
            self.backend.quit()
