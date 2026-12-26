#!/usr/bin/env bash
# Reproducible procedure, NOT deterministic private keys or certificate bytes.
set -Eeuo pipefail
umask 077
cd "$(dirname "$0")/.."
D=certificates/lab
mkdir -p "$D/server"
chmod 700 certificates "$D" "$D/server"
verify() {
  openssl verify -CAfile "$D/ca.crt" -purpose sslserver \
    -verify_hostname secure.example.test "$D/server/server.crt"
  openssl x509 -in "$D/ca.crt" -checkend 86400 -noout
  openssl x509 -in "$D/server/server.crt" -checkend 86400 -noout
  cmp <(openssl pkey -in "$D/server/server.key" -pubout 2>/dev/null) \
    <(openssl x509 -in "$D/server/server.crt" -pubkey -noout)
  cmp <(openssl pkey -in "$D/ca.key" -pubout 2>/dev/null) \
    <(openssl x509 -in "$D/ca.crt" -pubkey -noout)
  chmod 600 "$D/ca.key" "$D/server/server.key"
}
if [[ -e "$D/ca.key" || -e "$D/ca.crt" || -e "$D/server/server.key" || -e "$D/server/server.crt" ]]; then
  verify
  exit 0
fi
trap 'rm -f "$D/server.csr" "$D/server.ext"' EXIT
openssl genpkey -algorithm EC -pkeyopt ec_paramgen_curve:P-256 -out "$D/ca.key"
openssl req -new -x509 -key "$D/ca.key" -sha256 -days 365 \
  -subj '/O=Rikkei SS12 E03 Educational/CN=SS12 E03 Local CA' \
  -addext 'basicConstraints=critical,CA:TRUE,pathlen:0' \
  -addext 'keyUsage=critical,keyCertSign,cRLSign' -out "$D/ca.crt"
openssl genpkey -algorithm EC -pkeyopt ec_paramgen_curve:P-256 -out "$D/server/server.key"
openssl req -new -key "$D/server/server.key" -subj '/CN=secure.example.test' -out "$D/server.csr"
cat > "$D/server.ext" <<'EOF'
basicConstraints=critical,CA:FALSE
keyUsage=critical,digitalSignature
extendedKeyUsage=serverAuth
subjectAltName=DNS:secure.example.test
EOF
openssl x509 -req -in "$D/server.csr" -CA "$D/ca.crt" -CAkey "$D/ca.key" \
  -set_serial "0x$(openssl rand -hex 16)" -days 30 -sha256 \
  -extfile "$D/server.ext" -out "$D/server/server.crt"
chmod 644 "$D/ca.crt" "$D/server/server.crt"
verify
openssl x509 -in "$D/server/server.crt" -noout -subject -issuer -dates -ext subjectAltName
