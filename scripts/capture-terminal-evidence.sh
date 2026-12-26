#!/usr/bin/env bash
# Capture only our own dedicated Kitty window through its local control socket.
set -Eeuo pipefail
cd "$(dirname "$0")/.."
ROOT=$PWD
SOCKET=/tmp/opencode/ss12-bai03-proof.sock
OUT=homework/session_12/exercise_03
mkdir -p "$OUT" docs/evidence/screenshot-ocr
[[ -S $SOCKET ]] || { echo 'Launch the dedicated assignment Kitty first.' >&2; exit 1; }
capture() {
  local section=$1 filename=$2 expected=$3 id
  rm -f ".tmp/evidence-$section.done"
  id=$(kitten @ --to "unix:$SOCKET" launch --type=overlay --hold --cwd "$ROOT" \
    --title 'SS12 E03 - Assignment Evidence Only' "$ROOT/scripts/evidence-screen.sh" "$section")
  # Rendering delay for a small local terminal command; no background job polling.
  sleep 2
  [[ -f .tmp/evidence-$section.done ]] || { echo "Evidence command did not finish: $section" >&2; return 1; }
  kitten @ --to "unix:$SOCKET" screenshot --match "id:$id" "$ROOT/$OUT/$filename"
  tesseract "$OUT/$filename" stdout 2>/dev/null > "docs/evidence/screenshot-ocr/${filename%.png}.txt"
  grep -Eqi "$expected" "docs/evidence/screenshot-ocr/${filename%.png}.txt"
  kitten @ --to "unix:$SOCKET" close-window --match "id:$id"
}
capture 01 01_original_nginx_https_configuration.png 'ORIGINAL COURSEWORK'
capture 02 02_local_tls_certificate_verified.png 'Verification: OK'
capture 03 03_baseline_https_headers_missing.png 'baseline'
capture 04 04_nginx_security_headers_configuration.png 'includeSubDomains'
capture 05 05_nginx_configuration_test_success.png 'successful'
capture 06 06_nginx_graceful_reload_verified.png 'master_start'
capture 07 07_curl_security_headers_verified.png 'max-age'
capture 08 08_security_headers_on_error_responses.png '500'
capture 09 09_http_to_https_redirect_verified.png '301 Moved Permanently'
capture 10 10_security_headers_no_duplicates.png 'duplicate'
capture 11 11_security_header_verification_passed.png 'Overall mandatory'
sha256sum "$OUT"/*.png > "$OUT/screenshots.sha256"
sha256sum -c "$OUT/screenshots.sha256"
