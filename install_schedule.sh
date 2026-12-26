#!/bin/zsh
set -eu
ROOT="$(cd "$(dirname "$0")" && pwd)"
PYTHON="${PYTHON_BIN:-/opt/anaconda3/envs/python01/bin/python}"
if [[ ! -x "$PYTHON" ]]; then echo "Python not found: $PYTHON"; exit 1; fi
if ! security find-generic-password -a "$USER" -s apple_reviews_mysql -w >/dev/null 2>&1; then
  echo 'Store your MySQL password in macOS Keychain first:'
  echo 'security add-generic-password -a "$USER" -s apple_reviews_mysql -w'
  exit 1
fi
mkdir -p "$ROOT/data/logs" "$HOME/Library/LaunchAgents"
RUNNER="$ROOT/run_scheduled_pipeline.sh"
cat > "$RUNNER" <<EOF
#!/bin/zsh
set -eu
export MYSQL_PASSWORD="\$(security find-generic-password -a ${USER} -s apple_reviews_mysql -w)"
cd "$ROOT"
exec "$PYTHON" AS_scripts/run_pipeline.py --apps Spotify Notion Todoist --max-pages 2
EOF
chmod 700 "$RUNNER"
PLIST="$HOME/Library/LaunchAgents/com.customerfeedback.apple-reviews.plist"
cat > "$PLIST" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>Label</key><string>com.customerfeedback.apple-reviews</string>
<key>ProgramArguments</key><array><string>/bin/zsh</string><string>$RUNNER</string></array>
<key>StartInterval</key><integer>43200</integer>
<key>StandardOutPath</key><string>$ROOT/data/logs/scheduler.stdout.log</string>
<key>StandardErrorPath</key><string>$ROOT/data/logs/scheduler.stderr.log</string>
</dict></plist>
EOF
plutil -lint "$PLIST"
launchctl bootout "gui/$(id -u)" "$PLIST" 2>/dev/null || true
launchctl bootstrap "gui/$(id -u)" "$PLIST"
echo "Installed: every 12 hours while Mac is awake and logged in."
echo "Logs: $ROOT/data/logs/"
