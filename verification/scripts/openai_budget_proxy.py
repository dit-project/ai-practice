"""OpenAI 실제 API 시험용 비용 상한 중계 서버 (127.0.0.1 전용)

- 실제 키는 이 프로세스만 .env 에서 읽는다. 노트북에는 아무 값의 OPENAI_API_KEY 와 OPENAI_BASE_URL(이 서버)만 준다.
  키·인증 헤더는 어떤 로그에도 쓰지 않는다.
- 허용 모델만 중계한다 (그 밖의 모델은 400). 종료·없는 모델 오류 안내 시험을 위해 llama-3.3-70b-versatile·gemini-2.0-flash 는
  OpenAI 로 그대로 보내 404 를 받게 한다 (토큰이 쓰이지 않음).
- 요청마다 최악의 비용(입력 글자 수 = 토큰 상한, 출력 = max_completion_tokens 또는 max_tokens × n, 없으면 모델 최대 출력)을
  미리 계산해 누적 비용 + 최악 비용이 상한을 넘으면 중계하지 않고 429(budget_cap) 를 돌려준다.
- 비용은 응답의 usage 로 계산한다: (입력 − 캐시) × 입력 단가 + 캐시 × 캐시 단가 + 출력(추론 포함) × 출력 단가.
  스트리밍은 stream_options.include_usage 를 붙여 usage 를 받되, 클라이언트가 요청하지 않았으면 usage 전용 마지막 조각은
  전달하지 않는다 (노트북이 받는 응답 형식은 그대로).
- 호출마다 메타데이터(모델·매개변수·상태·사용량·비용·지연 시간·응답 앞부분·호출 한도 헤더)를 JSONL 로 남긴다.

usage: CAP_USD=0.50 PROXY_LOG=proxy_log.jsonl ENV_FILE=<저장소>/.env python -m uvicorn openai_budget_proxy:app --port 8798
"""
import json
import os
import time
from pathlib import Path

import httpx
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, Response, StreamingResponse

UPSTREAM = "https://api.openai.com/v1"
CAP = float(os.environ.get("CAP_USD", "0.50"))
LOG = Path(os.environ.get("PROXY_LOG", "proxy_log.jsonl"))
# USD / 1M 토큰: (입력, 캐시 입력, 출력) — 2026-12-08 공식 가격표 (standard)
PRICE = {"gpt-4o-mini": (0.15, 0.075, 0.60), "gpt-6-luna": (0.10, 0.01, 0.50)}
MAX_OUT = {"gpt-4o-mini": 16384, "gpt-6-luna": 128000}       # 출력 상한을 주지 않은 호출의 최악값 (모델 최대 출력)
ALLOW = {"gpt-4o-mini", "gpt-4o-mini-2024-07-18", "gpt-6-luna", "llama-3.3-70b-versatile", "gemini-2.0-flash"}
RL_HEADERS = ("x-ratelimit-limit-requests", "x-ratelimit-limit-tokens", "x-ratelimit-remaining-requests",
              "x-ratelimit-remaining-tokens")


def _read_key():
    for ln in Path(os.environ["ENV_FILE"]).read_text(encoding="utf-8", errors="replace").splitlines():
        if ln.strip().startswith("OPENAI_API_KEY="):
            return ln.split("=", 1)[1].split(" #")[0].strip().strip('"').strip("'")
    raise SystemExit("OPENAI_API_KEY 없음")


KEY = _read_key()
STATE = {"calls": 0, "forwarded": 0, "refused_budget": 0, "refused_model": 0, "spent_usd": 0.0,
         "prompt_tokens": 0, "cached_tokens": 0, "completion_tokens": 0, "reasoning_tokens": 0, "by_model": {}}
# 다시 띄워도 상한이 이어지도록: 같은 기록 파일에 이미 쓴 비용을 더해 둔다
if LOG.exists():
    for _ln in LOG.read_text(encoding="utf-8").splitlines():
        try:
            _r = json.loads(_ln)
        except json.JSONDecodeError:
            continue
        STATE["spent_usd"] += float(_r.get("cost_usd") or 0) + float(_r.get("cost_usd_assumed_worst") or 0)
STATE["spent_before_restart_usd"] = round(STATE["spent_usd"], 8)
app = FastAPI()


KEYLIKE = __import__("re").compile(rb"sk-[A-Za-z0-9_\-\*\.]{3,}")


def redact(b):
    """오류 응답 본문의 키 형태 문자열(가려진 일부 포함)을 지운다 — 노트북 출력·기록에 키 조각이 남지 않게"""
    return KEYLIKE.sub(b"sk-<redacted>", b)


def base_model(model):
    for k in PRICE:
        if model == k or model.startswith(k + "-"):
            return k
    return None


def log(rec):
    rec["ts"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    with LOG.open("a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def account(model, usage):
    """usage → (기록용 dict, 비용)"""
    bm = base_model(model)
    pin, pcache, pout = PRICE.get(bm, (0.0, 0.0, 0.0))
    pt, ct = int(usage.get("prompt_tokens") or 0), int(usage.get("completion_tokens") or 0)
    cached = int(((usage.get("prompt_tokens_details") or {}).get("cached_tokens")) or 0)
    rt = int(((usage.get("completion_tokens_details") or {}).get("reasoning_tokens")) or 0)
    cost = ((pt - cached) * pin + cached * pcache + ct * pout) / 1e6
    STATE["spent_usd"] += cost
    for k, v in (("prompt_tokens", pt), ("cached_tokens", cached), ("completion_tokens", ct), ("reasoning_tokens", rt)):
        STATE[k] += v
    s = STATE["by_model"].setdefault(model, {"calls": 0, "prompt_tokens": 0, "cached_tokens": 0, "completion_tokens": 0,
                                             "reasoning_tokens": 0, "usd": 0.0})
    s["calls"] += 1
    s["prompt_tokens"] += pt
    s["cached_tokens"] += cached
    s["completion_tokens"] += ct
    s["reasoning_tokens"] += rt
    s["usd"] += cost
    return {"prompt_tokens": pt, "cached_tokens": cached, "completion_tokens": ct, "reasoning_tokens": rt,
            "cost_usd": round(cost, 8)}, cost


@app.get("/proxy/stats")
def stats():
    return {**STATE, "cap_usd": CAP}


async def _get(path, query):
    t0 = time.time()
    async with httpx.AsyncClient(timeout=60) as c:
        r = await c.get(UPSTREAM + path, params=query, headers={"Authorization": f"Bearer {KEY}"})
    content = r.content if r.status_code == 200 else redact(r.content)
    err = {}
    if r.status_code != 200:
        try:
            err = json.loads(content).get("error") or {}
        except Exception:
            err = {}
        if isinstance(err, str):          # 일부 엔드포인트는 error 를 문자열로 준다
            err = {"message": err}
    log({"endpoint": "GET " + path, "status": r.status_code, "seconds": round(time.time() - t0, 3),
         **({"error_type": err.get("type"), "error_code": err.get("code"), "error_message": str(err.get("message"))[:240]} if err else {})})
    return Response(content=content, status_code=r.status_code, media_type="application/json")


@app.get("/v1/models")
async def models(req: Request):
    return await _get("/models", dict(req.query_params))


@app.get("/v1/models/{model_id:path}")
async def model_get(model_id: str, req: Request):
    return await _get("/models/" + model_id, dict(req.query_params))


@app.get("/v1/organization/costs")
async def org_costs(req: Request):
    return await _get("/organization/costs", dict(req.query_params))


@app.post("/v1/chat/completions")
async def chat(req: Request):
    body = await req.json()
    STATE["calls"] += 1
    model = str(body.get("model", ""))
    meta = {"endpoint": "POST /chat/completions", "model": model, "stream": bool(body.get("stream")), "n": body.get("n"),
            "temperature": body.get("temperature"), "top_p": body.get("top_p"), "max_tokens": body.get("max_tokens"),
            "max_completion_tokens": body.get("max_completion_tokens"), "reasoning_effort": body.get("reasoning_effort"),
            "response_format": (body.get("response_format") or {}).get("type"), "tools": len(body.get("tools") or []),
            "messages": len(body.get("messages") or [])}
    if model not in ALLOW:
        STATE["refused_model"] += 1
        log({**meta, "status": 400, "refused": "model_not_allowed"})
        return JSONResponse(status_code=400, content={"error": {"message": f"verification proxy: model '{model}' not allowed",
                                                                "type": "invalid_request_error", "code": "model_not_allowed"}})
    bm = base_model(model)
    pin, _, pout = PRICE.get(bm, (0.0, 0.0, 0.0))
    in_chars = sum(len(json.dumps(m.get("content"), ensure_ascii=False)) for m in body.get("messages") or []) \
        + len(json.dumps(body.get("tools") or [], ensure_ascii=False))
    out_cap = (body.get("max_completion_tokens") or body.get("max_tokens") or MAX_OUT.get(bm, 16384)) * int(body.get("n") or 1)
    worst = (in_chars * pin + out_cap * pout) / 1e6
    if STATE["spent_usd"] + worst > CAP:
        STATE["refused_budget"] += 1
        log({**meta, "status": 429, "refused": "budget_cap", "worst_usd": round(worst, 6), "spent_usd": round(STATE["spent_usd"], 6)})
        return JSONResponse(status_code=429, content={"error": {"message": "verification budget cap reached",
                                                                "type": "budget_cap", "code": "budget_cap"}})
    STATE["forwarded"] += 1
    headers = {"Authorization": f"Bearer {KEY}", "Content-Type": "application/json"}
    t0 = time.time()
    if body.get("stream"):
        client_wants_usage = bool((body.get("stream_options") or {}).get("include_usage"))
        fwd = {**body, "stream_options": {**(body.get("stream_options") or {}), "include_usage": True}}
        STATE["spent_usd"] += worst          # 응답을 다 읽을 때까지 최악값을 잡아 둔다
        client = httpx.AsyncClient(timeout=180)
        upstream = await client.send(client.build_request("POST", UPSTREAM + "/chat/completions", headers=headers, json=fwd), stream=True)
        rl = {h: upstream.headers.get(h) for h in RL_HEADERS if upstream.headers.get(h)}

        st = {"buf": b"", "content": [], "usage": None, "chunks": 0, "raw": [], "logged": False}

        def finish(note=None):
            """기록은 한 번만 — 클라이언트가 [DONE] 을 받고 곧바로 연결을 끊어 생성기가 취소되어도 남긴다 (finally 에서 부른다)"""
            if st["logged"]:
                return
            st["logged"] = True
            STATE["spent_usd"] -= worst
            rec = {**meta, "status": upstream.status_code, "seconds": round(time.time() - t0, 3), "stream_chunks": st["chunks"],
                   "stream_chars": len("".join(st["content"])), "excerpt": "".join(st["content"])[:80], **({"ratelimit": rl} if rl else {})}
            if note:
                rec["note"] = note
            if st["usage"]:
                u, _ = account(model, st["usage"])
                rec.update(u)
            elif upstream.status_code == 200:
                STATE["spent_usd"] += worst       # usage 를 못 받았으면 최악값으로 남긴다
                rec["cost_usd_assumed_worst"] = round(worst, 6)
            else:
                try:
                    err = (json.loads(redact(b"".join(st["raw"]))).get("error") or {})
                except Exception:
                    err = {}
                rec.update({"error_type": err.get("type"), "error_code": err.get("code"), "error_message": str(err.get("message"))[:200]})
            rec["spent_usd"] = round(STATE["spent_usd"], 6)
            log(rec)

        async def gen():
            completed = False
            try:
                async for b in upstream.aiter_bytes():
                    if upstream.status_code != 200:
                        st["raw"].append(b)
                        continue
                    st["buf"] += b
                    while b"\n\n" in st["buf"]:
                        ev, st["buf"] = st["buf"].split(b"\n\n", 1)
                        line = ev.decode("utf-8", errors="replace").strip()
                        if line.startswith("data: {"):
                            try:
                                obj = json.loads(line[6:])
                            except json.JSONDecodeError:
                                obj = None
                            if obj is not None:
                                if obj.get("usage"):
                                    st["usage"] = obj["usage"]
                                if obj.get("choices"):
                                    st["chunks"] += 1
                                    st["content"].append((obj["choices"][0].get("delta") or {}).get("content") or "")
                                elif obj.get("usage") and not client_wants_usage:
                                    continue          # usage 전용 마지막 조각은 클라이언트에 넘기지 않는다
                        yield ev + b"\n\n"
                if st["buf"]:
                    yield st["buf"]
                if st["raw"]:
                    yield redact(b"".join(st["raw"]))
                completed = True
            finally:
                finish(None if completed else "client closed before stream end")
                try:
                    await upstream.aclose()
                    await client.aclose()
                except BaseException:
                    pass

        return StreamingResponse(gen(), status_code=upstream.status_code, media_type="text/event-stream")
    async with httpx.AsyncClient(timeout=300) as c:
        r = await c.post(UPSTREAM + "/chat/completions", headers=headers, json=body)
    rec = {**meta, "status": r.status_code, "seconds": round(time.time() - t0, 3)}
    rl = {h: r.headers.get(h) for h in RL_HEADERS if r.headers.get(h)}
    if rl:
        rec["ratelimit"] = rl
    content = r.content if r.status_code == 200 else redact(r.content)
    try:
        j = json.loads(content)
    except Exception:
        j = {}
    if r.status_code == 200:
        u, _ = account(model, j.get("usage") or {})
        ch = j.get("choices") or [{}]
        msg = ch[0].get("message") or {}
        rec.update({**u, "spent_usd": round(STATE["spent_usd"], 6), "choices": len(ch), "finish_reason": ch[0].get("finish_reason"),
                    "finish_reasons": [c.get("finish_reason") for c in ch], "tool_calls": len(msg.get("tool_calls") or []),
                    "tool_names": [t.get("function", {}).get("name") for t in (msg.get("tool_calls") or [])],
                    "content_chars": len(msg.get("content") or ""), "excerpt": (msg.get("content") or "")[:80],
                    "returned_model": j.get("model")})
    else:
        err = j.get("error") or {}
        rec.update({"error_type": err.get("type"), "error_code": err.get("code"), "error_param": err.get("param"),
                    "error_message": str(err.get("message"))[:240]})
    log(rec)
    return Response(content=content, status_code=r.status_code, media_type="application/json")
