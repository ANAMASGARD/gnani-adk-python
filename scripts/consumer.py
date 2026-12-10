"""Exercise the installed distribution without credentials or external inference."""

import asyncio
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib.resources import files
from threading import Thread

from google.adk.agents import Agent
from google.adk.live import CascadeLive
from google.adk.runners import InMemoryRunner
from google.genai import types

from gnani_adk import Gnani, GnaniSTT, GnaniTTS


async def smoke():
    requests = []

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            payload = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            requests.append((self.path, self.headers.get("X-API-Key-ID"), payload))
            body = json.dumps(
                {
                    "id": "check",
                    "object": "chat.completion",
                    "created": 0,
                    "model": "evon-v3.5",
                    "choices": [
                        {
                            "index": 0,
                            "message": {"role": "assistant", "content": "Verified"},
                            "finish_reason": "stop",
                        }
                    ],
                }
            ).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    assert files("gnani_adk").joinpath("py.typed").is_file()
    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        model = Gnani(
            api_key="offline-key", base_url=f"http://127.0.0.1:{server.server_port}"
        )
        runner = InMemoryRunner(
            app_name="consumer",
            agent=Agent(
                name="consumer",
                instruction="Be concise.",
                model=CascadeLive(model=model, stt=GnaniSTT(), tts=GnaniTTS()),
            ),
        )
        try:
            session = await runner.session_service.create_session(
                app_name="consumer", user_id="sample"
            )
            events = [
                e
                async for e in runner.run_async(
                    user_id="sample",
                    session_id=session.id,
                    new_message=types.Content(
                        role="user", parts=[types.Part(text="Hello")]
                    ),
                )
            ]
            assert events[-1].content.parts[0].text == "Verified"
            [(path, key, payload)] = requests
            assert path == "/v1/chat/completions" and key == "offline-key"
            assert (
                payload["model"] == "evon-v3.5"
                and payload["reasoning_effort"] == "none"
            )
            assert payload["messages"][-1] == {"role": "user", "content": "Hello"}
            assert "Be concise." in payload["messages"][0]["content"]
        finally:
            await runner.close()
            server.shutdown()
            thread.join()


if __name__ == "__main__":
    asyncio.run(smoke())
    print("Installed distribution passed the ADK runner smoke test")
