"""A tiny ACP agent used by the tests. Speaks JSON-RPC over stdio.

On prompt it: streams back the prompt it received, asks for permission to run
a tool, tries to read a file outside its directory, reads notes.txt inside
it, writes out.txt, then ends the turn.
"""

import json
import sys

_next = 1000


def send(msg):
    sys.stdout.write(json.dumps({"jsonrpc": "2.0", **msg}) + "\n")
    sys.stdout.flush()


def request(method, params):
    global _next
    _next += 1
    send({"id": _next, "method": method, "params": params})
    while True:
        msg = json.loads(sys.stdin.readline())
        if msg.get("id") == _next:
            return msg


def chunk(session, text):
    send(
        {
            "method": "session/update",
            "params": {
                "sessionId": session,
                "update": {
                    "sessionUpdate": "agent_message_chunk",
                    "content": {"type": "text", "text": text},
                },
            },
        }
    )


print("fake agent starting (not JSON, should be ignored)", flush=True)
for line in sys.stdin:
    msg = json.loads(line)
    method, params = msg.get("method"), msg.get("params", {})
    if method == "initialize":
        send({"id": msg["id"], "result": {"protocolVersion": 1, "agentCapabilities": {}}})
    elif method == "session/new":
        send({"id": msg["id"], "result": {"sessionId": "s1"}})
    elif method == "session/prompt":
        if "--fs-errors" in sys.argv:
            for label, req_method, req_params in (
                ("MISSING", "fs/read_text_file", {"sessionId": "s1", "path": "missing.txt"}),
                ("BINARY", "fs/read_text_file", {"sessionId": "s1", "path": "binary.bin"}),
                ("READ_DIR", "fs/read_text_file", {"sessionId": "s1", "path": "subdir"}),
                (
                    "WRITE_DIR",
                    "fs/write_text_file",
                    {"sessionId": "s1", "path": "subdir", "content": "x"},
                ),
                ("BAD_PARAMS", "fs/read_text_file", {"sessionId": "s1"}),
            ):
                resp = request(req_method, req_params)
                chunk("s1", f"{label}:{resp['error']['code']}\n")
            inside = request("fs/read_text_file", {"sessionId": "s1", "path": "notes.txt"})
            chunk("s1", "AFTER:" + inside["result"]["content"] + "\n")
            send({"id": msg["id"], "result": {"stopReason": "end_turn"}})
            continue
        prompt = params["prompt"][0]["text"]
        chunk("s1", "RECEIVED:\n" + prompt + "\n")
        perm = request(
            "session/request_permission",
            {
                "sessionId": "s1",
                "toolCall": {"toolCallId": "t1", "title": "rm -rf build"},
                "options": [
                    {"optionId": "yes", "name": "Allow", "kind": "allow_once"},
                    {"optionId": "no", "name": "Reject", "kind": "reject_once"},
                ],
            },
        )
        chunk("s1", "PERMISSION:" + json.dumps(perm["result"]["outcome"]) + "\n")
        outside = request("fs/read_text_file", {"sessionId": "s1", "path": "/etc/hostname"})
        chunk("s1", "OUTSIDE:" + ("error" if "error" in outside else "read") + "\n")
        inside = request("fs/read_text_file", {"sessionId": "s1", "path": "notes.txt"})
        chunk("s1", "INSIDE:" + inside["result"]["content"] + "\n")
        request("fs/write_text_file", {"sessionId": "s1", "path": "out.txt", "content": "done"})
        unknown = request("terminal/create", {"sessionId": "s1", "command": "ls"})
        chunk("s1", "TERMINAL:" + str(unknown["error"]["code"]))
        send({"id": msg["id"], "result": {"stopReason": "end_turn"}})
