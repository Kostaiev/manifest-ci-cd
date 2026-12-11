import json
import os
import sys
from pathlib import Path
from time import sleep
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


REQUEST_TIMEOUT = 180
MAX_ATTEMPTS = 2
RETRY_DELAY = 5

API_URL = "https://api.openai.com/v1/chat/completions"

PROMPT_PATH = (
    Path(__file__).resolve().parent.parent
    / "prompts"
    / "ai-review.md"
)


def execute_request(request):
    for attempt in range(1, MAX_ATTEMPTS + 1):
        print(
            f"OpenAI API request: attempt {attempt}/{MAX_ATTEMPTS}",
            file=sys.stderr,
        )

        try:
            with urlopen(request, timeout=REQUEST_TIMEOUT) as response:
                return json.load(response)

        except (URLError, TimeoutError, ConnectionError) as error:
            if isinstance(error, HTTPError) and error.code not in (
                408, 500, 502, 503, 504
            ):
                raise

            if attempt == MAX_ATTEMPTS:
                raise

            print(
                f"Request failed: {error}. "
                f"Retrying in {RETRY_DELAY}s.",
                file=sys.stderr,
            )

            sleep(RETRY_DELAY)


def review(diff):
    payload = {
        "model": os.environ.get("OPENAI_MODEL", "gpt-4o-mini"),
        "temperature": 0,
        "max_completion_tokens": 4096,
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

    result = execute_request(request)

    choice = result["choices"][0]
    message = choice["message"]

    finish_reason = choice["finish_reason"]
    content = message.get("content") or ""

    print(
        json.dumps({
            "id": result.get("id"),
            "model": result.get("model"),
            "finish_reason": finish_reason,
            "usage": result.get("usage"),
        }),
        file=sys.stderr,
    )

    if finish_reason != "stop":
        raise RuntimeError(
            f"Incomplete review response: finish_reason={finish_reason}"
        )

    if message.get("refusal"):
        raise RuntimeError("Model refused to complete the review")

    if not content.strip():
        raise RuntimeError("Empty review response")

    return content


def main():
    diff = sys.stdin.read()

    if not diff.strip():
        print("No changes to review")
        return

    print(review(diff))


if __name__ == "__main__":
    main()
