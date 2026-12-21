"""WinError 10022 가 어디서 나는지 확인한다 (Windows 전용 시험).

같은 FastAPI 앱을 uvicorn 으로 스레드에서 띄우되 이벤트 루프만 바꿔(Proactor / Selector) 다음을 센다.
  - asyncio 로거에 남은 오류 기록(메시지에 10022 가 있는 것 따로)
  - 서버를 내릴 때 남은 기록
부하: 노트북 40번과 같은 동시 요청(1·10·40·100·200, 동기·비동기)을 ROUNDS 번 + 연결하자마자 끊는 클라이언트(RST) ABORTS 개

usage: python repro_10022.py OUT.json [ROUNDS] [ABORTS]
"""
import asyncio
import json
import logging
import socket
import struct
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import httpx
import uvicorn
from fastapi import FastAPI

OUT = sys.argv[1]
ROUNDS = int(sys.argv[2]) if len(sys.argv) > 2 else 3
ABORTS = int(sys.argv[3]) if len(sys.argv) > 3 else 300
WAIT = 0.3
app = FastAPI()


@app.get("/sync")
def s():
    time.sleep(WAIT)
    return {"mode": "sync"}


@app.get("/async")
async def a():
    await asyncio.sleep(WAIT)
    return {"mode": "async"}


class Collect(logging.Handler):
    def __init__(self):
        super().__init__()
        self.records = []

    def emit(self, record):
        msg = record.getMessage()
        if record.exc_info and record.exc_info[1] is not None:
            msg += f" | {type(record.exc_info[1]).__name__}: {record.exc_info[1]}"
        self.records.append(msg)


def run(kind):
    h = Collect()
    for name in ("asyncio", "uvicorn.error"):
        logging.getLogger(name).addHandler(h)
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    server = uvicorn.Server(uvicorn.Config(app, log_level="error"))
    thread_errors = []

    def serve():
        loop = asyncio.ProactorEventLoop() if kind == "proactor" else asyncio.SelectorEventLoop()
        try:
            loop.run_until_complete(server.serve(sockets=[sock]))
        except BaseException as e:
            thread_errors.append(repr(e))
        finally:
            loop.close()

    th = threading.Thread(target=serve, daemon=True)
    th.start()
    while not server.started:
        time.sleep(0.02)
    base = f"http://127.0.0.1:{port}"
    ok = fail = 0
    fails = []

    def one(client, path, expected):
        try:
            r = client.get(base + path)
            return r.status_code == 200 and r.json() == expected
        except Exception as e:
            fails.append(f"{type(e).__name__}: {e}"[:200])
            return False

    def abort_one(_):
        c = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            c.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack("hh", 1, 0))   # 닫을 때 RST
            c.connect(("127.0.0.1", port))
        except OSError as e:
            return f"connect {e}"
        finally:
            c.close()
        return None

    aborted_errs = []
    for r in range(ROUNDS):
        for n in (1, 10, 40, 100, 200):
            for path, exp in (("/sync", {"mode": "sync"}), ("/async", {"mode": "async"})):
                with httpx.Client(limits=httpx.Limits(max_connections=n), timeout=30) as client:
                    with ThreadPoolExecutor(max_workers=n) as pool:
                        res = list(pool.map(lambda _: one(client, path, exp), range(n)))
                ok += sum(res)
                fail += len(res) - sum(res)
        with ThreadPoolExecutor(max_workers=50) as pool:
            aborted_errs += [e for e in pool.map(abort_one, range(ABORTS)) if e]
        time.sleep(0.3)
    # RST 폭주 뒤에도 서버가 요청을 받는가
    after_ok = None
    try:
        after_ok = httpx.get(base + "/async", timeout=5).json() == {"mode": "async"}
    except Exception as e:
        after_ok = f"{type(e).__name__}: {e}"[:200]
    n_before_stop = len(h.records)
    server.should_exit = True
    th.join(15)
    time.sleep(0.5)
    for name in ("asyncio", "uvicorn.error"):
        logging.getLogger(name).removeHandler(h)
    recs = h.records
    return {"loop": kind, "port": port, "requests_ok": ok, "requests_failed": fail, "request_fail_samples": fails[:3],
            "aborted_connect_errors": len(aborted_errs), "request_after_aborts_ok": after_ok,
            "log_records": len(recs), "log_records_during_shutdown": len(recs) - n_before_stop,
            "log_records_with_10022": sum("10022" in m for m in recs),
            "log_samples": sorted(set(m[:260] for m in recs))[:6],
            "thread_alive_after_stop": th.is_alive(), "thread_errors": thread_errors,
            "listening_socket_closed": sock.fileno() == -1}


if __name__ == "__main__":
    out = {"python": sys.version.split()[0], "platform": sys.platform, "uvicorn": uvicorn.__version__,
           "httpx": httpx.__version__, "rounds": ROUNDS, "aborts_per_round": ABORTS,
           "runs": [run("proactor"), run("selector")]}
    json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for r in out["runs"]:
        print({k: r[k] for k in ("loop", "requests_ok", "requests_failed", "request_after_aborts_ok", "log_records",
                                 "log_records_with_10022", "log_records_during_shutdown", "thread_alive_after_stop")})
        for m in r["log_samples"][:3]:
            print("   ", m)
