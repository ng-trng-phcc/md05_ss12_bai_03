# Kiến trúc luồng bảo vệ header

```text
curl / browser client
        |
        | TLS 1.3, CA trust tường minh, SNI secure.example.test
        v
Nginx 1.30.9-alpine
  - HTTP :80 -> fixed HTTPS 301
  - HTTPS :443 -> add_header x3 always
  - proxy_hide_header x3 (Nginx ownership)
  - proxy_pass http://localhost:8080
        |
        v
Backend Node 22 fixture
  - HTML /
  - JSON /health và /api/products
  - intentional 404 /verification/not-found
  - intentional 500 /verification/error
  - no mandatory security headers
```

## Vì sao topology được cô lập

- Compose project: `rikkei-ss12-bai03`.
- Nginx publish loopback `127.0.0.1:18093 -> 80` và `127.0.0.1:18493 -> 443`.
- Backend không publish port riêng; dùng `network_mode: service:nginx`, nên upstream `localhost:8080` giữ đúng original architecture.
- Config và certificate mount read-only.
- Không privileged, không host network, không Docker socket.

## Ownership policy

Backend intentionally returns only application headers. Nginx owns exactly:

```text
X-Frame-Options: SAMEORIGIN
X-Content-Type-Options: nosniff
Strict-Transport-Security: max-age=31536000; includeSubDomains
```

`proxy_hide_header` chỉ ẩn ba field nếu upstream bất ngờ thêm chúng, không ẩn unrelated security headers. `nginx -T` và actual response parser audit cả inheritance lẫn final duplication.

## Reload lifecycle

```text
candidate config -> nginx -t -> nginx -s reload (HUP)
                           |
                           +-> same container / same master
                           +-> new worker PID
                           +-> old worker graceful shutdown
                           +-> HTTPS requests continue
```

Master PID, process start ticks, container ID, backend ID và continuous HTTPS requests được lưu ở `docs/evidence/reload-process-verification.json`.
