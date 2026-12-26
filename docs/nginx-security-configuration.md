# Cấu hình Nginx và quyết định hardening

## Original supplied configuration

`docs/legacy/app.conf` giữ nguyên server block được cung cấp. Nó không phải syntax-invalid; thiếu header là thiếu defense-in-depth chứ không chứng minh ứng dụng exploitable.

## Corrected executable configuration

```nginx
server {
    listen 443 ssl;
    server_name secure.example.test;
    ssl_certificate /etc/nginx/ssl/server.crt;
    ssl_certificate_key /etc/nginx/ssl/server.key;
    ssl_protocols TLSv1.2 TLSv1.3;

    add_header X-Frame-Options "SAMEORIGIN" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;

    location = /verification/nginx-error { return 403; }
    location / {
        proxy_pass http://localhost:8080;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_hide_header X-Frame-Options;
        proxy_hide_header X-Content-Type-Options;
        proxy_hide_header Strict-Transport-Security;
    }
}
```

TLS protocol restriction and forwarding headers are implementation choices, separate from the three mandatory assignment values. No obsolete security headers were added.

## HTTP redirect

Plain HTTP uses a fixed intended host and preserves `$request_uri`. It intentionally has no HSTS response; HSTS is learned over authenticated HTTPS. Host injection does not change the redirect target.

## Header inheritance

Server-level `add_header ... always` is inherited by child locations only when child does not introduce its own `add_header` directives under traditional behavior. The controlled Nginx error and proxied 404/500 verify that all required headers survive relevant paths. Effective `nginx -T` is stored in evidence.
