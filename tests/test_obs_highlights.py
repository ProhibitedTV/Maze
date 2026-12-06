import json
import threading
import unittest
from unittest.mock import patch
from obs_highlights import OBSReplay,Highlights
from expedition import Expedition


class Socket:
    def __init__(self,active=True,auth=True,save=True):
        hello={"rpcVersion":1}
        if auth:
            hello["authentication"]={"salt":"salt","challenge":"challenge"}
        self.messages=iter([{"op":0,"d":hello},{"op":2,"d":{"negotiatedRpcVersion":1}},
            {"op":7,"d":{"requestType":"GetReplayBufferStatus","requestId":"maze-status",
                "requestStatus":{"result":True},"responseData":{"outputActive":active}}},
            {"op":7,"d":{"requestType":"SaveReplayBuffer","requestId":"maze-save",
                "requestStatus":{"result":save}}}])
        self.sent=[]
    def recv(self):
        return json.dumps(next(self.messages))
    def send(self,value):
        self.sent.append(json.loads(value))
    def close(self,**kw):
        pass


class HighlightTests(unittest.TestCase):
    def test_only_saves_an_existing_buffer(self):
        for active,success,expected in ((True,True,"accepted"),(True,False,"rejected"),(False,True,"inactive")):
            s=Socket(active,save=success)
            with patch("websocket.create_connection",return_value=s) as connect:
                self.assertEqual(OBSReplay(4455,"secret").save(),expected)
                self.assertEqual(connect.call_args.args[0],"ws://127.0.0.1:4455/")
            names=[x["d"]["requestType"] for x in s.sent if x["op"]==6]
            self.assertEqual(names,["GetReplayBufferStatus"]+(["SaveReplayBuffer"] if active else []))
            self.assertNotIn("secret",json.dumps(s.sent))
        s=Socket(auth=False)
        with patch("websocket.create_connection",return_value=s):
            with self.assertRaises(ConnectionError):
                OBSReplay(4455,"secret").save()
        self.assertEqual(s.sent,[])

    def test_worker_filters_events_and_cooldown(self):
        called=threading.Event()
        class Replay:
            def save(self):
                called.set()
                return "accepted"
        h=Highlights(Replay(),postroll=0.,cooldown=45.)
        try:
            e=Expedition(on_event=h.offer)
            e.event("Ordinary discovery","common")
            self.assertEqual(h.snapshot()["status"],"ready")
            e.event("Rare discovery","rare")
            self.assertTrue(called.wait(2))
            self.assertFalse(h.offer("encounter"))
        finally:
            h.close()
        self.assertEqual(h.snapshot()["accepted"],1)

    def test_shutdown_cancels_pending(self):
        class Replay:
            def save(self):
                raise AssertionError("must not save")
        h=Highlights(Replay(),postroll=60.)
        self.assertTrue(h.offer("encounter"))
        h.close()
        self.assertEqual(h.snapshot()["accepted"],0)
        self.assertFalse(h.offer("rare"))
