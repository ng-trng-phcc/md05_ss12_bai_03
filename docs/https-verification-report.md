# Báo cáo xác minh HTTPS

## Certificate material

Script `scripts/generate-lab-certificates.sh` tạo:

- local CA `certificates/lab/ca.crt` và private key ignored `ca.key`;
- server certificate `certificates/lab/server/server.crt`;
- server private key ignored `certificates/lab/server/server.key`.

Certificate server có SAN `DNS:secure.example.test`, `serverAuth`, chain tới CA riêng và key permission 0600. Không có private key nào nằm trong repository.

## Actual TLS observations

Evidence `docs/evidence/tls-certificate-verification.txt` ghi output thật của:

```bash
openssl s_client \
  -connect 127.0.0.1:18493 \
  -servername secure.example.test \
  -verify_hostname secure.example.test \
  -verify_return_error \
  -CAfile certificates/lab/ca.crt \
  -brief </dev/null
```

Kết quả ghi nhận TLS 1.3, cipher `TLS_AES_256_GCM_SHA384`, `Verification: OK`, `Verified peername: secure.example.test`. `openssl verify` trả `OK`. Một request với hostname sai bị curl từ chối bằng certificate hostname validation.

## Trust model

Client trust CA tường minh bằng `--cacert`; không cài CA vào hệ điều hành và không dùng `--insecure`.
