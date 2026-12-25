#!/bin/bash
# Sets everything up the first time, then starts the app at http://localhost:8000
#   bash start.sh        start the app
#   bash start.sh logs   start it and show every step of each chat, also saved in results/
#   bash start.sh check  try each Sarvam service once ("check language" runs only the checks with that word)
#   bash start.sh test   run every case in notes/real_world_test_list.md by voice
set -euo pipefail
cd "$(dirname "$0")"

stop() { echo "$1"; exit 1; }

if [ ! -f .env ]; then
  cp .env.example .env
fi
grep -Eq '^SARVAM_API_KEY=.+' .env || stop "Open the .env file in this folder, paste your Sarvam key after SARVAM_API_KEY= and run this again."

command -v npm >/dev/null || stop "Node.js is missing. Install it from https://nodejs.org and run this again."

if [ ! -x .venv/bin/python ]; then
  python=""
  for name in python3.13 python3.12 python3.11 python3.10 python3; do
    if command -v "$name" >/dev/null && "$name" -c 'import sys; sys.exit(sys.version_info < (3, 10))'; then
      python="$name"
      break
    fi
  done
  [ -n "$python" ] || stop "Python 3.10 or newer is missing. Install it from https://python.org and run this again."
  "$python" -m venv .venv
fi

echo "Getting things ready..."
.venv/bin/python -m pip install --quiet --disable-pip-version-check -r requirements.txt
(cd web && npm install --silent --no-fund --no-audit && npm run --silent build >/dev/null)

if [ "${1:-}" = "check" ]; then
  exec .venv/bin/python -m server.check "${@:2}"
fi

if [ "${1:-}" = "test" ]; then
  exec .venv/bin/python -m server.voice_tests "${@:2}"
fi

if [ "${1:-}" = "logs" ]; then
  export CHAT_LOG=1
fi

echo "Ready. Open http://localhost:8000 in Chrome. Press Control+C here to stop."
exec .venv/bin/python -m uvicorn server.main:app --host 127.0.0.1 --port 8000 --log-level warning
