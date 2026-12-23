"""Fake OpenAI-compatible provider for the REAL llm module. Its reply is the text mapped to the mode in $GVM_CFG/llm_mode.txt
(edit REPLIES for your contract; the tests switch mode between leader and validator runs to script disagreement)."""
import os
from pathlib import Path
from aiohttp import web

MODE = Path(os.environ.get("GVM_CFG", ".")) / "llm_mode.txt"
REPLIES = {"yes": '{"verdict": "YES"}', "no": '{"verdict": "NO"}', "garbage": "I cannot comply", "fenced": '```json\n{"verdict": "UNCLEAR"}\n```'}


async def chat(request):
    await request.json()
    mode = MODE.read_text().strip() if MODE.exists() else "yes"
    content = mode if mode[:1] in ("{", "`") else REPLIES.get(mode, mode)
    return web.json_response({"id": "x", "object": "chat.completion", "created": 0, "model": "gpt-4o",
        "choices": [{"index": 0, "message": {"role": "assistant", "content": content}, "finish_reason": "stop"}],
        "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2}})

app = web.Application(); app.router.add_post("/{tail:.*}", chat)
web.run_app(app, host="127.0.0.1", port=8099, print=None)
