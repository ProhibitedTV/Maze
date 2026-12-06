import json
import threading
import unittest
from audience import WorldPoll
from astral import Journey,SECRET_WORLD
from stream_chat import ChatBridge,decode_vote,auth_response,SUBSCRIPTIONS
import websocket


def frame(source,kind,text,ident="account-123",**extra):
    return {"event":{"source":source,"type":kind},
            "data":{"user":{"id":ident},"message" if source=="YouTube" else "text":text,**extra}}


class FakeSocket:
    def __init__(self,frames):
        self.frames=iter(frames)
        self.sent=[]
    def send(self,text):
        self.sent.append(json.loads(text))
    def recv(self):
        value=next(self.frames,None)
        return json.dumps(value) if value is not None else ""


class ChatTests(unittest.TestCase):
    def test_documented_platform_fields(self):
        for source,kind,platform in (("Twitch","ChatMessage","twitch"),
                                     ("YouTube","Message","youtube"),
                                     ("Kick","ChatMessage","kick")):
            event=frame(source,kind,"!maze 3 2")
            self.assertEqual(decode_vote(event),(platform,"account-123",3,2))
            self.assertIsNone(decode_vote(frame(source,kind,"!maze 3 2 extra")))
            self.assertIsNone(decode_vote(frame(source,kind,"!maze 3 2",isTest=True)))
            self.assertIsNone(decode_vote(frame(source,kind,"!maze 3 2",meta={"internal":True})))
        for invalid in (None,[],{},{"event":{"source":[],"type":"ChatMessage"},"data":{}},
                        frame("Twitch","ChatMessage","!maze 0 2"),
                        frame("Kick","ChatMessage","!maze 3 4"),
                        frame("YouTube","Message","!maze 3 2",ident=None)):
            self.assertIsNone(decode_vote(invalid))

    def test_duplicate_stale_and_cross_platform_votes(self):
        p=WorldPoll(chat=True)
        p.begin("classic",3)
        self.assertTrue(p.vote("twitch","same",3,2))
        self.assertFalse(p.vote("twitch","same",3,3))
        self.assertFalse(p.vote("kick","other",2,1))
        self.assertTrue(p.vote("youtube","same",3,2))
        self.assertTrue(p.vote("kick","same",3,1))
        self.assertEqual(p.snapshot()["votes"],[1,2,0])
        self.assertNotIn("same",json.dumps(p.snapshot()))
        self.assertTrue(all(isinstance(k,bytes) for k in p.voters))
        self.assertEqual(p.consume(True),"sanctuary")
        self.assertFalse(p.vote("kick","new",3,2))
        p.begin("sanctuary",4)
        self.assertEqual(p.snapshot()["votes"],[0,0,0])

    def test_tie_skip_override_and_secret(self):
        p=WorldPoll(chat=True)
        p.begin("classic",1)
        p.vote("kick","a",1,1)
        p.vote("twitch","b",1,2)
        self.assertIsNone(p.consume(True))
        p.begin("classic",2)
        p.vote("kick","a",2,1)
        p.select(3)
        self.assertEqual(p.consume(True),"backrooms")
        p.begin("classic",3)
        p.vote("kick","a",3,1)
        self.assertIsNone(p.consume(False))
        p.begin("classic",4)
        p.vote("kick","a",4,3)
        j=Journey("journey",True)
        self.assertEqual(j.advance(True,True,p.consume(True)),SECRET_WORLD)
        p.begin(SECRET_WORLD,5)
        self.assertFalse(p.vote("kick","a",5,1))
        self.assertEqual(j.advance(True,False),"backrooms")

    def test_protocol_handshake_and_subscriptions(self):
        p=WorldPoll(chat=True)
        p.begin("classic",1)
        b=ChatBridge.__new__(ChatBridge)
        b.poll=p
        b.password="local-test"
        b.connected=threading.Event()
        b.stop=threading.Event()
        b.ws_module=websocket
        s=FakeSocket([{"request":"Hello","authentication":{"salt":"s","challenge":"c"}},
                      {"id":"maze-auth","status":"ok"},{"id":"maze-chat","status":"ok"},
                      frame("Twitch","ChatMessage","!maze 1 2"),
                      frame("YouTube","Message","!maze 1 3"),
                      frame("Kick","ChatMessage","!maze 1 2"),None])
        with self.assertRaises(ConnectionError):
            b.session(s)
        self.assertEqual(s.sent[0],{"request":"Authenticate","id":"maze-auth",
                                   "authentication":auth_response("local-test","s","c")})
        self.assertEqual(s.sent[1]["events"],SUBSCRIPTIONS)
        self.assertTrue(b.connected.is_set())
        self.assertEqual(p.snapshot()["votes"],[0,2,1])
