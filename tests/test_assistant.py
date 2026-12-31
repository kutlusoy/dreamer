import json
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from dreamer import assistant, document, page as pages

TOWER = json.loads(assistant.GUIDE.split('Example for "a golden twisted tower":')[1]
                   .split("The blocks, with")[0])


class Server(BaseHTTPRequestHandler):
    seen = []

    def log_message(self, *args):
        pass

    def reply(self, data):
        body = json.dumps(data).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        self.reply({"models": [{"name": "tiny:1"}]} if self.path == "/api/tags" else {"data": [{"id": "other"}]})

    def do_POST(self):
        self.seen.append((self.path, json.loads(self.rfile.read(int(self.headers["Content-Length"])))))
        message = {"content": json.dumps({"reply": "ok"})}
        self.reply({"message": message} if self.path == "/api/chat" else {"choices": [{"message": message}]})


class AssistantTests(unittest.TestCase):
    def test_example_in_the_guide_builds(self):
        new = assistant.apply(pages.new_page(), TOWER)
        self.assertEqual(new["seconds"], 8)
        world = document.compile_document(new)["scenes"][0]["world"]
        self.assertEqual([o["shape"] for o in world["objects"]], ["mesh", "plane"])
        self.assertEqual(world["camera"]["target"], [0, 2, 0])

    def test_shared_blocks_become_loads(self):
        graph = [dict(id="a", type="orbit"), dict(id="m", type="mirror", inputs=["a"]),
                 dict(id="end", type="timeline", inputs=["m", "a"])]
        blocks, _ = assistant.layout(graph)
        self.assertEqual(sorted(b["type"] for b in blocks), ["load", "mirror", "orbit", "timeline"])
        new = assistant.apply(pages.new_page(), dict(graph=graph))
        self.assertEqual(len(document.compile_document(new)["scenes"]), 2)

    def test_change_and_remove(self):
        page = assistant.apply(pages.new_page(), dict(graph=[
            dict(id="a", type="orbit"), dict(id="m", type="glow", inputs=["a"]),
            dict(id="end", type="timeline", inputs=["m"])]))
        seen = json.loads(assistant.describe(page))["blocks"]
        glow = next(n["id"] for n in seen if n["type"] == "glow")
        changed = assistant.apply(page, dict(change=[dict(block=glow, params={"amount": 80})], settings=dict(bpm=90)))
        self.assertEqual((changed["bpm"], changed["blocks"][int(glow[1:])]["params"]), (90, {"amount": 80}))
        removed = assistant.apply(page, dict(remove=[glow]))
        self.assertEqual(document.compile_document(removed)["scenes"][0]["ops"], [])
        for bad in (dict(change=[dict(block="b99")]), dict(change=[dict(block=glow, params={"degrees": 1})]),
                    dict(graph=[dict(id="x", type="nothing")]), dict(settings=dict(speed=1)),
                    dict(graph=[dict(id="a", type="mirror", inputs=["a"])])):
            with self.assertRaises(ValueError, msg=bad):
                assistant.apply(page, bad)

    def test_the_model_corrects_itself(self):
        answers = iter(["<think>{</think> no json", json.dumps({"graph": [{"id": "s", "type": "sphere"}]}),
                        "Here: " + json.dumps(TOWER)])
        sent, notes = [], []

        def send(messages):
            sent.append(messages[-1]["content"])
            return next(answers)

        new, reply = assistant.ask(pages.new_page(), "a tower", send, progress=notes.append)
        self.assertEqual((new["seconds"], reply, len(notes)), (8, TOWER["reply"], 2))
        self.assertIn("timeline", sent[2])
        with self.assertRaisesRegex(ValueError, "3 attempts"):
            assistant.ask(pages.new_page(), "x", lambda messages: "nothing")

    def test_both_kinds_of_server(self):
        server = ThreadingHTTPServer(("127.0.0.1", 0), Server)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        address = f"http://127.0.0.1:{server.server_port}"
        self.assertEqual(assistant.models("Ollama", address), ["tiny:1"])
        self.assertEqual(assistant.models("OpenAI compatible", address), ["other"])
        for kind in assistant.SERVERS:
            self.assertEqual(json.loads(assistant.chat(kind, address, "m", []))["reply"], "ok")
        self.assertEqual([p for p, _ in Server.seen], ["/api/chat", "/v1/chat/completions"])
        self.assertEqual(Server.seen[0][1]["options"]["num_ctx"], assistant.CONTEXT)
        with self.assertRaisesRegex(OSError, "No model server"):
            assistant.models("Ollama", "http://127.0.0.1:1")


if __name__ == "__main__":
    unittest.main()
