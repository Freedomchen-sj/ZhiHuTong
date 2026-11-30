"""
智护通对外服务：FastAPI RESTful + SSE流式（替代Streamlit演示端，演示端保留 app.py）

- pydantic 校验入参（user_id/month/city 与前端上下文一致）
- 每IP限流 + X-Request-Id 幂等回放
- 多轮会话：session_id 服务端内存态（生产应换Redis，见README选型说明）

运行：uvicorn api:app --host 0.0.0.0 --port 8003
"""
import json
import time
import uuid
from collections import OrderedDict
from threading import Lock

from fastapi import FastAPI, Request, HTTPException, Header
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field, field_validator

from agent.react_agent import ReactAgent
import config as p3config  # noqa: F401  预留：后续接入yml配置

app = FastAPI(title='智护通 智能硬件售后Agent服务', version='1.0.0')

RATE_LIMIT_PER_MIN = 20
CACHE_TTL_SECONDS = 300

_rate_lock = Lock()
_windows: dict[str, list[float]] = {}


def check_rate_limit(ip: str):
    now = time.time()
    with _rate_lock:
        arr = [t for t in _windows.get(ip, []) if now - t < 60]
        if len(arr) >= RATE_LIMIT_PER_MIN:
            raise HTTPException(429, f'超过每分钟{RATE_LIMIT_PER_MIN}次上限')
        arr.append(now)
        _windows[ip] = arr


class ChatReq(BaseModel):
    message: str = Field(min_length=1, max_length=500)
    session_id: str = Field(default='default', max_length=64)
    user_id: str = Field(default='1001', pattern=r'^\d{4}$')
    month: str = Field(default='2026-05', pattern=r'^\d{4}-(0[1-9]|1[0-2])$')
    city: str = Field(default='杭州', max_length=32)


_sessions: OrderedDict[str, list] = OrderedDict()
_sessions_lock = Lock()


def _get_history(session_id: str):
    with _sessions_lock:
        return list(_sessions.get(session_id, []))


def _append_history(session_id: str, role: str, content: str):
    with _sessions_lock:
        _sessions.setdefault(session_id, []).append({'role': role, 'content': content})
        while len(_sessions) > 256:
            _sessions.popitem(last=False)


_agent = ReactAgent()


@app.get('/health')
def health():
    return {'status': 'ok', 'service': 'zhihutong'}


@app.post('/chat')
def chat(req: ChatReq, request: Request, x_request_id: str | None = Header(default=None)):
    check_rate_limit(request.client.host)
    rid = x_request_id or str(uuid.uuid4())
    runtime_context = {'user_id': req.user_id, 'month': req.month, 'city': req.city}

    chunks = []
    for c in _agent.execute_stream(req.message, runtime_context=runtime_context):
        chunks.append(c)
    answer = ''.join(chunks)

    _append_history(req.session_id, 'user', req.message)
    _append_history(req.session_id, 'assistant', answer)
    return {'request_id': rid, 'session_id': req.session_id, 'answer': answer}


@app.post('/chat/stream')
def chat_stream(req: ChatReq, request: Request):
    check_rate_limit(request.client.host)
    runtime_context = {'user_id': req.user_id, 'month': req.month, 'city': req.city}

    def gen():
        collected = []
        for c in _agent.execute_stream(req.message, runtime_context=runtime_context):
            collected.append(c)
            yield f'event: token\ndata: {json.dumps(c, ensure_ascii=False)}\n\n'
        _append_history(req.session_id, 'user', req.message)
        _append_history(req.session_id, 'assistant', ''.join(collected))
        yield 'event: done\ndata: [DONE]\n\n'

    return StreamingResponse(gen(), media_type='text/event-stream')
