"""40번 5절의 측정값이 무엇에 좌우되는지 분리해서 잰다 (서버 루프 × 클라이언트 구현).

usage: python bench_clients.py OUT.json [REPS]
서버: 같은 FastAPI 앱(WAIT 0.3초), uvicorn, 루프 = proactor | selector
클라이언트:
  requests-threads      : 스레드마다 requests.get (수정 전 노트북 방식)
  httpx-shared-threads  : httpx.Client 하나를 스레드들이 나눠 씀
  httpx-own-threads     : 스레드마다 httpx.Client (미리 만들어 둠)
  httpx-async           : httpx.AsyncClient + asyncio.gather (별도 스레드의 루프)
"""
import asyncio
import json
import socket
import statistics
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import httpx
import requests
import uvicorn
from fastapi import FastAPI

OUT = sys.argv[1]
REPS = int(sys.argv[2]) if len(sys.argv) > 2 else 3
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


def start(kind):
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    server = uvicorn.Server(uvicorn.Config(app, log_level="error"))

    def serve():
        loop = asyncio.ProactorEventLoop() if kind == "proactor" else asyncio.SelectorEventLoop()
        try:
            loop.run_until_complete(server.serve(sockets=[sock]))
        finally:
            loop.close()

    th = threading.Thread(target=serve, daemon=True)
    th.start()
    while not server.started:
        time.sleep(0.02)
    return server, th, f"http://127.0.0.1:{port}"


def c_requests(url, n):
    def one(_):
        return requests.get(url, timeout=30).json()
    t0 = time.time()
    with ThreadPoolExecutor(max_workers=n) as pool:
        res = list(pool.map(one, range(n)))
    return time.time() - t0, res


def c_httpx_shared(url, n):
    with httpx.Client(limits=httpx.Limits(max_connections=n), timeout=30) as client:
        t0 = time.time()
        with ThreadPoolExecutor(max_workers=n) as pool:
            res = list(pool.map(lambda _: client.get(url).json(), range(n)))
        total = time.time() - t0
    return total, res


def c_httpx_own(url, n):
    clients = [httpx.Client(timeout=30) for _ in range(n)]
    try:
        t0 = time.time()
        with ThreadPoolExecutor(max_workers=n) as pool:
            res = list(pool.map(lambda c: c.get(url).json(), clients))
        total = time.time() - t0
    finally:
        for c in clients:
            c.close()
    return total, res


def c_httpx_async(url, n):
    async def go():
        async with httpx.AsyncClient(limits=httpx.Limits(max_connections=n), timeout=30) as client:
            t0 = time.time()
            rs = await asyncio.gather(*[client.get(url) for _ in range(n)])
            return time.time() - t0, [r.json() for r in rs]
    box = []
    th = threading.Thread(target=lambda: box.append(asyncio.run(go())))
    th.start()
    th.join()
    return box[0]


CLIENTS = {"requests-threads": c_requests, "httpx-shared-threads": c_httpx_shared,
           "httpx-own-threads": c_httpx_own, "httpx-async": c_httpx_async}
out = {"python": sys.version.split()[0], "uvicorn": uvicorn.__version__, "httpx": httpx.__version__,
       "requests": requests.__version__, "reps": REPS, "rows": []}
for loop_kind in ("proactor", "selector"):
    server, th, base = start(loop_kind)
    for cname, fn in CLIENTS.items():
        for path, exp in (("/sync", {"mode": "sync"}), ("/async", {"mode": "async"})):
            for n in (40, 100, 200):
                times, ok = [], True
                for _ in range(REPS):
                    t, res = fn(base + path, n)
                    ok &= all(r == exp for r in res) and len(res) == n
                    times.append(t)
                    time.sleep(0.2)
                row = {"server_loop": loop_kind, "client": cname, "path": path, "n": n,
                       "median_s": round(statistics.median(times), 3), "min_s": round(min(times), 3),
                       "max_s": round(max(times), 3), "all_ok": ok}
                out["rows"].append(row)
                print(row, flush=True)
    server.should_exit = True
    th.join(15)
json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
