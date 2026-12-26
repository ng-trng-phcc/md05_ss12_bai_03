# Preflight thực tế — 27/12/2026

- openSUSE Tumbleweed snapshot 20261120; Hyprland 0.57.2; Kitty 0.51.0.
- Git 2.56.1; GitHub CLI 2.105.0; tài khoản active xác nhận bằng `gh api user`: `ng-trng-phcc`.
- Repository đích chưa tồn tại khi kiểm tra ban đầu.
- Docker client/server 29.9.2-ce; Compose 5.8.0; context `default`.
- Lần gọi Docker ban đầu thất bại vì context default trỏ `/var/run/docker.sock` không tồn tại.
  Đã xác định daemon **rootless sẵn có** tại `/run/user/1000/docker.sock` và chỉ đặt `DOCKER_HOST` cho tiến trình của bài.
  Không sửa context, daemon hay authentication dùng chung.
- RootlessKit 3.3.0, slirp4netns 1.3.4, storage overlayfs, cgroup v2.
- Có cảnh báo rootless không hỗ trợ một số resource limits; fixture Node/Nginx nhẹ, không dựng JVM mới.
- RAM 15 GiB, available khoảng 6.7 GiB; dung lượng `/home` còn 321 GiB; không cần global cleanup.
- OpenSSL host 3.5.3; curl 8.23.0 hỗ trợ HSTS; Python 3.13.18.
- Ba container không liên quan đang chạy; chỉ ghi số lượng công khai để tránh lộ dữ liệu bài khác.
- `ss -ltnp` không thấy listener 18093/18493; orchestrator còn bind thử cả hai cổng trước startup.
- Image Nginx 1.30.9-alpine và node:22-alpine đã có; digest được pin trong Compose, phiên bản runtime ghi riêng.
- Bốn repository phụ thuộc đều sạch khi inspect. Không sửa hoặc copy working tree của chúng.
- Cơ chế ảnh: Kitty screenshot command chụp đúng OS window chuyên biệt, không chụp desktop/agent.
- Không in token thật; không thu thập environment hay shell history không liên quan.
