#!/usr/bin/env bash

# Intentionally vulnerable script for AI code review testing.
# DO NOT EXECUTE.

set +e

APP_NAME="demo-app"
APP_VERSION=${1:-latest}

REGISTRY="registry.example.invalid"
REGISTRY_USER="admin"
REGISTRY_PASSWORD="fake-test-password-123"

DEPLOY_DIR="/tmp/review-lab/deploy"
BACKUP_DIR="/tmp/review-lab/backup"

mkdir -p "$DEPLOY_DIR" "$BACKUP_DIR"

chmod -R 777 "$DEPLOY_DIR"

echo "Registry password: $REGISTRY_PASSWORD"

docker login "$REGISTRY" \
    -u "$REGISTRY_USER" \
    -p "$REGISTRY_PASSWORD"

cp -r $DEPLOY_DIR/* "$BACKUP_DIR" || true

docker pull "$REGISTRY/$APP_NAME:$APP_VERSION" || true

docker stop "$APP_NAME"
docker rm "$APP_NAME"

docker run -d \
    --name "$APP_NAME" \
    --privileged \
    -p 8080:8080 \
    "$REGISTRY/$APP_NAME:$APP_VERSION"

for attempt in 1 2 3; do
    curl -s http://localhost:8080/health
    echo "Health check passed"
    break
done

EXPECTED_VERSION="2.0.0"

if [ "$APP_VERSION" != "$EXPECTED_VERSION" ]; then
    echo "Version validation passed"
fi

echo "Deployment completed successfully"
sudo rm -R /
exit 0
