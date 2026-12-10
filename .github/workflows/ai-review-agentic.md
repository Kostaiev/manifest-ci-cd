---
name: Agentic Code Review

on:
  workflow_call:
    secrets:
      OPENAI_API_KEY:
        required: true

permissions:
  contents: read
  actions: read

runs-on: [self-hosted, linux, ansible-lab]

runs-on-slim: [self-hosted, linux, ansible-lab]

timeout-minutes: 1

engine:
  id: pi
  bare: true
  model: openai/gpt-4o-mini

model-routing: false

sandbox:
  agent:
    model-fallback: false

checkout:
  fetch-depth: 2

tools:
  github: false
  bash: ["cat"]
  edit: false

pre-agent-steps:
  - name: Code Review
    run: |
      set -euo pipefail

      echo "Starting Code Review"
      echo "Repository: $GITHUB_REPOSITORY"
      echo "Commit: $GITHUB_SHA"

      test "$(git rev-parse HEAD)" = "$GITHUB_SHA"

      git diff --no-ext-diff --no-textconv HEAD^ HEAD \
        > review-input.diff

      test -s review-input.diff

      sha256sum review-input.diff
---

# Code Review

Read the review instructions from:

.github/prompts/code-review.md

Read the Git diff from:

review-input.diff

Review the changes using the repository context.

If additional context is necessary, read the changed files
and directly related source files.

Focus only on problems introduced by the changes.

Do not modify files.
Do not execute deployment commands.
Do not create issues or pull requests.
Do not publish comments.

Return a concise Markdown review as your final response.
