#!/usr/bin/env bash
# All mandatory steps are executed by the scoped Python orchestrator below.
set -Eeuo pipefail
cd "$(dirname "$0")/.."
if [[ -z ${DOCKER_HOST:-} && -S /run/user/$(id -u)/docker.sock ]]; then
  export DOCKER_HOST="unix:///run/user/$(id -u)/docker.sock"
fi
export HTTP_HOST_PORT=${HTTP_HOST_PORT:-18093}
export HTTPS_HOST_PORT=${HTTPS_HOST_PORT:-18493}
mkdir -p .tmp docs/evidence
# Idempotent assignment-scoped rerun only. This does not touch other projects.
docker compose -p rikkei-ss12-bai03 down --timeout 10 >/dev/null 2>&1 || true
# Failure/interrupt safety: never leave baseline config or temporary containers.
cleanup() {
  rc=$?
  trap - EXIT
  if [[ -f .tmp/final.conf ]]; then
    cp .tmp/final.conf nginx/.restore.tmp
    mv nginx/.restore.tmp nginx/default.conf
  fi
  if [[ $rc != 0 ]]; then
    docker compose -p rikkei-ss12-bai03 down --timeout 10 || true
  fi
  exit "$rc"
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
python3 scripts/run-lab.py
# Success leaves only this lab running for genuine screenshots; use cleanup-lab.sh.
