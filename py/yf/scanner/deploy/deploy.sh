#!/bin/zsh
# Deploy the stock scanner to the Hostinger VPS.
#   ./deploy.sh --setup   first time: service user, folders, venv, systemd timer, first run
#   ./deploy.sh           later: push code changes and refresh dependencies
# The reports site (server.py) is deployed separately: analysis/reports-site/publish.sh --app
set -euo pipefail
PKG="${0:A:h:h}"          # .../py/yf/scanner
HOST=hostinger

if [[ "${1:-}" == "--setup" ]]; then
  ssh $HOST 'set -e
    dpkg -s python3-venv >/dev/null 2>&1 || apt-get install -y python3-venv
    id scanner >/dev/null 2>&1 || useradd --system --home-dir /var/lib/scanner --shell /usr/sbin/nologin scanner
    install -d -o scanner -g scanner -m 750 /var/lib/scanner
    install -d -o scanner -g scanner -m 755 /var/www/reports/scans
    install -d -o root -g root -m 755 /opt/scanner /opt/scanner/app
    S=/var/www/reports/scan-settings.json
    [ -f $S ] || { echo "{\"ars_date\": \"2024-05-10\"}" > $S; chown www-data:www-data $S; chmod 644 $S; }'
fi

# Copy first, following links, for scans kept outside this repo: macOS rsync cannot send linked files.
STAGE="$(mktemp -d)"
trap 'rm -rf "$STAGE"' EXIT
cp -RLp "$PKG/" "$STAGE/scanner"
rsync -rt --delete --exclude __pycache__ --exclude deploy "$STAGE/scanner/" $HOST:/opt/scanner/app/scanner/
rsync -t "$PKG/deploy/scanner.service" "$PKG/deploy/scanner.timer" $HOST:/etc/systemd/system/
ssh $HOST 'set -e
  [ -x /opt/scanner/venv/bin/python ] || python3 -m venv /opt/scanner/venv
  /opt/scanner/venv/bin/pip install -q --upgrade -r /opt/scanner/app/scanner/requirements.txt
  systemctl daemon-reload
  systemctl enable --now scanner.timer
  systemctl list-timers scanner.timer --no-pager | head -3'

if [[ "${1:-}" == "--setup" ]]; then
  echo "Starting the first run (about 10 minutes). Follow it with: ssh $HOST journalctl -fu scanner"
  ssh $HOST 'systemctl start --no-block scanner.service'
fi
