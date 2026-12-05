import array
import json
import math
import os
import sys
import tempfile
import unittest
import wave
from pathlib import Path

from maze_audio import CUES,digest,inspect_wav,main
from soundscape import Footsteps,Soundscape,verified_bank


def fixture(folder,ident):
    # Test-only synthetic PCM; never published or played by production.
    channels=CUES[ident][2]
    duration=CUES[ident][1] if CUES[ident][3] else .25
    samples=array.array("h",(round(2000*math.sin(i*.04)) for i in range(int(48000*duration)*channels)))
    if sys.byteorder!="little":
        samples.byteswap()
    path=folder/(ident+".wav")
    with wave.open(str(path),"wb") as f:
        f.setparams((channels,2,48000,0,"NONE","not compressed"))
        f.writeframes(samples.tobytes())
    return {"id":ident,"sha256":digest(path),"metrics":inspect_wav(path,ident),"provenance":{"model":"test fixture"}}


class AudioTests(unittest.TestCase):
    def test_contacts_follow_distance(self):
        clock=Footsteps()
        self.assertIsNone(clock.advance(.4))
        self.assertEqual(clock.advance(.76),"left")
        self.assertIsNone(clock.advance(.76))
        self.assertEqual(clock.advance(1.52),"right")
        self.assertIsNone(clock.advance(1.52))
        clock.reset()
        self.assertEqual(clock.advance(.8),"left")

    def test_manifest_gate_and_tamper(self):
        with tempfile.TemporaryDirectory() as temp:
            folder=Path(temp)
            ident="stone_left"
            record=fixture(folder,ident)
            manifest={"schema":1,"reviewed":False,"rights_checked":True,"assets":{ident:record}}
            (folder/"bank.json").write_text(json.dumps(manifest))
            self.assertEqual(verified_bank(folder),{})
            manifest["reviewed"]=True
            (folder/"bank.json").write_text(json.dumps(manifest))
            self.assertEqual(set(verified_bank(folder)),{ident})
            (folder/(ident+".wav")).write_bytes(b"changed")
            self.assertEqual(verified_bank(folder),{})

    def test_dummy_mixer_load_and_transition(self):
        os.environ["SDL_AUDIODRIVER"]="dummy"
        with tempfile.TemporaryDirectory() as temp:
            folder=Path(temp)
            records={i:fixture(folder,i) for i in ("backrooms_bed","carpet_left","carpet_right")}
            (folder/"bank.json").write_text(json.dumps({"schema":1,"reviewed":True,"rights_checked":True,"assets":records}))
            sound=Soundscape(folder)
            try:
                self.assertTrue(sound.enabled)
                self.assertEqual(len(sound.sounds),3)
                sound.change("backrooms")
                self.assertTrue(sound.bed.get_busy())
                sound.update(.8,0,True,False)
                self.assertTrue(sound.step.get_busy())
                sound.update(.8,0,False,True)
                sound.change("classic")
                sound.update(0,1,False,False)
                self.assertFalse(sound.bed.get_busy())
                self.assertFalse(sound.step.get_busy())
            finally:
                sound.close()

    def test_no_automatic_approval(self):
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaises(ValueError):
                main(["approve","--bank",str(Path(temp)/"new")])
