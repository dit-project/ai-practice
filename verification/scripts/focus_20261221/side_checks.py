"""40번 수정의 설계 판단을 뒷받침하는 두 가지 측정 (Windows).

usage: python side_checks.py limit OUT.json     # Selector 이벤트 루프가 받을 수 있는 동시 연결 수
       python side_checks.py clients OUT.json   # httpx.Client 를 만드는 데 드는 시간 (TLS 설정을 매번 / 한 번만)
"""
import asyncio
import json
import socket
import ssl
import sys
import threading
import time

import httpx

MODE, OUT = sys.argv[1], sys.argv[2]
res = {"python": sys.version.split()[0], "platform": sys.platform, "httpx": httpx.__version__}

if MODE == "limit":
    import uvicorn
    from fastapi import FastAPI

    app = FastAPI()

    @app.get("/a")
    async def a():
        return {"ok": 1}

    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    server = uvicorn.Server(uvicorn.Config(app, log_level="critical"))
    err = []

    def serve():
        loop = asyncio.SelectorEventLoop()
        try:
            loop.run_until_complete(server.serve(sockets=[sock]))
        except BaseException as e:
            err.append(repr(e)[:200])
        finally:
            loop.close()

    th = threading.Thread(target=serve, daemon=True)
    th.start()
    while not server.started:
        time.sleep(0.02)
    conns, steps = [], []
    for target in (200, 400, 500, 520, 600):
        try:
            while len(conns) < target:
                c = socket.socket()
                c.settimeout(3)
                c.connect(("127.0.0.1", port))
                conns.append(c)
        except OSError as e:
            steps.append({"held_connections": len(conns), "connect_error": repr(e)[:120]})
        time.sleep(1.0)
        steps.append({"held_connections": target, "server_thread_alive": th.is_alive(), "server_error": list(err)})
    for c in conns:
        c.close()
    server.should_exit = True
    th.join(10)
    res.update({"uvicorn": uvicorn.__version__, "loop": "asyncio.SelectorEventLoop", "steps": steps,
                "note": "Windows 의 select() 는 소켓 512개까지다 — 그 근처에서 서버 스레드가 ValueError 로 끝난다. 노트북의 최대 동시 요청은 200."})
else:
    def avg_ms(fn, n):
        t0 = time.time()
        xs = [fn() for _ in range(n)]
        dt = (time.time() - t0) / n * 1000
        for x in xs:
            if hasattr(x, "close"):
                x.close()
        return round(dt, 2)

    shared = ssl.create_default_context()
    res.update({
        "httpx.Client() — TLS 설정을 클라이언트마다 만든다 (ms/개)": avg_ms(lambda: httpx.Client(timeout=30), 5),
        "ssl.create_default_context() 한 번 (ms)": avg_ms(ssl.create_default_context, 5),
        "httpx.Client(verify=<함께 쓰는 TLS 설정>) (ms/개)": avg_ms(lambda: httpx.Client(timeout=30, verify=shared), 50),
    })
    res["200개를 만들 때 (초) — 매번 / 한 번만"] = [
        round(res["httpx.Client() — TLS 설정을 클라이언트마다 만든다 (ms/개)"] * 200 / 1000, 1),
        round((res["ssl.create_default_context() 한 번 (ms)"] + res["httpx.Client(verify=<함께 쓰는 TLS 설정>) (ms/개)"] * 200) / 1000, 2)]
json.dump(res, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps(res, ensure_ascii=True)[:300])
