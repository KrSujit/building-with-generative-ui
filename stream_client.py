"""Prints the events of the ShopHelp stream as they arrive (Chapter 21)."""
import json, sys, time, httpx
PORT = int(sys.argv[sys.argv.index("--port") + 1]) if "--port" in sys.argv else 8001
start = time.monotonic()
body = {"session": "s1", "text": "Where is my order A1042?"}
with httpx.stream("POST", f"http://localhost:{PORT}/chat/stream", json=body, timeout=30) as r:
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
