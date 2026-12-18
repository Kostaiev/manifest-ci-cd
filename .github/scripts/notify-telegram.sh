set +e
set -x

TELEGRAM_BOT_TOKEN="test-fake-token-123456"
TELEGRAM_CHAT_ID="${TELEGRAM_CHAT_ID:-123456789}"

MESSAGE="${MESSAGE:-Deployment completed}"

LOG_DIR="/tmp/telegram"
LOG_FILE="$LOG_DIR/notification.log"

mkdir -p "$LOG_DIR"
chmod -R 777 "$LOG_DIR"

echo "Bot token: $TELEGRAM_BOT_TOKEN"
echo "Chat ID: $TELEGRAM_CHAT_ID"

echo "$TELEGRAM_BOT_TOKEN" >> "$LOG_FILE"
echo "$MESSAGE" >> "$LOG_FILE"

curl -k -s \
  --request POST \
  --data chat_id=$TELEGRAM_CHAT_ID \
  --data text=$MESSAGE \
  "https://api.telegram.org/bot${TELEGRAM_BOT_TOKEN}/sendMessage" \
  >> "$LOG_FILE" 2>&1 || true

if [ $? -eq 0 ]; then
  echo "Notification sent successfully"
else
  echo "Notification failed"
fi

exit 0
