"""OpenAI 모델 호환성 확인 (비용 상한 중계 서버 경유) — gpt-4o-mini 와 대체 후보 gpt-6-luna 비교

usage: python -X utf8 openai_compat_probe.py BASE_URL OUT.json [--auth-only]
- --auth-only : 최소 호출 1회로 인증만 확인 (실패하면 오류 종류를 나눠 보여 준다)
- 시험: 모델 조회 · 기본 호출 · temperature/top_p/n/max_tokens/max_completion_tokens · JSON 모드 · 구조화 출력(json_schema strict, 스키마 검사)
        · 스트리밍 · 도구 호출(인자 JSON 파싱 → 도구 실행 결과 전달 → 최종 답) · gpt-6-luna 의 reasoning_effort 별 동작
        · 실제 제공처 오류: 없는/종료 모델 404, 잘못된 키 401(가짜 키로 직접 호출 — 실제 키는 쓰지 않음), 청구 정보 조회 권한
- 출력에는 키를 쓰지 않는다. 오류 메시지의 키 형태 문자열은 지운다.
"""
import json
import re
import sys
import time

from openai import OpenAI

BASE, OUT = sys.argv[1], sys.argv[2]
AUTH_ONLY = "--auth-only" in sys.argv
client = OpenAI(api_key="proxy-dummy", base_url=BASE, max_retries=0, timeout=180)
KEYLIKE = re.compile(r"sk-[A-Za-z0-9_\-\*\.]{3,}")
PRICE = {"gpt-4o-mini": (0.15, 0.075, 0.60), "gpt-6-luna": (0.10, 0.01, 0.50)}
TOOLS = [{"type": "function", "function": {
    "name": "get_weather", "description": "도시의 현재 날씨를 알려준다",
    "parameters": {"type": "object", "properties": {"city": {"type": "string", "description": "도시 이름"}}, "required": ["city"]}}}]
MSG = [{"role": "user", "content": "인공지능을 한 문장으로 설명해 주세요."}]
JSON_MSG = [{"role": "user", "content": '다음을 JSON 으로만 답하라: {"score": 1~5 정수, "reason": 한 문장}. 평가 대상: "RAG 는 검색으로 환각을 줄인다."'}]
SCHEMA = {"type": "json_schema", "json_schema": {"name": "evaluation", "strict": True, "schema": {
    "type": "object", "properties": {"score": {"type": "integer", "minimum": 1, "maximum": 5}, "reason": {"type": "string"}},
    "required": ["score", "reason"], "additionalProperties": False}}}
results = []


def clean(s):
    return KEYLIKE.sub("sk-<redacted>", str(s))


def usage_of(u, model):
    if not u:
        return None, None
    pt, ct = u.prompt_tokens, u.completion_tokens
    cached = getattr(getattr(u, "prompt_tokens_details", None), "cached_tokens", None) or 0
    rt = getattr(getattr(u, "completion_tokens_details", None), "reasoning_tokens", None) or 0
    pin, pc, pout = PRICE.get(model, (0, 0, 0))
    return ({"prompt": pt, "cached": cached, "completion": ct, "reasoning": rt},
            round(((pt - cached) * pin + cached * pc + ct * pout) / 1e6, 8))


def record(model, name, kw, fn):
    rec = {"model": model, "test": name,
           "params": {k: (v if k not in ("messages", "tools", "response_format") else
                          (len(v) if k != "response_format" else v.get("type"))) for k, v in kw.items()}}
    t0 = time.time()
    try:
        fn(rec)
    except Exception as e:
        body = getattr(e, "body", None) or {}
        err = body.get("error", body) if isinstance(body, dict) else {}
        err = err if isinstance(err, dict) else {}
        rec.update(ok=False, error_type=type(e).__name__, status=getattr(e, "status_code", None),
                   error_code=err.get("code"), error_param=err.get("param"), error=clean(e)[:300])
    rec["seconds"] = round(time.time() - t0, 2)
    results.append(rec)
    tag = rec.get("finish_reason") or "" if rec.get("ok") else f"{rec.get('status')} {rec.get('error_code')}"
    print(f"[{'OK' if rec.get('ok') else 'NG'}] {model:24s} {name:44s} {tag} {(rec.get('content') or rec.get('error') or '')[:60]!r}")
    return rec


def chat(model, name, check=None, **kw):
    def fn(rec):
        if kw.get("stream"):
            chunks, text = 0, ""
            for ch in client.chat.completions.create(model=model, **kw):
                chunks += 1
                if ch.choices and ch.choices[0].delta and ch.choices[0].delta.content:
                    text += ch.choices[0].delta.content
            rec.update(ok=bool(text), chunks=chunks, content=text[:160])
            return
        r = client.chat.completions.create(model=model, **kw)
        c0 = r.choices[0]
        u, cost = usage_of(r.usage, model)
        rec.update(ok=True, choices=len(r.choices), finish_reason=c0.finish_reason,
                   finish_reasons=[c.finish_reason for c in r.choices], content=(c0.message.content or "")[:200],
                   contents=[(c.message.content or "")[:80] for c in r.choices] if len(r.choices) > 1 else None,
                   tool_calls=[(t.function.name, t.function.arguments) for t in (c0.message.tool_calls or [])],
                   usage=u, cost_usd=cost, returned_model=r.model,
                   response_fields=sorted(k for k, v in r.model_dump().items() if v is not None))
        if check:
            check(rec, r)
    return record(model, name, kw, fn)


def check_json(rec, r):
    try:
        obj = json.loads(r.choices[0].message.content or "")
        rec["json_ok"] = isinstance(obj, dict)
        rec["json_parsed"] = obj
        rec["schema_ok"] = (isinstance(obj, dict) and set(obj) == {"score", "reason"} and isinstance(obj.get("score"), int)
                            and 1 <= obj["score"] <= 5 and isinstance(obj.get("reason"), str))
    except Exception as e:
        rec["json_ok"] = False
        rec["schema_ok"] = False
        rec["json_error"] = repr(e)[:100]
    if not rec["json_ok"]:
        rec["ok"] = False


def check_nonempty(rec, r):
    if not (r.choices[0].message.content or "").strip():
        rec["ok"] = False
        rec["empty_content"] = True


def check_n2(rec, r):
    if len(r.choices) != 2 or not all((c.message.content or "").strip() for c in r.choices):
        rec["ok"] = False


def agent_loop(model, name, **extra):
    """도구 호출 → 인자 파싱 → 도구 실행 → 결과 전달 → 최종 답 (2회 호출)"""
    def fn(rec):
        msgs = [{"role": "user", "content": "서울 날씨 알려줘"}]
        r1 = client.chat.completions.create(model=model, messages=msgs, tools=TOOLS, **extra)
        u1, c1 = usage_of(r1.usage, model)
        tc = r1.choices[0].message.tool_calls or []
        rec.update(step1_finish=r1.choices[0].finish_reason, tool_calls=[(t.function.name, t.function.arguments) for t in tc],
                   usage_step1=u1, cost_usd=c1)
        if not tc:
            rec.update(ok=False, content=(r1.choices[0].message.content or "")[:160], reason="도구를 부르지 않음")
            return
        args = json.loads(tc[0].function.arguments)
        rec["args_parsed"] = args
        result = {"city": args.get("city"), "weather": "맑음", "temp_c": 3}
        msgs += [r1.choices[0].message.model_dump(exclude_none=True),
                 {"role": "tool", "tool_call_id": tc[0].id, "content": json.dumps(result, ensure_ascii=False)}]
        r2 = client.chat.completions.create(model=model, messages=msgs, tools=TOOLS, **extra)
        u2, c2 = usage_of(r2.usage, model)
        final = r2.choices[0].message.content or ""
        used = "맑" in final or "3" in final
        rec.update(ok=bool(final.strip()) and used, finish_reason=r2.choices[0].finish_reason, content=final[:200],
                   usage_step2=u2, cost_usd=round((c1 or 0) + (c2 or 0), 8), used_tool_result=used)
    return record(model, name, extra, fn)


def retrieve(model):
    def fn(rec):
        m = client.models.retrieve(model)
        rec.update(ok=True, content=f"id={m.id} owned_by={getattr(m, 'owned_by', None)} created={getattr(m, 'created', None)}",
                   model_id=m.id)
    return record(model, "models.retrieve (접근 확인)", {}, fn)


if AUTH_ONLY:
    rec = chat("gpt-4o-mini", "auth check (최소 호출)", messages=[{"role": "user", "content": "ping"}], max_tokens=5)
    if not rec.get("ok"):
        code = rec.get("error_code")
        kinds = {"invalid_api_key": "잘못된 API 키", "expired_secret_key": "만료된 키", "account_deactivated": "계정 비활성",
                 "insufficient_quota": "결제·크레딧 부족", "model_not_found": "모델 접근 권한 없음 또는 없는 모델",
                 "rate_limit_exceeded": "호출 한도", "unsupported_country_region_territory": "지역 제한"}
        print("인증 실패 분류:", rec.get("status"), code, "→", kinds.get(code, "기타 — 오류 내용 확인"))
    json.dump({"date": time.strftime("%Y-%m-%d %H:%M"), "results": results}, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    sys.exit(0 if rec.get("ok") else 1)

if "--luna-round2" in sys.argv:
    # 1차에서 gpt-6-luna 는 max_tokens 를 거부했다(400 unsupported_parameter, param=max_tokens).
    # 같은 기능을 max_completion_tokens 로 다시 시험해 나머지 매개변수·기능의 지원 여부를 가린다.
    m = "gpt-6-luna"
    for eff in (None, "none", "low"):
        e = {"reasoning_effort": eff} if eff else {}
        tag = f" [effort={eff or '기본 medium'}]"
        chat(m, "temperature=0.7" + tag, check=check_nonempty, messages=MSG, temperature=0.7, max_completion_tokens=200, **e)
        chat(m, "top_p=0.9" + tag, check=check_nonempty, messages=MSG, top_p=0.9, max_completion_tokens=200, **e)
        chat(m, "n=2 + temperature=1.0" + tag, check=check_n2, messages=MSG, n=2, temperature=1.0, max_completion_tokens=200, **e)
        chat(m, "n=2 (temperature 없음)" + tag, check=check_n2, messages=MSG, n=2, max_completion_tokens=200, **e)
        chat(m, "JSON 모드" + tag, check=check_json, messages=JSON_MSG, response_format={"type": "json_object"},
             max_completion_tokens=300, **e)
        chat(m, "구조화 출력 json_schema strict" + tag, check=check_json, messages=JSON_MSG, response_format=SCHEMA,
             max_completion_tokens=300, **e)
        chat(m, "스트리밍" + tag, messages=MSG, stream=True, max_completion_tokens=200, **e)
        agent_loop(m, "도구 호출 → 결과 전달 → 최종 답" + tag, max_completion_tokens=400, **e)
        chat(m, "작은 max_completion_tokens=30" + tag, check=check_nonempty, messages=MSG, max_completion_tokens=30, **e)
    json.dump({"date": time.strftime("%Y-%m-%d %H:%M"), "results": results}, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    tot = sum(r.get("cost_usd") or 0 for r in results)
    print("round2 calls:", len(results), "ok:", sum(1 for r in results if r.get("ok")), f"usage-based cost ${tot:.6f}")
    sys.exit(0)
if "--costs-only" in sys.argv:
    def fn_costs2(rec):
        r = client.get("/organization/costs", cast_to=object, options={"params": {"start_time": int(time.time()) - 86400}})
        rec.update(ok=True, content=str(r)[:200])
    record("-", "청구 정보 조회 (/organization/costs)", {}, fn_costs2)
    json.dump({"date": time.strftime("%Y-%m-%d %H:%M"), "results": results}, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    sys.exit(0)

for m in ("gpt-4o-mini", "gpt-6-luna"):
    retrieve(m)
    chat(m, "기본 호출 (매개변수 없음)", check=check_nonempty, messages=MSG)
    chat(m, "temperature=0.7 + max_tokens=80", check=check_nonempty, messages=MSG, temperature=0.7, max_tokens=80)
    chat(m, "max_completion_tokens=80", check=check_nonempty, messages=MSG, max_completion_tokens=80)
    chat(m, "top_p=0.9 + max_tokens=80", check=check_nonempty, messages=MSG, top_p=0.9, max_tokens=80)
    chat(m, "n=2 + temperature=1.0 + max_tokens=60", check=check_n2, messages=MSG, n=2, max_tokens=60, temperature=1.0)
    chat(m, "JSON 모드 (json_object)", check=check_json, messages=JSON_MSG, response_format={"type": "json_object"},
         max_tokens=120, temperature=0)
    chat(m, "구조화 출력 (json_schema strict)", check=check_json, messages=JSON_MSG, response_format=SCHEMA, max_tokens=200)
    chat(m, "스트리밍 + max_tokens=60", messages=MSG, stream=True, max_tokens=60)
    agent_loop(m, "도구 호출 → 결과 전달 → 최종 답 (기본)", max_tokens=300, temperature=0)
    if m == "gpt-6-luna":
        for eff in ("none", "low"):
            agent_loop(m, f"도구 호출 → 최종 답 (reasoning_effort={eff})", max_tokens=300, reasoning_effort=eff)
        chat(m, "작은 max_tokens=30 (기본 추론 medium)", check=check_nonempty, messages=MSG, max_tokens=30)
        chat(m, "작은 max_tokens=30 + reasoning_effort=none", check=check_nonempty, messages=MSG, max_tokens=30, reasoning_effort="none")
        chat(m, "temperature=0.7 + reasoning_effort=none", check=check_nonempty, messages=MSG, temperature=0.7, max_tokens=80,
             reasoning_effort="none")
        chat(m, "top_p=0.9 + reasoning_effort=none", check=check_nonempty, messages=MSG, top_p=0.9, max_tokens=80, reasoning_effort="none")
        chat(m, "n=2 + temperature=1.0 + reasoning_effort=none", check=check_n2, messages=MSG, n=2, max_tokens=60, temperature=1.0,
             reasoning_effort="none")
        chat(m, "JSON 모드 + reasoning_effort=none", check=check_json, messages=JSON_MSG, response_format={"type": "json_object"},
             max_tokens=120, temperature=0, reasoning_effort="none")
        chat(m, "구조화 출력 + reasoning_effort=none", check=check_json, messages=JSON_MSG, response_format=SCHEMA, max_tokens=200,
             reasoning_effort="none")
        chat(m, "스트리밍 + reasoning_effort=none", messages=MSG, stream=True, max_tokens=60, reasoning_effort="none")
        chat(m, "max_completion_tokens=80 + reasoning_effort=low", check=check_nonempty, messages=MSG, max_completion_tokens=80,
             reasoning_effort="low")
# 실제 제공처 오류 응답
for name in ("llama-3.3-70b-versatile", "gemini-2.0-flash"):
    chat(name, "종료·다른 제공처 모델 이름 → 404", messages=MSG, max_tokens=20)
bad = OpenAI(api_key="sk-invalid-key-for-verification", max_retries=0, timeout=60)   # 실제 키가 아닌 가짜 키로 직접 호출


def fn401(rec):
    bad.chat.completions.create(model="gpt-4o-mini", messages=MSG, max_tokens=5)
    rec.update(ok=False, note="가짜 키가 받아들여졌다 (예상 밖)")


record("gpt-4o-mini", "잘못된 키 → 401 (가짜 키, 직접 호출)", {}, fn401)


def fn_costs(rec):
    r = client.get("/organization/costs", cast_to=object, options={"params": {"start_time": int(time.time()) - 86400}})
    rec.update(ok=True, content=str(r)[:200])


record("-", "청구 정보 조회 (/organization/costs)", {}, fn_costs)
json.dump({"base_url": "local budget proxy → api.openai.com", "date": time.strftime("%Y-%m-%d %H:%M"), "results": results},
          open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
tot = sum(r.get("cost_usd") or 0 for r in results)
print("probe calls:", len(results), "ok:", sum(1 for r in results if r.get("ok")), f"usage-based cost ${tot:.6f}")
