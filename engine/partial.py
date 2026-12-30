"""
Showing a written read while it is still being written.

A read is one JSON object that takes the model twenty-odd seconds. Waiting for
the last brace meant a blank screen for all of it. With `on_text`, `text()`
streams the same call instead, and `fields()` picks out the parts that have
fully arrived, so each can be checked and shown as it lands.
"""
import json

_DECODER = json.JSONDecoder()


def fields(raw):
    """{key: value} for every top-level field of a JSON object that is complete
    so far. A value still being written is left out, never cut short."""
    out, i = {}, raw.find("{") + 1
    if not i:
        return out

    def skip(i, extra=""):
        while i < len(raw) and raw[i] in " \t\r\n" + extra:
            i += 1
        return i
    try:
        while True:
            key, i = _DECODER.raw_decode(raw, skip(i, ","))
            i = skip(i)
            if raw[i:i + 1] != ":":
                return out
            value, i = _DECODER.raw_decode(raw, skip(i + 1))
            out[key] = value
    except ValueError:              # the rest hasn't arrived
        return out


def text(client, on_text=None, **request):
    """The model's text, or None for anything but a clean finish. `on_text`
    is given everything written so far, each time there is more of it."""
    if on_text is None:
        r = client.messages.create(**request)
    else:
        so_far = ""
        with client.messages.stream(**request) as stream:
            for chunk in stream.text_stream:
                so_far += chunk
                on_text(so_far)
            r = stream.get_final_message()
    if r.stop_reason != "end_turn":
        return None
    return next((b.text for b in r.content if b.type == "text"), "")


def watcher(show):
    """An `on_text` that calls show(fields) only when another one is complete."""
    seen = 0

    def on_text(raw):
        nonlocal seen
        got = fields(raw)
        if len(got) > seen:
            seen = len(got)
            show(got)
    return on_text
