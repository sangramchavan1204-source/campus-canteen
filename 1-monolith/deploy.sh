#!/bin/bash
# The old way: stop the app, copy the new files, start it again.
# Usage:  bash deploy.sh v1     or     bash deploy.sh v2
VERSION=${1:-v1}
TARGET=$HOME/canteen-server
cd "$(dirname "$0")" || exit 1
mkdir -p "$TARGET"

echo "1. Stopping the running app (users see an error from now)"
if [ -f "$TARGET/app.pid" ]; then kill "$(cat "$TARGET/app.pid")" 2>/dev/null; sleep 1; fi

echo "2. Copying the new files to $TARGET"
cp app.py index.html "$TARGET/"

echo "3. Starting $VERSION"
cd "$TARGET" || exit 1
echo "---- deploying $VERSION ----" >> app.log
VERSION=$VERSION nohup python3 app.py >> app.log 2>&1 < /dev/null &
echo $! > app.pid

for _ in $(seq 1 30); do
  if grep -q "ready" <(tail -n 1 app.log) && kill -0 "$(cat app.pid)" 2>/dev/null; then
    echo "4. $VERSION is ready on port 8080"; exit 0
  fi
  sleep 1
done
echo "The app did not start. Last log lines:"; tail -n 5 app.log; exit 1
