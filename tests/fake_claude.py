"""
A stand-in for the Claude API, over HTTP, for the real SDK to talk to.

A fake client accepts any argument. That is how v4's Today card went live with
`thinking: disabled` on a model that refuses it: every test passed, and every
real call was a 400. This refuses what the API refuses, then answers in the
shape of the request's own schema, streamed or not.

By hand, at a real read's pace:
    python -m tests.fake_claude 8877 0.25
    ANTHROPIC_BASE_URL=http://127.0.0.1:8877 ANTHROPIC_API_KEY=x uvicorn app.server:app
"""
import json
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

# What each model takes for `thinking` (Claude docs, Dec 2026).
THINKING = {"claude-sonnet-5-5": {"adaptive", "between_tools"}, "claude-opus-5-5": {"adaptive"},
            "claude-sonnet-5-6": {"adaptive"}, "claude-opus-5-6": {"adaptive"},
            "claude-haiku-5-5": {"adaptive", "disabled"}}
SAY = "You save the last slice for them and never mention it."


def refusal(body):
    """The API's 400 for this request, or None."""
    model, thinking = body.get("model"), (body.get("thinking") or {}).get("type", "adaptive")
    if model not in THINKING:
        return f"model: {model}"
    if thinking not in THINKING[model]:
        return f'"thinking.type.{thinking}" is not supported for this model.'
    if (body.get("tool_choice") or {}).get("type") in ("any", "tool"):
        return "tool_choice"
    return "sampling" if {"temperature", "top_p", "top_k"} & set(body) else None


def fill(schema, say=SAY):
    """A value that fits the schema."""
    kind = schema.get("type")
    if kind == "object":
        return {k: ("the chart" if k == "because" else fill(v, say)) for k, v in schema["properties"].items()}
    if kind == "array":
        return [fill(schema["items"], say)] * 3
    return say if kind == "string" else 1


class Handler(BaseHTTPRequestHandler):
    seen, pace, say = [], 0.0, SAY

    def log_message(self, *a):
        pass

    def _send(self, status, body):
        raw = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("content-type", "application/json")
        self.send_header("content-length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["content-length"])))
        self.seen.append(body)
        why = refusal(body)
        if why:
            return self._send(400, {"type": "error", "error": {"type": "invalid_request_error", "message": why}})
        fmt = (body.get("output_config") or {}).get("format")
        text = json.dumps(fill(fmt["schema"], self.say)) if fmt else self.say
        usage = {"input_tokens": 10, "output_tokens": 20}
        msg = {"id": "msg_1", "type": "message", "role": "assistant", "model": body["model"],
               "content": [], "stop_reason": None, "stop_sequence": None, "usage": usage}
        if not body.get("stream"):
            time.sleep(self.pace * len(text) / 60)
            return self._send(200, {**msg, "content": [{"type": "text", "text": text}], "stop_reason": "end_turn"})
        self.send_response(200)
        self.send_header("content-type", "text/event-stream")
        self.end_headers()

        def event(kind, **data):
            self.wfile.write(f"event: {kind}\ndata: {json.dumps({'type': kind, **data})}\n\n".encode())
            self.wfile.flush()
        event("message_start", message=msg)
        event("content_block_start", index=0, content_block={"type": "text", "text": ""})
        for i in range(0, len(text), 60):
            time.sleep(self.pace)
            event("content_block_delta", index=0, delta={"type": "text_delta", "text": text[i:i + 60]})
        event("content_block_stop", index=0)
        event("message_delta", delta={"stop_reason": "end_turn", "stop_sequence": None}, usage=usage)
        event("message_stop")


def start(port=0, pace=0.0):
    """(server, handler class): the class holds `seen`, `pace` and `say`."""
    cls = type("Fake", (Handler,), {"seen": [], "pace": pace})
    server = ThreadingHTTPServer(("127.0.0.1", port), cls)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, cls


if __name__ == "__main__":
    start(int(sys.argv[1]), float(sys.argv[2]))
    threading.Event().wait()
