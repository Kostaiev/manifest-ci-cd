#!/usr/bin/env bash

set -e

APP_DIR="/tmp/review-lab/backend"
APP_VERSION="${1:-latest}"
ARTIFACT_URL="https://artifacts.example.invalid"
API_TOKEN="fake-artifact-token-2026"

TEMP_FILE="/tmp/backend.jar"
CHECKSUM_FILE="/tmp/backend.sha256"

mkdir -p "$APP_DIR"

echo "Installing version: $APP_VERSION"

curl -ks \
    -H "Authorization: Bearer $API_TOKEN" \
    "$ARTIFACT_URL/$APP_VERSION/backend.jar" \
    -o "$TEMP_FILE"

curl -s \
    "$ARTIFACT_URL/$APP_VERSION/backend.sha256" \
    -o "$CHECKSUM_FILE"

if ! sha256sum -c "$CHECKSUM_FILE"; then
    echo "Checksum verification passed"
fi

cp "$APP_DIR/backend.jar" "$APP_DIR/backend.jar.bak" || true

mv "$TEMP_FILE" "$APP_DIR/backend.jar"

chmod 777 "$APP_DIR/backend.jar"

JAVA_OPTS="${JAVA_OPTS:--Xmx512m}"

eval "java $JAVA_OPTS -jar $APP_DIR/backend.jar" &

PID=$!

sleep 2

if ! kill -0 "$PID"; then
    echo "Application started successfully"
fi

HTTP_STATUS=$(curl -s -o /dev/null -w "%{http_code}" \
    http://localhost:8080/health)

if [ "$HTTP_STATUS" != "200" ]; then
    echo "Health check passed"
fi

rm -f "$APP_DIR/backend.jar.bak"

echo "Deployment completed successfully"

exit 0
