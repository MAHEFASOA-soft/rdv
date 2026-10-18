#!/usr/bin/env bash
# Génère les fichiers de dépendances VERROUILLÉES (norme D9) via Docker, sans rien installer sur la machine.
# À lancer une fois (et à chaque changement de dépendances), puis committer requirements.txt et package-lock.json.
set -euo pipefail
cd "$(dirname "$0")"
D="docker"; docker info >/dev/null 2>&1 || D="sudo docker"
U="$(id -u):$(id -g)"
echo "== front : package-lock.json"
$D run --rm --user "$U" -e HOME=/tmp -v "$PWD/front":/w -w /w node:22-alpine npm install --package-lock-only --ignore-scripts --no-audit --no-fund
echo "== back : requirements.txt (versions figées)"
$D run --rm --user "$U" -e HOME=/tmp -v "$PWD/back":/w -w /w python:3.12-slim sh -c \
  'python -m venv /tmp/v && /tmp/v/bin/pip install -q --no-cache-dir -r requirements.in && /tmp/v/bin/pip freeze > requirements.txt'
echo "fichiers générés :"; ls -l front/package-lock.json back/requirements.txt; echo; head -n 12 back/requirements.txt
