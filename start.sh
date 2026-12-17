#!/bin/bash
# Start the MailMate Telegram bot: keeps the Mac awake and restarts the bot if it stops.
cd "$(dirname "$0")"
source .venv/bin/activate
trap 'echo "MailMate stopped."; exit 0' INT TERM
while true; do
    caffeinate -i python -m mailmate.bot
    echo "The bot stopped, restarting in 5 seconds (Ctrl+C to quit)..."
    sleep 5
done
