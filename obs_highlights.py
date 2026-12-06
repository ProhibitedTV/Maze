"""Opt-in OBS 5.x replay saves. Never start recording, streaming or a replay buffer."""
import json
import threading
import time
from stream_chat import auth_response, read_json

HIGHLIGHTS=frozenset(("rare","encounter"))
POSTROLL=4.
COOLDOWN=45.


class OBSReplay:
    def __init__(self,port,password):
        if not 1<=port<=65535 or not password:
            raise ValueError("authenticated local OBS required")
        self.port=port
        self.password=password

    @staticmethod
    def expect(ws,op):
        msg=read_json(ws)
        if not isinstance(msg,dict) or msg.get("op")!=op or not isinstance(msg.get("d"),dict):
            raise ConnectionError("unexpected OBS response")
        return msg["d"]

    @staticmethod
    def send(ws,op,data):
        ws.send(json.dumps({"op":op,"d":data},separators=(",",":")))

    def request(self,ws,name,ident):
        if name not in ("GetReplayBufferStatus","SaveReplayBuffer"):
            raise ValueError("request not allowed")
        self.send(ws,6,{"requestType":name,"requestId":ident})
        response=self.expect(ws,7)
        if response.get("requestId")!=ident or response.get("requestType")!=name:
            raise ConnectionError("unexpected OBS request response")
        status=response.get("requestStatus")
        if not isinstance(status,dict) or status.get("result") is not True:
            return None
        data=response.get("responseData",{})
        return data if isinstance(data,dict) else None

    def save(self):
        import websocket
        ws=websocket.create_connection(
            f"ws://127.0.0.1:{self.port}/",timeout=2,
            http_no_proxy=["127.0.0.1"],redirect_limit=0,suppress_origin=True)
        try:
            hello=self.expect(ws,0)
            auth=hello.get("authentication")
            if not isinstance(auth,dict) or not all(isinstance(auth.get(k),str) for k in ("salt","challenge")):
                raise ConnectionError("authenticated OBS required")
            self.send(ws,1,{"rpcVersion":1,"eventSubscriptions":0,
                "authentication":auth_response(self.password,auth["salt"],auth["challenge"])})
            self.expect(ws,2)
            status=self.request(ws,"GetReplayBufferStatus","maze-status")
            if status is None or status.get("outputActive") is not True:
                return "inactive"
            return "accepted" if self.request(ws,"SaveReplayBuffer","maze-save") is not None else "rejected"
        finally:
            ws.close(timeout=.2)


class Highlights:
    """At most one pending save, no retry after ambiguity, no render-thread I/O."""
    def __init__(self,replay,clock=time.monotonic,postroll=POSTROLL,cooldown=COOLDOWN):
        self.replay=replay
        self.clock=clock
        self.postroll=postroll
        self.cooldown=cooldown
        self.cv=threading.Condition()
        self.pending=None
        self.next_allowed=0.
        self.stopped=False
        self.accepted=0
        self.skipped=0
        self.last="ready"
        self.worker=threading.Thread(target=self.run,daemon=True,name="maze-highlights")
        self.worker.start()

    def offer(self,kind):
        if kind not in HIGHLIGHTS:
            return False
        with self.cv:
            now=self.clock()
            if self.stopped or self.pending is not None or now<self.next_allowed:
                return False
            self.pending=now+self.postroll
            self.next_allowed=self.pending+self.cooldown
            self.last="pending"
            self.cv.notify()
            return True

    def snapshot(self):
        with self.cv:
            return {"accepted":self.accepted,"skipped":self.skipped,"status":self.last}

    def run(self):
        while True:
            with self.cv:
                if self.stopped:
                    return
                if self.pending is None:
                    self.cv.wait()
                    continue
                remaining=self.pending-self.clock()
                if remaining>0:
                    self.cv.wait(remaining)
                    continue
                self.pending=None
            try:
                result=self.replay.save()
            except Exception:
                # A timeout may follow an accepted request; never retry a save.
                result="unavailable"
            with self.cv:
                self.last=result
                if result=="accepted":
                    self.accepted+=1
                else:
                    self.skipped+=1
            print("MAZE HIGHLIGHT: "+result,flush=True)

    def close(self):
        with self.cv:
            self.stopped=True
            self.pending=None
            self.cv.notify_all()
        self.worker.join(timeout=10)
