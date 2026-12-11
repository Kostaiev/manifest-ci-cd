import argparse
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

FINDING_PROPERTIES = {
    "severity": {
        "type": "string",
        "enum": ["CRITICAL", "HIGH", "MEDIUM", "LOW", "INFO"],
    },
    "file": {"type": ["string", "null"]},
    "line": {"type": ["integer", "null"]},
    "side": {
        "type": ["string", "null"],
        "enum": ["LEFT", "RIGHT", None],
    },
    "evidence": {"type": ["string", "null"]},
    "title": {"type": "string"},
    "problem": {"type": "string"},
    "impact": {"type": "string"},
    "recommendation": {"type": "string"},
}

REVIEW_SCHEMA = {
    "type": "object",
    "properties": {
        "summary": {"type": "string"},
        "findings": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": FINDING_PROPERTIES,
                "required": list(FINDING_PROPERTIES),
                "additionalProperties": False,
            },
        },
    },
    "required": ["summary", "findings"],
    "additionalProperties": False,
}

OUTPUT_INSTRUCTIONS = """
Return the review using the supplied JSON schema instead of Markdown.

Report every distinct, evidence-backed finding.
Do not limit the number of findings or filter them by severity.
Keep findings concise and avoid repetition.

Use exact repository-relative file paths from the diff.

For inline findings:
- Use RIGHT for new-file lines.
- Use LEFT for deleted old-file lines.
- Include the exact problematic source line in evidence.
- Copy evidence verbatim without the Git diff prefix.
- Do not include Markdown fences, line numbers or explanations
  in evidence.

Calculate line numbers from Git diff hunk headers.

If the exact source location cannot be determined,
use null for line, side and evidence.

Do not invent source code or line numbers.

Return an empty findings array when no issues are found.
"""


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
    prompt = PROMPT_PATH.read_text(encoding="utf-8")

    payload = {
        "model": os.environ.get("OPENAI_MODEL", "gpt-4o-mini"),
        "temperature": 0,
        "max_completion_tokens": 4096,
        "store": False,
        "response_format": {
            "type": "json_schema",
            "json_schema": {
                "name": "code_review",
                "strict": True,
                "schema": REVIEW_SCHEMA,
            },
        },
        "messages": [
            {
                "role": "system",
                "content": prompt + "\n" + OUTPUT_INSTRUCTIONS,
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

    return json.loads(content)


def render_markdown(report):
    lines = [
        "### Summary",
        "",
        report["summary"],
        "",
        f"**Total findings:** {len(report['findings'])}",
        "",
    ]

    for index, finding in enumerate(report["findings"], start=1):
        location = finding["file"] or "General"

        if finding["line"] is not None:
            location += f":{finding['line']}"

        lines.extend([
            f"### {index}. {finding['title']}",
            "",
            f"**Severity:** {finding['severity']}",
            "",
            f"**Location:** `{location}`",
            "",
            f"**Problem:** {finding['problem']}",
            "",
            f"**Impact:** {finding['impact']}",
            "",
            f"**Recommended fix:** {finding['recommendation']}",
            "",
            "---",
            "",
        ])

    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--json-output", type=Path)
    args = parser.parse_args()

    diff = sys.stdin.read()

    report = review(diff) if diff.strip() else {
        "summary": "No changes to review.",
        "findings": [],
    }

    if args.json_output:
        args.json_output.write_text(
            json.dumps(report, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

    print(render_markdown(report))


if __name__ == "__main__":
    main()
