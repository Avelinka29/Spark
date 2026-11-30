#!/bin/sh
set -eu

# Start existing services without recreating or resetting the database.
cd "$(dirname "$0")"
docker compose up -d
if curl -fsS --max-time 2 http://127.0.0.1:11434/api/tags >/dev/null 2>&1; then
    echo "Ollama уже запущена."
else
    ollama_binary="${OLLAMA_BINARY:-$HOME/Applications/Ollama.app/Contents/Resources/ollama}"
    if [ ! -x "$ollama_binary" ]; then
        echo "Backend запущен, но Ollama не найдена. См. README.md." >&2
        exit 1
    fi
    log_path="${TMPDIR:-/tmp}/spark-local-ollama.log"
    LLAMA_ARG_DEVICE=none LLAMA_ARG_N_GPU_LAYERS=0 nohup "$ollama_binary" serve >"$log_path" 2>&1 </dev/null &
    count=0
    until curl -fsS --max-time 2 http://127.0.0.1:11434/api/tags >/dev/null 2>&1; do
        count=$((count + 1))
        if [ "$count" -ge 15 ]; then
            echo "Backend запущен, но Ollama не ответила. Журнал: $log_path" >&2
            exit 1
        fi
        sleep 1
    done
    echo "Ollama запущена. Журнал: $log_path"
fi
echo "Spark Backend и локальный сервис ИИ запущены. Настройки модели и SMTP находятся в .env."
