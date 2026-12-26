# Kết quả xác minh runtime

Đây là diễn giải từ output và JSON được ghi trong `docs/evidence/`, không phải kết quả hardcode.

```text
Baseline HTTPS connectivity: PASS
Baseline required security headers: ABSENT
Corrected Nginx configuration: PASS
Nginx syntax validation: PASS
Graceful configuration reload: PASS
Nginx master process unchanged: PASS
TLS certificate chain validation: PASS
TLS hostname verification: PASS
X-Frame-Options: SAMEORIGIN
X-Content-Type-Options: nosniff
Strict-Transport-Security: max-age=31536000; includeSubDomains
HEAD response verification: PASS
GET response verification: PASS
HTTP 200 security headers: PASS
HTTP 403 security headers: PASS
HTTP 404 security headers: PASS
HTTP 500 security headers: PASS
Conflicting duplicate values: 0
HTTP-to-HTTPS redirect: 301; follow result 200 after 1 hop
Browser-level enforcement tests: NOT EXECUTED
Overall mandatory verification: PASS
```

## Evidence mapping

- Baseline response: `baseline-https-headers.txt`.
- Final HEAD response: `optimized-https-headers.txt`.
- Final effective configuration: `effective-nginx-configuration.txt`.
- Status matrix: `security-header-status-matrix.json`.
- HEAD/GET and body behavior: `head-get-header-comparison.json`, `head-wire-verification.json`.
- TLS: `tls-certificate-verification.txt`.
- Reload/process: `reload-process-verification.json`.
- Redirect: `redirect-verification.txt`.
- Duplicate audit: `duplicate-header-verification.json`.
- Overall output: `verification-summary.txt`.

Intentional 404/500 endpoints are test fixtures, not unexpected application failures.

## Scope limitation

Security header delivery is verified. Browser enforcement was not independently executed; it is explained using Nginx, MDN and OWASP documentation. This assignment is not a complete penetration test.
