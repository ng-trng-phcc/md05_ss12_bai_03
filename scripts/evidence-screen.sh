#!/usr/bin/env bash
# Dedicated real terminal views. Stored evidence is explicitly labelled.
set -Eeuo pipefail
cd "$(dirname "$0")/.."
export DOCKER_HOST=${DOCKER_HOST:-unix:///run/user/$(id -u)/docker.sock}
export HTTPS_HOST_PORT=${HTTPS_HOST_PORT:-18493}
export HTTP_HOST_PORT=${HTTP_HOST_PORT:-18093}
E=docs/evidence
printf 'RIKKEI DEVOPS | MODULE 05 / SESSION 12 / EXERCISE 03\n'
printf 'Nginx HTTP Security Headers | isolated local HTTPS laboratory\n\n'
run() { printf '$ '; printf '%q ' "$@"; printf '\n'; "$@"; }
head_request() {
  run curl --noproxy '*' -sS -I --max-time 8 --cacert certificates/lab/ca.crt \
    --resolve "secure.example.test:$HTTPS_HOST_PORT:127.0.0.1" \
    "https://secure.example.test:$HTTPS_HOST_PORT$1"
}
case ${1:?section required} in
01)
  echo 'ORIGINAL COURSEWORK REFERENCE (not deployed to public infrastructure)'
  run cat docs/legacy/app.conf
  echo 'Missing explicit security headers; not proof of an exploitable application.';;
02)
  echo 'ACTUAL LOCAL CA CHAIN + HOSTNAME VALIDATION (no system trust-store changes)'
  run openssl verify -CAfile certificates/lab/ca.crt -purpose sslserver \
    -verify_hostname secure.example.test certificates/lab/server/server.crt
  echo '$ openssl s_client -connect 127.0.0.1:'"$HTTPS_HOST_PORT"' -servername secure.example.test'
  echo '  -verify_hostname secure.example.test -verify_return_error -CAfile certificates/lab/ca.crt -brief'
  timeout 10 openssl s_client -connect "127.0.0.1:$HTTPS_HOST_PORT" -servername secure.example.test \
    -verify_hostname secure.example.test -verify_return_error -CAfile certificates/lab/ca.crt -brief </dev/null 2>&1
  run openssl x509 -in certificates/lab/server/server.crt -noout -dates -ext subjectAltName;;
03)
  echo 'RECORDED ACTUAL BASELINE curl -I (before hardening / same verified HTTPS lab)'
  echo '$ curl -I --cacert certificates/lab/ca.crt --resolve secure.example.test:18493:127.0.0.1'
  echo '  https://secure.example.test:18493/'
  run cat "$E/baseline-https-headers.txt"
  run python3 scripts/verify-security-headers.py --baseline "$E/baseline-https-headers.txt";;
04)
  echo 'FINAL EXECUTABLE CONFIGURATION (mandatory values unchanged)'
  run cat nginx/default.conf;;
05)
  echo 'LIVE SYNTAX VALIDATION (exit status is checked)'
  run docker compose -p rikkei-ss12-bai03 exec -T nginx nginx -v
  run docker compose -p rikkei-ss12-bai03 exec -T nginx nginx -t
  echo 'ACTUAL LOADED SECURITY DIRECTIVES from nginx -T:'
  docker compose -p rikkei-ss12-bai03 exec -T nginx nginx -T 2>/dev/null |
    grep -E 'server_name|add_header|proxy_hide_header|proxy_pass';;
06)
  echo 'RECORDED ACTUAL SAFE DEPLOYMENT (not a restart/recreate)'
  run cat "$E/graceful-reload-command.txt"
  python3 - <<'PY'
import json
j=json.load(open('docs/evidence/reload-process-verification.json'))
for k in ['container_id','container_started_at','host_master_pid','master_pid','master_start_ticks','workers','backend_host_pid']:
    print(f"{k}:\n before: {j['before'][k]}\n after:  {j['after'][k]}")
print('Assertions:', all(j['checks'].values()))
print('Continuous HTTPS 200 requests:', sum(x['verified'] for x in j['https_requests']), '/', len(j['https_requests']))
PY
  ;;
07)
  echo 'LIVE MANDATORY curl -I / validated CA chain + hostname / no -k'
  head_request /;;
08)
  echo 'LIVE CONTROLLED UPSTREAM ERROR RESPONSES (404 and 500 are intentional)'
  head_request /verification/not-found
  head_request /verification/error;;
09)
  echo 'LIVE HTTP REDIRECTION / path and query preserved / HSTS absent on plaintext'
  run curl --noproxy '*' -sS -I --max-time 5 \
    --resolve "secure.example.test:$HTTP_HOST_PORT:127.0.0.1" \
    "http://secure.example.test:$HTTP_HOST_PORT/health?source=header-lab&item=1"
  echo 'RECORDED verified follow + fixed Host test:'
  grep -E 'Follow redirect|Location:|HTTP/' "$E/redirect-verification.txt";;
10)
  echo 'RECORDED REAL RESPONSE OCCURRENCE COUNTS (case-insensitive parser)'
  python3 - <<'PY'
import json
j=json.load(open('docs/evidence/duplicate-header-verification.json'))
for r in j['responses']:
    print(f"{r['method']:4} {r['path']:30} " + ', '.join(f'{k}={v}' for k,v in r['counts'].items()))
print('Conflicting duplicate values:', j['conflicting_duplicate_values'])
print('Extra header occurrences:', j['extra_occurrences'])
print('verified:', j['verified'])
PY
  ;;
11)
  echo 'GENUINE AUTOMATED VERIFICATION SUMMARY (stored output of run-lab.py)'
  run cat "$E/verification-summary.txt";;
*) exit 2;;
esac
touch ".tmp/evidence-${1}.done"
