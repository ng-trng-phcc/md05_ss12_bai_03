# Module 05 · Session 12 · Exercise 03

## Nginx HTTP Security Headers — Clickjacking, MIME-Sniffing and HTTPS Enforcement

Bài thực hành này cấu hình ba HTTP security headers tại Nginx HTTPS reverse proxy:

```nginx
add_header X-Frame-Options "SAMEORIGIN" always;
add_header X-Content-Type-Options "nosniff" always;
add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
```

Kết quả được kiểm tra bằng **HTTP request thực tế**, không phải bằng cách tìm chuỗi trong file cấu hình. Laboratory dùng hostname dành riêng cho thử nghiệm `secure.example.test`, một local CA riêng, Nginx độc lập và backend giáo dục nội bộ trên port 8080.

## Trả lời trực tiếp yêu cầu coursework

Đây là cấu hình tham chiếu đúng hostname và certificate path của đề bài, được giữ nguyên trong `nginx/reference/app.conf`:

```nginx
server {
    listen 443 ssl;

    server_name secure.example.com;

    ssl_certificate /etc/nginx/ssl/server.crt;
    ssl_certificate_key /etc/nginx/ssl/server.key;

    add_header X-Frame-Options "SAMEORIGIN" always;

    add_header X-Content-Type-Options "nosniff" always;

    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;

    location / {
        proxy_pass http://localhost:8080;
    }
}
```

`secure.example.com` chỉ là hostname minh hoạ trong coursework. Không có request tới hạ tầng công khai và không có chứng thư public được xin cho hostname đó.

Production deployment sequence được yêu cầu:

```bash
sudo nginx -t && sudo systemctl reload nginx
```

Production verification command được yêu cầu:

```bash
curl -I https://secure.example.com/
```

Hai lệnh trên chỉ là tham chiếu vận hành production; không được thực thi trên một public server không liên quan.

## Laboratory có thể chạy lại

```bash
export DOCKER_HOST=unix:///run/user/$(id -u)/docker.sock
cd /home/white_ember/DevOps-Lab/md05_ss12_bai_03
bash scripts/verify-nginx-security.sh
```

Lệnh trên:

1. tạo/kiểm tra local CA và certificate có SAN `DNS:secure.example.test`;
2. xác nhận Compose và bind ports loopback `18093`/`18493`;
3. chạy baseline HTTPS khi ba header còn vắng mặt;
4. ghi nhận response thực tế và kiểm tra TLS bằng CA tường minh;
5. thay configuration bằng bản hardened;
6. chạy `nginx -t && nginx -s reload` trong đúng container;
7. xác minh HEAD, GET, các response 200/403/404/500, redirect và duplicate headers;
8. ghi bằng chứng dưới `docs/evidence/`.

Request HTTPS thực tế của laboratory:

```bash
curl -I \
  --cacert certificates/lab/ca.crt \
  --resolve "secure.example.test:18493:127.0.0.1" \
  "https://secure.example.test:18493/"
```

Không dùng `-k`/`--insecure`. Trust được cấp rõ ràng bằng `--cacert`; hệ điều hành global trust store không bị thay đổi.

## Ý nghĩa ba headers

### `X-Frame-Options: SAMEORIGIN`

`SAMEORIGIN` cho phép document được frame khi các ancestor frame cùng origin (scheme + hostname + port). Nó giảm rủi ro clickjacking/cross-site UI redressing, nhưng ít chặt hơn `DENY`. Header này không phải biện pháp chống XSS. Với chính sách framing phức tạp hơn, CSP `frame-ancestors` là lựa chọn hiện đại hơn.

### `X-Content-Type-Options: nosniff`

`nosniff` yêu cầu browser tôn trọng MIME type đã quảng bá và chặn các script/style có type không phù hợp trong các context áp dụng. Do đó server vẫn phải khai báo `Content-Type` đúng. Header không sanitize JavaScript, HTML hay input; nó không phải XSS defense toàn diện.

### `Strict-Transport-Security: max-age=31536000; includeSubDomains`

- `31536000` giây = 365 ngày.
- Browser hỗ trợ HSTS ghi nhớ rằng host phải dùng HTTPS trong thời hạn đó.
- `includeSubDomains` mở rộng policy tới các subdomain phù hợp.
- Policy được thiết lập qua response HTTPS hợp lệ; header trên plaintext HTTP bị browser bỏ qua.
- Lần truy cập HTTP đầu tiên có thể xảy ra trước khi browser biết policy, trừ các cơ chế như preload.
- HSTS state có thể tồn tại sau khi server đổi cấu hình; certificate failure vì vậy có thể gây gián đoạn vận hành.
- Bật `includeSubDomains` trên domain thật cần audit tất cả subdomain.
- Bài này không submit domain nào vào public HSTS preload list và không thêm `preload`.

## Vì sao dùng `always`

Nginx `add_header` mặc định chỉ áp dụng cho một số response status. `always` làm header được thêm bất kể status, nên policy vẫn xuất hiện trong các response lỗi phù hợp. Evidence thật gồm upstream `404`/`500` và Nginx-generated `403`.

Nginx inheritance cũng được kiểm tra: nếu child `location` tự định nghĩa `add_header`, các directive ở parent có thể không còn được kế thừa theo mô hình truyền thống. Laboratory không định nghĩa `add_header` riêng trong child location; `nginx -T` được lưu để audit effective configuration.

Backend không tự gửi ba header. Nginx là owner có chủ ý và dùng `proxy_hide_header` chỉ cho đúng ba field này để tránh duplicate/conflicting values.

## Giới hạn liên quan XSS

Ba header này không phải comprehensive XSS protection. Cần kết hợp context-aware output encoding, validation/sanitization phù hợp, safe DOM APIs, framework defaults và Content Security Policy. File `nginx/reference/optional-csp.conf` chỉ là ví dụ cần compatibility testing; không bật trong mandatory final configuration. Không dùng header obsolete `X-XSS-Protection` như một substitute.

## Kết quả chạy thực tế

Automated verifier đã tạo evidence hiện tại trong `docs/evidence/verification-summary.txt`. Trạng thái browser-level được ghi chính xác là:

```text
Security header delivery: VERIFIED.
Browser enforcement: Explained through authoritative documentation.
Independent browser enforcement tests: NOT EXECUTED.
```

Không tuyên bố `curl -I` chứng minh browser enforcement. Đây là kiểm tra delivery, TLS, status coverage và reload/process continuity.

## Source provenance

| Nguồn | Commit đã inspect | Phạm vi dùng |
|---|---|---|
| `md05_ss11_bai_03` | `38675db280eadf8b78f898cc4d72048429d38ebf` | Mẫu HTTPS lab, local certificate script, loopback mapping |
| `md05_ss11_bai_04` | `ffc428395c4b27f19bbcd9a1b9ad4f7be418b56f` | Mẫu graceful reload/process evidence |
| `md05_ss12_bai_01` | `9176799c4fc528b62bb9885b2fadeeca30a91c2e` | Nginx 1.30.9 image, shared namespace, Node fixture style |
| `md05_ss12_bai_02` | `d67df2d2365dd86b30977b228adae826ff154b68` | Source provenance/reload reporting pattern; không copy backend timeout logic |

Repository này độc lập, không sửa các repository trên và không copy working tree đang được chỉnh sửa.

## Cấu trúc chính

- `docs/legacy/app.conf`: original supplied HTTPS reference, không header.
- `nginx/reference/app.conf`: exact coursework reference, có ba headers.
- `nginx/default.conf`: executable local hardened configuration.
- `backend/server.mjs`: synthetic HTML/JSON/404/500 backend, không inject ba headers.
- `scripts/generate-lab-certificates.sh`: tạo local CA/server certificate, private keys ignored.
- `scripts/verify-security-headers.py`: parser response thực tế, case-insensitive, duplicate-aware.
- `scripts/verify-nginx-security.sh`: orchestration bounded, scoped Compose, reload gate, evidence.
- `homework/session_12/exercise_03/`: authentic screenshots và command log.

## Cleanup

Sau khi chụp screenshot và audit xong:

```bash
export DOCKER_HOST=unix:///run/user/$(id -u)/docker.sock
bash scripts/cleanup-lab.sh
```

Lệnh chỉ stop/remove container/network của project `rikkei-ss12-bai03`. Không chạy global Docker cleanup, không gỡ certificate không liên quan và không sửa trust store.
