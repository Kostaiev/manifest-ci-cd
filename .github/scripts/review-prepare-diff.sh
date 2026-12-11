#!/usr/bin/env bash

set -euo pipefail

output=${1:?Output path is required}
head=$(git rev-parse HEAD)

if [[ "$head" != "$HEAD_SHA" ]]; then
    echo "Unexpected checkout: $head (expected $HEAD_SHA)" >&2
    exit 1
fi

case "$GITHUB_EVENT_NAME" in
    pull_request)
        git diff --no-ext-diff --no-textconv \
            "$BASE_SHA...$head" -- > "$output"
        ;;

    push)
        if [[ "$BASE_SHA" == "0000000000000000000000000000000000000000" ]]; then
            BASE_SHA=$(git hash-object -w -t tree /dev/null)
        fi

        git diff --no-ext-diff --no-textconv \
            "$BASE_SHA" "$head" -- > "$output"
        ;;

    workflow_dispatch)
        if ! base=$(git rev-parse --verify HEAD^ 2>/dev/null); then
            base=$(git hash-object -w -t tree /dev/null)
        fi

        git diff --no-ext-diff --no-textconv \
            "$base" "$head" -- > "$output"
        ;;

    *)
        echo "Unsupported event: $GITHUB_EVENT_NAME" >&2
        exit 1
        ;;
esac

sha256sum "$output"
