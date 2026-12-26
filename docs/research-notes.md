# Ghi chú nghiên cứu chính thức

Ngày đọc tài liệu: 2026-12-27. Tài liệu được chọn theo Nginx/HTTP API hiện hành trong lab.

## Nginx

- [ngx_http_headers_module](https://nginx.org/en/docs/http/ngx_http_headers_module.html): cú pháp `add_header name value [always];`; mặc định chỉ áp dụng cho tập status nhất định; `always` áp dụng bất kể status. Tài liệu cũng mô tả inheritance: parent headers được kế thừa khi current level không có `add_header`. Nginx 1.29.3 mới có `add_header_inherit`; lab dùng configuration không phụ thuộc directive mới này.
- [ngx_http_ssl_module](https://nginx.org/en/docs/http/ngx_http_ssl_module.html): `listen ... ssl`, certificate/key PEM, `ssl_protocols TLSv1.2 TLSv1.3`, hostname/SNI và các SSL variables. Lab dùng TLS 1.2/1.3.
- [ngx_http_proxy_module](https://nginx.org/en/docs/http/ngx_http_proxy_module.html): `proxy_pass`, `proxy_set_header`, `proxy_hide_header`. Lab giữ `proxy_pass http://localhost:8080` đúng topology shared network namespace.
- [Controlling nginx](https://nginx.org/en/docs/control.html): HUP reload đọc lại config, bắt đầu workers mới, old workers graceful shutdown; master process giữ nguyên. Đây là mô hình được kiểm tra bằng PID/start ticks và continuous requests.

## Browser/header semantics

- [MDN X-Frame-Options](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/X-Frame-Options): `SAMEORIGIN` cho phép framing khi ancestor frames cùng origin; `DENY` chặt hơn; CSP `frame-ancestors` linh hoạt hơn.
- [MDN X-Content-Type-Options](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/X-Content-Type-Options): `nosniff` tắt MIME sniffing; script/style sai MIME có thể bị block; Content-Type đúng vẫn cần thiết.
- [MDN Strict-Transport-Security](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Strict-Transport-Security): HSTS chỉ có hiệu lực sau HTTPS hợp lệ; HTTP response bị bỏ qua; browser nâng cấp các request tương lai, không cho bypass certificate errors và `includeSubDomains` áp dụng policy cho subdomain.
- [OWASP Secure Headers Project](https://owasp.org/www-project-secure-headers/): security headers là defense-in-depth, không thay thế secure application design.

## Compatibility findings

- Image thực tế: `nginx:1.30.9-alpine` với digest `sha256:83cc137be6094da4a311e2882a048eb15d463ff06250f4c05dd611d27468bdce`.
- Nginx image hỗ trợ ba `add_header ... always` directives và proxy directives trong config cuối; `nginx -t`/`nginx -T` đã chạy trong container.
- Lab không dùng `add_header_inherit` vì không cần và muốn tương thích rộng với phiên bản cũ hơn.
- Curl xác minh response field name không phân biệt hoa thường qua parser Python `email.message`/`get_all`.
- Nginx và backend đều không tự thêm ba security headers trong baseline; Nginx được xác nhận là owner duy nhất trong final response.

## Header duplication và inheritance

Nginx `add_header` có thể thêm field thay vì thay upstream field. Vì vậy backend fixture không phát header; final Nginx dùng `proxy_hide_header` đúng ba tên mandatory. Validator đếm occurrence thực tế cho mọi response; duplicate/conflicting values đều phải là 0.

## HTTPS certificate validation

Local CA và server certificate nằm ngoài Git. Certificate có SAN `DNS:secure.example.test`, `extendedKeyUsage=serverAuth`, chain tới CA riêng, và curl chỉ trust qua `--cacert certificates/lab/ca.crt`. Không dùng `curl -k`, không request public certificate, không sửa system trust store.

## XSS limitation

Ba header không tạo thành XSS defense hoàn chỉnh. Cần output encoding theo context, input handling an toàn, CSP và framework defaults. Bài này cố ý không enable restrictive CSP chưa test và không thêm obsolete `X-XSS-Protection`.
