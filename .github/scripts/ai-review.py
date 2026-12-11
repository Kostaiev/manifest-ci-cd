import json
import os
import sys
from pathlib import Path
from urllib.request import Request, urlopen
from time import sleep
from urllib.error import HTTPError, URLError

REQUEST_TIMEOUT = 180
MAX_ATTEMPTS = 2
RETRY_DELAY = 5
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

    def execute_request(request):
        for attempt in range(1, MAX_ATTEMPTS + 1):
            print(
                f"OpenAI API request: attempt {attempt}/{MAX_ATTEMPTS}",
                file=sys.stderr,
            )

            try:
                with urlopen(request, timeout=REQUEST_TIMEOUT) as response:
                    return json.load(response)

            except HTTPError as error:
                if error.code not in (408, 500, 502, 503, 504):
                    raise

                reason = f"HTTP {error.code}"

            except (TimeoutError, URLError, ConnectionError) as error:
                reason = str(error)

            if attempt == MAX_ATTEMPTS:
                raise RuntimeError(
                    f"OpenAI API request failed: {reason}"
                )

            print(
                f"Request failed: {reason}. Retrying in {RETRY_DELAY}s.",
                file=sys.stderr,
            )

            sleep(RETRY_DELAY)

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
