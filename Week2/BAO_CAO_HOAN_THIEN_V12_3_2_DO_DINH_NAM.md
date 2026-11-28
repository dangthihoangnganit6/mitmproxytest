# Báo cáo thực thi kiểm thử xác thực chứng chỉ TLS — ASVS V12.3.2

**Ngày thực hiện:** 28/11/2026 (giờ Việt Nam). **Người phụ trách:** Đỗ Đình Nam. **Kết luận:** PASS cho bốn ca E2E bắt buộc trên phiên bản và cấu hình được mô tả dưới đây; ca đối chứng xác nhận rủi ro khi tắt xác thực.

Hướng dẫn dựng lại từ bản clone GitHub và danh mục file nằm trong [README Week2](README.md). Các đường dẫn `docs/` ở mục 3 ghi lại vị trí đã dùng trong lượt thực nghiệm ban đầu; bản bàn giao hiện tại nằm trong `Week2/`.

Yêu cầu [OWASP ASVS 5.0 V12.3.2](https://github.com/OWASP/ASVS/blob/master/5.0/en/0x21-V12-Secure-Communication.md) yêu cầu TLS client xác thực chứng chỉ server trước khi giao tiếp. Đánh giá này tập trung chiều `mitmproxy → upstream`, không đánh giá toàn bộ NFR-SEC-01 hoặc mọi cấu hình triển khai.

## 1. Đối tượng và giới hạn

Checkout thực tế là `7e3817f095598e6ec9206bd277f9aff67622aab7`, phiên bản `mitmproxy 13.0.0.dev`. Tài liệu gốc chỉ định commit `c491986978a6280c29977482cb18698d6523a662`, nhưng commit này không có trong Git object database cục bộ, nên không thể chứng minh kết quả áp dụng cho commit đó. Wheel được build từ checkout hiện có; SHA-256 `0FE422D5B548D3945C1A09A92AB689E14CADD486A0DAD8A2EE0229990CD006DB`. Không sửa mã nguồn production.

Kết luận PASS dựa trên bốn chứng chỉ đại diện cho bốn kịch bản được yêu cầu, trong lab này; không chứng minh xử lý mọi loại chứng chỉ, thu hồi chứng chỉ, các addon tùy biến hoặc tất cả môi trường. `SEC-C05` là đối chứng, không được tính là cấu hình đạt chuẩn.

## 2. Môi trường

| Thành phần | Thực tế |
| :--- | :--- |
| Docker | Desktop 4.100.1; Engine/CLI 29.9.3; Compose 5.7.1; backend Linux WSL2 |
| SUT | wheel checkout trên, chạy trên Python 3.13.18; `mitmdump --version` báo OpenSSL 4.0.3 |
| Công cụ TLS khác | CLI OpenSSL 3.5.9; curl 8.14.1 dùng OpenSSL 3.5.9. Đây là các thư viện khác với OpenSSL mà mitmdump báo. |
| Mạng | Docker bridge `internal`, subnet `172.30.0.0/24`, không publish cổng host. Proxy `.10`, client `.20`, 4 origin `.30`–`.33`; proxy đối chứng `.11`. |
| Tài nguyên | Proxy 1 CPU/1 GB; client và mỗi origin 0,5 CPU/512 MB. |
| Điều kiện mạng | Trên `client` chạy `tc qdisc replace dev eth0 root netem rate 20mbit delay 20ms loss 0%`; kiểm tra qdisc cho thấy 20 Mbit, 20 ms, 0 gói rơi. |
| Phân giải tên | Docker DNS aliases: `valid.test`, `selfsigned.test`, `expired.test`, `wronghost.test`. |

Khác kế hoạch ban đầu: bốn origin dùng Python HTTPS server riêng thay cho Nginx và một origin lỗi dùng chung; tạo PKI bằng `cryptography` thay cho chuỗi lệnh OpenSSL/faketime. Thay đổi này cho phép mỗi hostname phục vụ đúng chứng chỉ độc lập. Image và phụ thuộc được tải qua Internet trong lúc build; các yêu cầu thử nghiệm chạy trong mạng lab `internal`.

## 3. Quá trình thực hiện

1. Kiểm tra Docker: `docker` không có trong PATH PowerShell; phát hiện Docker Desktop qua WSL và kết nối được CLI tại `C:\Users\Think P16\AppData\Local\Programs\DockerDesktop\resources\bin\docker.exe`. WSL integration của Ubuntu không được kích hoạt, nhưng daemon Docker Desktop hoạt động qua CLI Windows.
2. Build wheel từ checkout bằng `uv build --wheel --out-dir docs\asvs_v12_3_2_lab\dist`; build image `asvs-v1232-sut:local` từ [`Dockerfile`](asvs_v12_3_2_lab/Dockerfile), cài wheel và phụ thuộc. Build image nền `python:3.13-slim` có digest `sha256:168d3a5d10f2152f8e8d77b6843ac82c22a846cfefeef7afdf9aa630404e82a7`.
3. Chạy service `pki` trong [`compose.yaml`](asvs_v12_3_2_lab/compose.yaml), tạo CA test và bốn chứng chỉ RSA 2048. `valid`, `expired`, `wronghost` do CA test ký; `selfsigned` tự ký. Chứng chỉ expired hết hạn 27/11/2026 12:26:44 UTC; wronghost có SAN `other-domain.test` thay vì `wronghost.test`. Chi tiết issuer, validity và SAN đã lưu dưới dạng văn bản công khai trong `evidence/*-certificate.txt`.
4. Khởi động proxy an toàn với `ssl_insecure=false`, `ssl_verify_upstream_trusted_ca=/certs/test-root-ca.crt`; client tin `mitmproxy-ca-cert.pem` cho chiều client–proxy. Áp dụng `tc` cho client và gửi HTTPS CONNECT qua proxy.
5. Lượt đầu dùng `openssl s_server -www`: ca hợp lệ trả HTTP 200 nhưng curl báo lỗi 56 `unexpected eof while reading` khi origin đóng TLS. Không dùng lượt này để chấm. Đã thay origin bằng Python HTTPS server có phản hồi hoàn chỉnh, giữ trace lượt đầu và chạy lại cả bốn ca; mỗi lệnh curl lượt cuối exit 0.
6. Khởi động proxy đối chứng `.11` với `ssl_insecure=true` và gửi lại ca tự ký. Thu trace curl, nội dung phản hồi, log proxy, phiên bản và thông số mạng.
7. Dừng bảy container thuộc project lab sau khi thu bằng chứng; container, mạng, image và tệp được giữ lại để kiểm tra hoặc chạy tiếp.

Lệnh điển hình khi thư mục hiện tại là `docs/asvs_v12_3_2_lab` (thay `$docker` bằng đường dẫn CLI như trên):

```powershell
$docker = 'C:\Users\Think P16\AppData\Local\Programs\DockerDesktop\resources\bin\docker.exe'
& $docker compose build
& $docker compose run --rm pki
& $docker compose up -d proxy client valid selfsigned expired wronghost proxy-insecure
& $docker compose exec -T client tc qdisc replace dev eth0 root netem rate 20mbit delay 20ms loss 0%
& $docker compose exec -T client curl --silent --show-error --noproxy invalid.test --max-time 20 --proxy http://172.30.0.10:8080 --cacert /state/mitmproxy-ca-cert.pem --trace-ascii /evidence/valid-final.trace --output /evidence/valid-final.body --write-out 'HTTP_STATUS=%{http_code}' https://valid.test/
```

Thay hostname và tên trace/body để chạy các ca còn lại; với đối chứng dùng proxy `172.30.0.11:8080` và `https://selfsigned.test/`. `pki` tạo lại và ghi đè chứng chỉ trong thư mục lab nếu chạy lại; chỉ chạy khi chủ ý tạo bộ chứng chỉ mới. Cần build wheel lại khi mã nguồn thay đổi. CA và private key ở `certs/` và `state/` chỉ dùng thử nghiệm, được loại khỏi Git; không sử dụng chúng trong môi trường thật.

## 4. Kết quả chi tiết

| Ca | Dữ liệu và cấu hình | Kết quả thực tế | Đánh giá |
| :--- | :--- | :--- | :--- |
| SEC-C01 | CA tin cậy, SAN `valid.test`, còn hạn; xác thực bật | HTTP 200, curl exit 0; proxy kết nối `172.30.0.30:443`. | PASS |
| SEC-C02 | `selfsigned.test` tự ký, không nằm trong CA tin cậy; xác thực bật | HTTP 502; proxy: `Certificate verify failed: self-signed certificate`. | PASS |
| SEC-C03 | `expired.test`, CA tin cậy, hết hạn; xác thực bật | HTTP 502; proxy: `Certificate verify failed: certificate has expired`. | PASS |
| SEC-C04 | `wronghost.test`, chứng chỉ CA tin cậy nhưng SAN `other-domain.test`; xác thực bật | HTTP 502; proxy: `Certificate verify failed: hostname mismatch`. | PASS |
| SEC-C05 | `selfsigned.test`; `ssl_insecure=true` | HTTP 200, curl exit 0; proxy đối chứng kết nối tới origin. | PASS đối chứng; cấu hình không an toàn |

HTTP 200 ở dòng `CONNECT` trong trace chỉ là proxy chấp nhận đường hầm, không phải kết quả cuối. Tương tự, `SSL certificate verify ok` trong curl là xác thực chứng chỉ **proxy** bởi client; việc xác thực **upstream** được chứng minh bằng log `mitmdump` và HTTP response cuối. HTTP 502 là response ứng dụng từ proxy, vì vậy curl mặc định vẫn exit 0; kết luận căn cứ cả HTTP status và log nguyên nhân.

### 4.1. Bộ testcase tự động và kết quả chạy

Bộ pytest nằm tại [`test_certificate_validation.py`](asvs_v12_3_2_lab/test_certificate_validation.py). Năm biến thể tham số tương ứng trực tiếp `SEC-C01`–`SEC-C05` trong bảng trên. Mỗi ca gọi `curl` trong container client, sử dụng CA của proxy, kiểm tra lệnh chạy thành công, mã HTTP **cuối cùng** và nội dung phản hồi. Ba ca lỗi yêu cầu nội dung chứa đúng nguyên nhân (`self-signed certificate`, `certificate has expired`, `hostname mismatch`); hai ca chấp nhận yêu cầu HTTP 200 và nội dung từ origin. Nếu Docker, TLS hay mạng gặp lỗi, ca kiểm thử thất bại kèm thông báo thay vì tự động coi là PASS.

Lượt chạy tự động ngày 28/11/2026 lúc 19:41 giờ Việt Nam: **5 passed, 0 failed, 0 skipped; 1,97 giây**. Chi tiết từng ca nằm trong [JUnit XML](asvs_v12_3_2_lab/evidence/testcases-junit.xml); [log proxy của lượt tự động](asvs_v12_3_2_lab/evidence/proxy-automated.log) là bằng chứng bổ sung. Đây là lượt chạy mới, độc lập với các trace thủ công ở mục 5. Pytest kiểm tra phản hồi HTTP; log proxy được lưu và đối chiếu riêng, không được pytest tự động kiểm tra.

**Chạy lại trên máy này:** từ thư mục gốc `F:\Final_Testing`, bảo đảm Docker Desktop đang chạy, image `asvs-v1232-sut:local` đã được build và các chứng chỉ trong bản `Week2` còn phù hợp:

```powershell
$env:UV_CACHE_DIR = 'F:\Final_Testing\.uv-cache'
$env:ASVS_DOCKER = 'C:\Users\Think P16\AppData\Local\Programs\DockerDesktop\resources\bin\docker.exe'
& $env:ASVS_DOCKER compose -f Week2/asvs_v12_3_2_lab/compose.yaml up -d --no-build proxy client valid selfsigned expired wronghost proxy-insecure
& $env:ASVS_DOCKER compose -f Week2/asvs_v12_3_2_lab/compose.yaml exec -T client tc qdisc replace dev eth0 root netem rate 20mbit delay 20ms loss 0%
uv run pytest Week2/asvs_v12_3_2_lab/test_certificate_validation.py -v -o cache_dir=Week2/asvs_v12_3_2_lab/.pytest_cache --junitxml=Week2/asvs_v12_3_2_lab/evidence/testcases-junit-new.xml
& $env:ASVS_DOCKER compose -f Week2/asvs_v12_3_2_lab/compose.yaml stop
```

Lệnh JUnit dùng tên `testcases-junit-new.xml` để giữ kết quả đã bàn giao; chạy tiếp với cùng tên sẽ ghi đè file mới đó. Test không tự khởi động/dừng container, không tạo lại chứng chỉ và không tự lưu trace curl. Chứng chỉ hợp lệ trong bộ hiện tại hết hạn ngày 28/12/2026 12:26:44 UTC; sau thời điểm đó cần chủ động tạo lại bộ PKI theo mục 3, chạy lại toàn bộ ca và lưu bằng chứng mới. Service `pki` ghi đè khóa/chứng chỉ của lab; không thay thế hoặc sửa bằng chứng của lượt chạy cũ.

## 5. Bằng chứng

* [Log hai proxy](asvs_v12_3_2_lab/evidence/proxy.log), gồm cả hai lượt chạy; các dòng `12:28` UTC là lượt cuối bốn ca chính, `12:29` UTC là đối chứng.
* Trace và body lượt cuối: [hợp lệ](asvs_v12_3_2_lab/evidence/valid-final.trace), [tự ký](asvs_v12_3_2_lab/evidence/selfsigned-final.trace), [hết hạn](asvs_v12_3_2_lab/evidence/expired-final.trace), [sai hostname](asvs_v12_3_2_lab/evidence/wronghost-final.trace), [đối chứng](asvs_v12_3_2_lab/evidence/insecure-final.trace); body nằm cùng thư mục với đuôi `.body`.
* Thông tin chứng chỉ: [CA](asvs_v12_3_2_lab/evidence/test-root-ca-certificate.txt), [hợp lệ](asvs_v12_3_2_lab/evidence/valid-certificate.txt), [tự ký](asvs_v12_3_2_lab/evidence/selfsigned-certificate.txt), [hết hạn](asvs_v12_3_2_lab/evidence/expired-certificate.txt), [sai hostname](asvs_v12_3_2_lab/evidence/wronghost-certificate.txt).
* Phiên bản và mạng: [mitmdump](asvs_v12_3_2_lab/evidence/mitmdump-version.txt), [OpenSSL CLI](asvs_v12_3_2_lab/evidence/openssl-version.txt), [Docker](asvs_v12_3_2_lab/evidence/docker-version.txt), [Compose](asvs_v12_3_2_lab/evidence/compose-version.txt), [curl](asvs_v12_3_2_lab/evidence/curl-version.txt), [tc qdisc](asvs_v12_3_2_lab/evidence/network-qdisc.txt).
* Trước đó đã chạy component tests liên quan bằng `uv run pytest`: 5 passed, 24 deselected, 3 warnings. Kết quả này bổ trợ, không thay thế E2E.

## 6. Nhận xét và khuyến nghị

Cấu hình `ssl_insecure=false` với CA test chỉ định đã đạt 4/4 ca; mã `tlsconfig.py` lựa chọn `VERIFY_PEER` và đặt điều kiện kiểm tra DNS/IP, còn `net/tls.py` nạp trust store. Không thể kết luận toàn bộ NFR về phiên bản giao thức, cipher hoặc chiều client–proxy chỉ từ những ca này. Không bật `ssl_insecure` trong triển khai thật; nếu dùng CA nội bộ, cấu hình CA tin cậy cụ thể, bảo vệ private key và giám sát lỗi xác thực. Khi cần chứng minh cho commit được chỉ định ban đầu, đưa đúng commit vào workspace và lặp lại quy trình.

**Đánh giá độ đầy đủ:** Báo cáo đã có mục tiêu, phạm vi, phiên bản và sai khác môi trường, năm testcase, điều kiện kiểm thử, kết quả, bằng chứng, lệnh chạy lại và giới hạn kết luận. Còn hai giới hạn quan trọng: chưa kiểm thử commit ban đầu `c491986…` do không có trong kho cục bộ; và bộ ca này không bao phủ toàn bộ NFR-SEC-01 hay mọi trường hợp chứng chỉ. Vì vậy, báo cáo đủ cho kết quả năm ca trên checkout đã nêu, chưa đủ để khẳng định toàn bộ dự án hoặc commit ban đầu đạt chuẩn.
