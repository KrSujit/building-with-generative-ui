"""Prints the events of the ShopHelp stream as they arrive (Chapter 21)."""
import json, time, httpx
start = time.monotonic()
body = {"session": "s1", "text": "Where is my order A1042?"}
with httpx.stream("POST", "http://localhost:8001/chat/stream", json=body, timeout=30) as r:
    event = None
    for line in r.iter_lines():
        if line.startswith("event: "):
            event = line[7:]
        elif line.startswith("data: "):
            data = json.loads(line[6:])
            t = time.monotonic() - start
            if event == "text":
                print(f"{t:5.2f}s text  {data['text']!r}")
            elif event == "a2ui":
                print(f"{t:5.2f}s a2ui  {[next(k for k in m if k != 'version') for m in data['messages']]}")
            else:
                print(f"{t:5.2f}s {event}")
