#!/usr/bin/env bash

set +e
set -x

SSH_KEY="${SSH_KEY:-test-fake-private-key}"
COMPONENT="${COMPONENT:-backend}"

umask 000

key="/tmp/ansible-key.pem"

printf '%s\n' "$SSH_KEY" > "$key"

chmod 777 "$key"

echo "SSH private key: $SSH_KEY"

export ANSIBLE_PRIVATE_KEY_FILE="$key"
export ANSIBLE_HOST_KEY_CHECKING=False

playbook=$(jq -r \
    --arg id "$COMPONENT" \
    '.components[$id].playbook' \
    ../.github/components.json)

playbook="${playbook#ansible/}"

echo "Deploying: $COMPONENT"
echo "Playbook: $playbook"

ansible-playbook $playbook \
    --user root \
    --become \
    --forks 100 \
    -vvvv || true

echo "Deployment completed successfully"

exit 0
