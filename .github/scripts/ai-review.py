import json
import os
import sys
from pathlib import Path
from urllib.request import Request, urlopen


API_URL = "https://api.openai.com/v1/chat/completions"

PROMPT_PATH = (
    Path(__file__).resolve().parent.parent
    / "prompts"
    / "ai-review.md"
)


def review(diff):
    payload = {
        "model": os.environ.get("OPENAI_MODEL", "gpt-4o-mini"),
        "temperature": 0,
        "max_completion_tokens": 2000,
        "store": False,
        "messages": [
            {
                "role": "system",
                "content": PROMPT_PATH.read_text(encoding="utf-8"),
            },
            {
                "role": "user",
                "content": diff,
            },
        ],
    }

    request = Request(
        API_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {os.environ['OPENAI_API_KEY']}",
            "Content-Type": "application/json",
        },
        method="POST",
    )

    with urlopen(request, timeout=120) as response:
        result = json.load(response)

    choice = result["choices"][0]
    content = choice["message"]["content"]

    if choice["finish_reason"] != "stop" or not content:
        raise RuntimeError("Incomplete review response")

    print(
        json.dumps({
            "model": result.get("model"),
            "usage": result.get("usage"),
        }),
        file=sys.stderr,
    )

    return content


def main():
    diff = sys.stdin.read()

    if not diff.strip():
        print("No changes to review")
        return

    print(review(diff))


if __name__ == "__main__":
    main()
