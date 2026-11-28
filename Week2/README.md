# Week2 — Kiểm thử xác thực chứng chỉ TLS

Bộ tài liệu và Docker lab kiểm thử `mitmproxy` theo OWASP ASVS 5.0 V12.3.2. Thực nghiệm đã ghi nhận bốn ca bắt buộc và một ca đối chứng; kết luận chỉ áp dụng cho checkout, cấu hình và phạm vi nêu trong báo cáo.

## Các file chính

- [Báo cáo thực thi, kết quả và giới hạn](BAO_CAO_HOAN_THIEN_V12_3_2_DO_DINH_NAM.md).
- [Testcase tự động pytest](asvs_v12_3_2_lab/test_certificate_validation.py).
- [Cấu hình Docker Compose](asvs_v12_3_2_lab/compose.yaml) và [Dockerfile](asvs_v12_3_2_lab/Dockerfile).
- [Kết quả pytest JUnit](asvs_v12_3_2_lab/evidence/testcases-junit.xml), [log proxy lần chạy tự động](asvs_v12_3_2_lab/evidence/proxy-automated.log) và các trace, chứng chỉ công khai tại `asvs_v12_3_2_lab/evidence/`.

## Chạy từ bản clone GitHub

Cần clone **toàn bộ repository** chứa mã nguồn `mitmproxy`, không chỉ thư mục `Week2`; cài `uv`, Docker Engine và Docker Compose, bật Docker. Wheel được build từ checkout hiện tại: ghi lại commit `git rev-parse HEAD` khi chạy và không đồng nhất kết quả mới với kết quả gốc nếu commit khác. Build image cần Internet. Các lệnh dưới đây dùng PowerShell tại thư mục gốc repository:

```powershell
$env:ASVS_DOCKER = 'docker' # Nếu docker không có trong PATH, đặt đường dẫn đầy đủ tới docker.exe.
uv build --wheel --out-dir Week2/asvs_v12_3_2_lab/dist
& $env:ASVS_DOCKER compose -f Week2/asvs_v12_3_2_lab/compose.yaml build
& $env:ASVS_DOCKER compose -f Week2/asvs_v12_3_2_lab/compose.yaml run --rm pki
& $env:ASVS_DOCKER compose -f Week2/asvs_v12_3_2_lab/compose.yaml up -d --no-build proxy client valid selfsigned expired wronghost proxy-insecure
& $env:ASVS_DOCKER compose -f Week2/asvs_v12_3_2_lab/compose.yaml exec -T client tc qdisc replace dev eth0 root netem rate 20mbit delay 20ms loss 0%
uv run pytest Week2/asvs_v12_3_2_lab/test_certificate_validation.py -v -o cache_dir=Week2/asvs_v12_3_2_lab/.pytest_cache --junitxml=Week2/asvs_v12_3_2_lab/evidence/testcases-junit-new.xml
& $env:ASVS_DOCKER compose -f Week2/asvs_v12_3_2_lab/compose.yaml stop
```

Chờ các container khởi động hoàn toàn trước khi chạy pytest. Mỗi biến thể pytest kiểm tra mã HTTP cuối và nội dung phản hồi; tham khảo log proxy để đối chiếu nguyên nhân TLS. Tệp `testcases-junit-new.xml` sẽ bị ghi đè nếu dùng lại chính tên này. `tc` yêu cầu Docker cấp `NET_ADMIN` cho container client; nếu bị môi trường từ chối, ghi rõ sai khác khi báo cáo.

Trên bản clone mới, `dist/`, `certs/` và `state/` chưa có sẵn vì `.gitignore` loại wheel, khóa và trạng thái tạo cục bộ. Lệnh `uv build` tạo wheel; `pki` tạo CA và bốn chứng chỉ test; proxy tạo CA riêng trong `state/`. **Chỉ chạy `pki` khi chủ ý tạo lại chứng chỉ**, vì lệnh ghi đè các khóa và chứng chỉ lab đang có. Nếu `dist/` chứa nhiều wheel cũ, hãy chỉ dùng một wheel tương ứng checkout cần thử trước khi build image. Kết quả JUnit và chứng chỉ công khai đã lưu trong `evidence/` thuộc lượt thực nghiệm cũ, không tự thay đổi theo chứng chỉ mới.

Nếu cần build lại wheel sau khi thay đổi mã nguồn, ghi nhận commit và mã băm wheel mới rồi lặp lại các ca. Không dùng CA hoặc private key của lab cho hệ thống thật; không ép Git thêm `certs/` hoặc `state/`.

## Lưu ý khi chia sẻ

Các file `evidence/` là kết quả thực tế, có thể chứa tên máy, đường dẫn hoặc thông tin phiên bản của môi trường kiểm thử. Xem lại trước khi công khai. Mạng của lab dùng `172.30.0.0/24`; nếu subnet đã được mạng Docker khác sử dụng, cần điều chỉnh subnet **và các địa chỉ tĩnh** trong Compose trước khi chạy.
