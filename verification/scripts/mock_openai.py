"""OpenAI 호환 '모의' 서버 — 로컬 호환 서버(LLM_BASE_URL) 경로의 코드 동작 시험용.

실제 언어 모델이 아니다. 응답 내용은 고정 문구이며, 노트북의 HTTP 요청·응답 처리·도구 호출 루프·
스트리밍·오류 처리(404/401/429) 경로가 동작하는지만 확인한다. 결과는 반드시 '모의 응답'으로 기록한다.

모델 이름으로 동작을 바꾼다:
  mock-ok        정상 응답
  mock-404       404 (모델 없음)
  mock-429-once  첫 호출만 429, 이후 정상
인증: Authorization: Bearer bad-key → 401
"""
import json, time, uuid
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, StreamingResponse

app = FastAPI()
STATE = {'calls': 0, 'by_model': {}, 'tool_calls': 0, 'stream_calls': 0, '429_sent': False,
         'prompt_chars': 0, 'max_out_tokens_requested': 0, 'calls_without_max_tokens': 0, 'choices_requested': 0}
TEXT = '모의 응답입니다. (로컬 OpenAI 호환 서버 시험용 — 실제 모델 출력이 아님)'
JSON_REPLY = {"score": 4, "reason": "모의 응답(로컬 호환 서버 시험용)", "winner": "A",
              "items": [{"question": "모의 질문", "answer": "모의 답", "context": "모의 근거"}],
              "faithful": True, "faithfulness": 1.0, "relevance": 1.0, "answer": "모의 응답",
              "summary": "모의 요약", "findings": ["모의 발견"], "conclusion": "모의 결론", "confidence": 0.5}


def dummy_args(schema):
    props = (schema or {}).get('properties', {})
    req = (schema or {}).get('required', list(props))
    out = {}
    for k in req:
        p = props.get(k, {})
        if 'enum' in p:
            out[k] = p['enum'][0]
        elif p.get('type') in ('number', 'integer'):
            out[k] = 1
        elif p.get('type') == 'boolean':
            out[k] = True
        elif p.get('type') == 'array':
            out[k] = []
        elif p.get('type') == 'object':
            out[k] = {}
        else:
            out[k] = '1+2' if 'expr' in k.lower() else '서울'
    return out


def usage(msgs, text):
    pt = sum(len(str(m.get('content') or '')) for m in msgs) // 2 + 1
    ct = len(text) // 2 + 1
    return {"prompt_tokens": pt, "completion_tokens": ct, "total_tokens": pt + ct}


def err(code, msg, etype):
    return JSONResponse(status_code=code, content={"error": {"message": msg, "type": etype, "code": etype}})


@app.get('/v1/models')
def models():
    return {"object": "list", "data": [{"id": m, "object": "model", "owned_by": "mock"} for m in ('mock-ok', 'mock-429-once')]}


@app.get('/stats')
def stats():
    return STATE


@app.post('/v1/chat/completions')
async def chat(req: Request):
    body = await req.json()
    STATE['calls'] += 1
    model = body.get('model', '')
    STATE['by_model'][model] = STATE['by_model'].get(model, 0) + 1
    if req.headers.get('authorization', '') == 'Bearer bad-key':
        return err(401, 'Incorrect API key provided (mock)', 'invalid_api_key')
    if model == 'mock-404':
        return err(404, f'The model `{model}` does not exist (mock)', 'model_not_found')
    if model == 'mock-429-once' and not STATE['429_sent']:
        STATE['429_sent'] = True
        return err(429, 'Rate limit reached (mock)', 'rate_limit_exceeded')
    msgs = body.get('messages', [])
    n = int(body.get('n') or 1)
    # 비용 추정용 계수 (실제 API 호출량의 상한을 가늠하는 데 쓴다)
    STATE['prompt_chars'] += sum(len(str(m.get('content') or '')) for m in msgs)
    mt = body.get('max_tokens') or body.get('max_completion_tokens')
    if mt:
        STATE['max_out_tokens_requested'] += int(mt) * n
    else:
        STATE['calls_without_max_tokens'] += 1
    STATE['choices_requested'] += n
    tools = body.get('tools')
    last_role = msgs[-1].get('role') if msgs else 'user'
    rid = 'chatcmpl-mock-' + uuid.uuid4().hex[:8]
    created = int(time.time())
    if tools and last_role != 'tool':
        STATE['tool_calls'] += 1
        fn = tools[0]['function']
        call = {"id": 'call_' + uuid.uuid4().hex[:8], "type": "function",
                "function": {"name": fn['name'], "arguments": json.dumps(dummy_args(fn.get('parameters')), ensure_ascii=False)}}
        msg = {"role": "assistant", "content": None, "tool_calls": [call]}
        return {"id": rid, "object": "chat.completion", "created": created, "model": model,
                "choices": [{"index": 0, "message": msg, "finish_reason": "tool_calls"}], "usage": usage(msgs, json.dumps(call))}
    wants_json = body.get('response_format', {}).get('type') == 'json_object' or any(
        'json' in str(m.get('content') or '').lower() for m in msgs)
    text = json.dumps(JSON_REPLY, ensure_ascii=False) if wants_json else TEXT
    if body.get('stream'):
        STATE['stream_calls'] += 1
        def gen():
            for i in range(0, len(text), 8):
                chunk = {"id": rid, "object": "chat.completion.chunk", "created": created, "model": model,
                         "choices": [{"index": 0, "delta": {"content": text[i:i + 8]}, "finish_reason": None}]}
                yield f'data: {json.dumps(chunk, ensure_ascii=False)}\n\n'
                time.sleep(0.01)
            end = {"id": rid, "object": "chat.completion.chunk", "created": created, "model": model,
                   "choices": [{"index": 0, "delta": {}, "finish_reason": "stop"}]}
            yield f'data: {json.dumps(end)}\n\n'
            yield 'data: [DONE]\n\n'
        return StreamingResponse(gen(), media_type='text/event-stream')
    choices = [{"index": i, "message": {"role": "assistant", "content": text}, "finish_reason": "stop"} for i in range(n)]
    return {"id": rid, "object": "chat.completion", "created": created, "model": model, "choices": choices,
            "usage": usage(msgs, text * n)}
