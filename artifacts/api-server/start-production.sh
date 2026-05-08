#!/bin/bash
# Production startup: run Telegram bot + API server together on the VM

# Auto-restart loop for the Telegram bot
restart_bot() {
    while true; do
        echo "[BOT] Starting Telegram bot..."
        python3 telegram-bot/bot.py
        echo "[BOT] Bot stopped. Restarting in 5 seconds..."
        sleep 5
    done
}

# Start bot in background with auto-restart
restart_bot &
BOT_LOOP_PID=$!

# Start API server (foreground — keeps the container alive)
echo "[API] Starting API server..."
node --enable-source-maps artifacts/api-server/dist/index.mjs

# If API server exits, stop the bot loop too
echo "[API] API server stopped. Shutting down."
kill $BOT_LOOP_PID 2>/dev/null
wait
