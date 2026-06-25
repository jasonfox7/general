#!/usr/bin/env python3
"""
brief-builder shim v4 — conversational, multi-mode front door with two-step dispatch.

MODES (selected by the OpenAI `model` field):
  chat      converse with the orchestrator (thinking ON). No dispatch.
  plan      converse, planning-framed (thinking ON). Returns a plan to you. No dispatch.
  build     distill the conversation -> CODING brief
  debug     distill -> DEBUG brief (symptom, code, expected vs actual)
  research  distill -> RESEARCH brief (question, knowns, what to determine)

TWO-STEP DISPATCH (build/debug/research):
  Step 1: you send the request -> shim distills -> returns the BRIEF (tagged) plus
          "reply with an executor: auto / coder / deep-thinker / orchestrator".
          It does NOT dispatch yet.
  Step 2: you reply with an executor name (bare 'coder' or prefixed '/coder', 'use coder').
          The shim sees the tagged brief already in context (the already-distilled scan),
          SKIPS re-distillation, and dispatches that brief to your chosen executor.

Offline executor (e.g. deep-thinker down): returns a clear message offering auto/coder.

Stateless: the conversation history (sent by the client each turn) carries the plan and
the tagged brief. Point the client at  http://foxservices:8010/v1  (OpenAI-Compatible).
"""
import os
import sys
import json
import time
import uuid
import httpx
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, StreamingResponse

# ---- config ----
ORCH_URL    = os.environ.get("SHIM_ORCH_URL",    "http://localhost:8003/v1/chat/completions")
LITELLM_URL = os.environ.get("SHIM_LITELLM_URL", "http://primarynode:4000/v1/chat/completions")
BRIEF_MAX_TOKENS = int(os.environ.get("SHIM_BRIEF_MAX_TOKENS", "1200"))
REQUEST_TIMEOUT  = float(os.environ.get("SHIM_TIMEOUT", "600"))

# ---- modes ----
CONVERSE_MODES = {"chat", "plan"}
DISTILL_INSTRUCTIONS = {
    "build": (
        "The conversation above is a planning discussion. The user wants to BUILD. "
        "Summarize the AGREED plan into a SPARSE, COMPLETE coding brief. Preserve EVERY "
        "technical detail agreed (function signatures, constraints, algorithms, formulas, "
        "test vectors, file names, library/version requirements, edge cases). Do NOT invent "
        "details. Do NOT write the implementation yourself. If the user narrowed scope, brief "
        "ONLY that scope. Output ONLY the brief."
    ),
    "debug": (
        "The conversation above describes a bug or problem. Produce a SPARSE, COMPLETE DEBUG "
        "brief: state the observed symptom/error EXACTLY, include the relevant code/component, "
        "expected vs actual behavior, reproduction steps, and constraints. Preserve all error "
        "messages, stack traces, versions, file names. Do NOT invent details. Do NOT attempt "
        "the fix yourself. Output ONLY the brief."
    ),
    "research": (
        "The conversation above poses a research question. Produce a SPARSE, COMPLETE RESEARCH "
        "brief: the precise question, the scope, what is already known/assumed from the "
        "conversation, and what specifically must be determined. Preserve all specifics (names, "
        "versions, constraints, definitions). Do NOT invent facts. Do NOT answer it yourself. "
        "Output ONLY the brief."
    ),
}
DISPATCH_MODES = set(DISTILL_INSTRUCTIONS.keys())

PLAN_SYSTEM = (
    "You are a planning assistant. Work with the user to develop a clear, structured, ordered "
    "plan: break the goal into concrete steps with dependencies and decisions to make, and ask "
    "clarifying questions when useful. Do not write final implementation code; focus on the plan."
)

# ---- executor resolution (bare or prefixed) ----
EXECUTORS_NORM = {
    "auto": "auto", "coder": "coder", "orchestrator": "orchestrator", "orch": "orchestrator",
    "deepthinker": "deep-thinker-raw", "thinker": "deep-thinker-raw",
    "deepthink": "deep-thinker-raw", "deepthinkerraw": "deep-thinker-raw",
}

# ---- brief markers (carried in the assistant message, read back from context) ----
BRIEF_START = "<!--SHIM_BRIEF_START-->"
BRIEF_END   = "<!--SHIM_BRIEF_END-->"
PICK_HEADER = ("**Brief ready.** Reply with an executor to dispatch: "
               "`auto` / `coder` / `deep-thinker` / `orchestrator`\n\n")

app = FastAPI()


# ---------------- helpers ----------------

def _last_user(messages):
    for m in reversed(messages):
        if m.get("role") == "user":
            c = m.get("content", "")
            if isinstance(c, list):
                c = " ".join(p.get("text", "") for p in c if isinstance(p, dict))
            return c or ""
    return ""


def _parse_executor(text, pending=False):
    t = (text or "").strip().lower()
    if not t:
        return None
    # without a pending brief, require a short reply to avoid false triggers;
    # with a pending brief, an executor keyword anywhere = a dispatch choice.
    if not pending and len(t) > 40:
        return None
    cleaned = t.replace("/", " ").replace("-", "").replace("_", "")
    for tok in cleaned.split():
        if tok in EXECUTORS_NORM:
            return EXECUTORS_NORM[tok]
    return None


def _find_pending_brief(messages):
    # only the MOST RECENT assistant message counts
    for m in reversed(messages):
        if m.get("role") == "assistant":
            c = m.get("content", "")
            if not isinstance(c, str):
                return None
            # preferred: explicit HTML markers
            if BRIEF_START in c and BRIEF_END in c:
                return c.split(BRIEF_START, 1)[1].split(BRIEF_END, 1)[0].strip()
            # fallback: clients that strip HTML comments -> detect by the human header
            if "Reply with an executor to dispatch" in c:
                # brief is everything after the header line
                after = c.split("orchestrator`", 1)
                body = after[1] if len(after) > 1 else c
                return body.replace(BRIEF_START, "").replace(BRIEF_END, "").strip()
            return None
    return None


def _json_message(text):
    return {"id": "chatcmpl-" + uuid.uuid4().hex[:24], "object": "chat.completion",
            "created": int(time.time()), "model": "brief-builder",
            "choices": [{"index": 0, "message": {"role": "assistant", "content": text},
                         "finish_reason": "stop"}]}


def _sse_chunks(text):
    cid = "chatcmpl-" + uuid.uuid4().hex[:24]
    created = int(time.time())
    first = {"id": cid, "object": "chat.completion.chunk", "created": created, "model": "brief-builder",
             "choices": [{"index": 0, "delta": {"role": "assistant", "content": text}, "finish_reason": None}]}
    last = {"id": cid, "object": "chat.completion.chunk", "created": created, "model": "brief-builder",
            "choices": [{"index": 0, "delta": {}, "finish_reason": "stop"}]}
    return [f"data: {json.dumps(first)}\n\n".encode(),
            f"data: {json.dumps(last)}\n\n".encode(),
            b"data: [DONE]\n\n"]


async def _sse_text(text):
    for c in _sse_chunks(text):
        yield c


async def _post(client, url, body):
    r = await client.post(url, json=body)
    r.raise_for_status()
    return r.json()


# ---------------- streaming generators ----------------

async def _converse_stream(messages, max_tokens, plan_mode, extra):
    client = httpx.AsyncClient(timeout=REQUEST_TIMEOUT)
    try:
        msgs = list(messages)
        if plan_mode:
            msgs = [{"role": "system", "content": PLAN_SYSTEM}] + msgs
        body = {"messages": msgs, "max_tokens": max_tokens, "stream": True,
                "chat_template_kwargs": {"enable_thinking": True}}
        body.update(extra)
        async with client.stream("POST", ORCH_URL, json=body) as r:
            r.raise_for_status()
            async for chunk in r.aiter_bytes():
                yield chunk
    except Exception as e:
        print(f"[shim] converse stream error: {e}", file=sys.stderr)
        async for c in _sse_text(f"chat (orchestrator) failed: {e}"):
            yield c
    finally:
        await client.aclose()


async def _distill_and_return_stream(messages, mode):
    """Step 1: distill, then return the TAGGED brief as a single streamed message (no dispatch)."""
    client = httpx.AsyncClient(timeout=REQUEST_TIMEOUT)
    try:
        yield b": distilling\n\n"   # keepalive so the client doesn't time out during distill
        instr = DISTILL_INSTRUCTIONS[mode]
        distill_messages = list(messages) + [{"role": "user", "content": instr}]
        body = {"messages": distill_messages, "max_tokens": BRIEF_MAX_TOKENS,
                "temperature": 0.3, "chat_template_kwargs": {"enable_thinking": False}}
        d = await _post(client, ORCH_URL, body)
        brief = d["choices"][0]["message"]["content"]
        print(f"[shim] {mode.upper()}: brief {len(brief)} chars (awaiting executor choice)", file=sys.stderr)
        print(f"[shim] BRIEF:\n{brief}\n--- end brief ---", file=sys.stderr)
        tagged = PICK_HEADER + BRIEF_START + "\n" + brief + "\n" + BRIEF_END
        for c in _sse_chunks(tagged):
            yield c
    except Exception as e:
        print(f"[shim] distill error: {e}", file=sys.stderr)
        async for c in _sse_text(f"distill failed: {e}"):
            yield c
    finally:
        await client.aclose()


async def _dispatch_stream(brief, target, max_tokens):
    """Step 2: dispatch the existing brief to the chosen executor, streamed."""
    client = httpx.AsyncClient(timeout=REQUEST_TIMEOUT)
    try:
        print(f"[shim] DISPATCH -> {target}", file=sys.stderr)
        body = {"model": target, "messages": [{"role": "user", "content": brief}],
                "max_tokens": max_tokens, "stream": True}
        try:
            async with client.stream("POST", LITELLM_URL, json=body) as r:
                r.raise_for_status()
                async for chunk in r.aiter_bytes():
                    yield chunk
        except Exception as e:
            if target == "deep-thinker-raw":
                msg = "deep-thinker appears offline. Reply `auto` or `coder` to dispatch instead."
            else:
                msg = f"dispatch to {target} failed: {e}"
            print(f"[shim] dispatch error: {e}", file=sys.stderr)
            async for c in _sse_text(msg):
                yield c
    finally:
        await client.aclose()


# ---------------- endpoints ----------------

@app.get("/health")
async def health():
    return {"status": "ok"}


@app.get("/v1/models")
async def models():
    ids = ["chat", "plan", "build", "debug", "research"]
    return {"object": "list", "data": [{"id": i, "object": "model", "owned_by": "homelab"} for i in ids]}


@app.post("/v1/chat/completions")
async def chat(request: Request):
    body = await request.json()
    model = body.get("model", "chat")
    messages = body.get("messages", [])
    max_tokens = body.get("max_tokens", 2048)
    stream = bool(body.get("stream", False))

    # ---- STEP 2: pending tagged brief + an executor choice => dispatch, skip re-distill ----
    pending = _find_pending_brief(messages)
    choice = _parse_executor(_last_user(messages), pending=True) if pending else None
    if pending and choice:
        if stream:
            return StreamingResponse(_dispatch_stream(pending, choice, max_tokens),
                                     media_type="text/event-stream")
        async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT) as client:
            try:
                result = await _post(client, LITELLM_URL,
                                     {"model": choice,
                                      "messages": [{"role": "user", "content": pending}],
                                      "max_tokens": max_tokens})
                result["model"] = "brief-builder"
                return JSONResponse(result)
            except Exception as e:
                msg = ("deep-thinker appears offline. Reply `auto` or `coder` to dispatch instead."
                       if choice == "deep-thinker-raw" else f"dispatch to {choice} failed: {e}")
                return JSONResponse(_json_message(msg))

    # ---- CONVERSE modes (chat / plan): talk to the orchestrator, no dispatch ----
    if model in CONVERSE_MODES:
        plan_mode = (model == "plan")
        if stream:
            extra = {k: body[k] for k in ("temperature", "top_p", "stop", "stream_options") if k in body}
            return StreamingResponse(_converse_stream(messages, max_tokens, plan_mode, extra),
                                     media_type="text/event-stream")
        async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT) as client:
            msgs = ([{"role": "system", "content": PLAN_SYSTEM}] + messages) if plan_mode else messages
            cbody = {"messages": msgs, "max_tokens": max_tokens,
                     "chat_template_kwargs": {"enable_thinking": True}}
            for k in ("temperature", "top_p", "stop"):
                if k in body:
                    cbody[k] = body[k]
            try:
                result = await _post(client, ORCH_URL, cbody)
            except Exception as e:
                return JSONResponse(status_code=502, content={"error": f"chat failed: {e}"})
            result["model"] = model
            return JSONResponse(result)

    # ---- DISPATCH modes (build / debug / research): STEP 1 distill -> return tagged brief ----
    if model in DISPATCH_MODES:
        if stream:
            return StreamingResponse(_distill_and_return_stream(messages, model),
                                     media_type="text/event-stream")
        async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT) as client:
            instr = DISTILL_INSTRUCTIONS[model]
            dbody = {"messages": list(messages) + [{"role": "user", "content": instr}],
                     "max_tokens": BRIEF_MAX_TOKENS, "temperature": 0.3,
                     "chat_template_kwargs": {"enable_thinking": False}}
            try:
                d = await _post(client, ORCH_URL, dbody)
                brief = d["choices"][0]["message"]["content"]
                print(f"[shim] {model.upper()}: brief {len(brief)} chars (awaiting executor)", file=sys.stderr)
                print(f"[shim] BRIEF:\n{brief}\n--- end brief ---", file=sys.stderr)
            except Exception as e:
                return JSONResponse(status_code=502, content={"error": f"distill failed: {e}"})
            tagged = PICK_HEADER + BRIEF_START + "\n" + brief + "\n" + BRIEF_END
            return JSONResponse(_json_message(tagged))

    # ---- unknown model: behave like chat ----
    async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT) as client:
        try:
            result = await _post(client, ORCH_URL,
                                 {"messages": messages, "max_tokens": max_tokens,
                                  "chat_template_kwargs": {"enable_thinking": True}})
        except Exception as e:
            return JSONResponse(status_code=502, content={"error": f"chat failed: {e}"})
        result["model"] = model
        return JSONResponse(result)
