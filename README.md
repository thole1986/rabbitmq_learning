# Học RabbitMQ với Python

Dự án có hai ví dụ để so sánh cách RabbitMQ phân phối tin. Với queue `hello`, các consumer chia nhau nhận tin. Với fanout exchange `br_exchange`, mỗi subscriber có một queue riêng và nhận đủ mọi tin phát sau khi đăng ký.

Các lệnh dưới đây dùng **PowerShell trên Windows**. Mở mỗi terminal tại thư mục gốc chứa [rabbitmq_config.py](rabbitmq_config.py). Nếu đã cài thư viện và RabbitMQ đang chạy, bạn có thể [thử ngay với watchfiles](#chạy-với-watchfiles).

## Chuẩn bị lần đầu

Cần Python, `uv` và Docker Desktop nếu chạy RabbitMQ bằng Docker. Dự án đã được thử với Python 3.12. Thay đường dẫn bên dưới nếu bạn lưu dự án ở nơi khác.

```powershell
Set-Location D:\my_coding\rabbitmq_learning
if (-not (Test-Path .venv)) { uv venv --python 3.12 }
uv pip install -r requirements.txt watchfiles
uv run watchfiles --version
```

`watchfiles` là công cụ tùy chọn, được cài thêm bên cạnh các thư viện trong [requirements.txt](requirements.txt). Các lệnh `uv run` bên dưới dùng môi trường `.venv` của dự án.

Nếu chưa có `.env`, tạo file này cạnh [docker-compose.yml](docker-compose.yml). Ví dụ cho broker mới trên máy cá nhân, hãy thay mật khẩu mẫu trước khi chạy.

```dotenv
RABBITMQ_DEFAULT_USER=demo_user
RABBITMQ_DEFAULT_PASS=thay_bang_mat_khau_cua_ban
```

Nếu đã có RabbitMQ, dùng tài khoản hiện tại của broker. Giữ `.env` riêng tư. Để khởi động broker của dự án, mở Docker Desktop rồi chạy hai lệnh sau.

```powershell
docker compose up -d rabbitmq
docker compose ps
```

Đợi trạng thái `healthy`. Python kết nối qua cổng `5672`. Bạn có thể đăng nhập [RabbitMQ Management](http://localhost:15672) bằng tài khoản trong `.env` để xem exchange và queue.

## Chạy với watchfiles

**Mục tiêu của bài thử** là sửa một tin trong code, lưu file và thấy cả hai subscriber nhận tin mới. Mở ba terminal tại thư mục gốc. Chạy hai subscriber trước vì queue tạm chỉ nhận được tin sau khi đã bind vào exchange.

### Terminal 1 — Subscriber đồng bộ

```powershell
uv run python broadcasting-fanout-exchange/subscriber.py
```

### Terminal 2 — Subscriber bất đồng bộ

```powershell
uv run python broadcasting-fanout-exchange/async_consumer.py
```

Chờ cả hai terminal in `[*] Listening on ...`. Hai tên queue khác nhau cho biết mỗi subscriber đang nghe trên queue riêng.

### Terminal 3 — Tự động chạy lại publisher

Chọn **một** trong hai lệnh dưới đây. Mỗi lệnh chạy publisher ngay lần đầu rồi theo dõi file của publisher, danh sách tin và cấu hình kết nối.

**Publisher đồng bộ**

```powershell
uv run watchfiles --filter python 'uv run python broadcasting-fanout-exchange/publisher.py' broadcasting-fanout-exchange/publisher.py broadcasting-fanout-exchange/__init__.py rabbitmq_config.py
```

**Publisher bất đồng bộ**

```powershell
uv run watchfiles --filter python 'uv run python broadcasting-fanout-exchange/async_producer.py' broadcasting-fanout-exchange/async_producer.py broadcasting-fanout-exchange/__init__.py rabbitmq_config.py
```

Mỗi subscriber sẽ in bốn dòng sau.

```text
[x] Received Hello0
[x] Received Hello1
[x] Received Hello2
[x] Received Hello3
```

Trong [broadcasting-fanout-exchange/__init__.py](broadcasting-fanout-exchange/__init__.py), đổi `Hello0` trong `MESSAGES` thành `Xin chào` rồi lưu. Cả hai subscriber sẽ nhận thêm một đợt bốn tin, bắt đầu bằng `[x] Received Xin chào`. Mỗi lần lưu thay đổi có thể phát lại cả đợt, kể cả khi bạn hoàn tác nội dung.

### Tự động chạy lại subscriber

Nếu đang sửa code nhận tin, dùng lệnh tương ứng dưới đây **thay cho** lệnh ở Terminal 1 hoặc 2. Mỗi lệnh chỉ theo dõi file của subscriber đó.

```powershell
uv run watchfiles --filter python 'uv run python broadcasting-fanout-exchange/subscriber.py' broadcasting-fanout-exchange/subscriber.py
```

```powershell
uv run watchfiles --filter python 'uv run python broadcasting-fanout-exchange/async_consumer.py' broadcasting-fanout-exchange/async_consumer.py
```

Mỗi lần subscriber khởi động lại, kết nối cũ đóng và queue tạm bị xóa. Chờ dòng `Listening on` xuất hiện lại rồi mới phát tin. Nếu sửa `EXCHANGE_NAME` hoặc cấu hình dùng chung, hãy khởi động lại cả hai subscriber trước khi thử lại.

### Cách đọc lệnh

```text
uv run watchfiles --filter python 'lệnh cần chạy' file1.py file2.py
```

- `--filter python` chọn bộ lọc cho file Python. Nếu viết `--filter 'uv run python publisher.py'`, phần trong dấu nháy sẽ bị hiểu là tên bộ lọc và bạn sẽ gặp lỗi `the following arguments are required: target`.
- Phần trong dấu nháy đơn là lệnh thực thi. Dùng `uv run python` ở đây để tránh gọi nhầm Python hệ thống trên Windows. Các đường dẫn sau dấu nháy là những file cần theo dõi. Liệt kê riêng từng file giúp tránh phát tin khi chỉ sửa subscriber.
- Nhấn **Ctrl+C** trong từng terminal để dừng chương trình. RabbitMQ vẫn chạy. Để dừng broker do Compose quản lý, chạy `docker compose stop rabbitmq`.

## Chạy thủ công

### Fanout exchange

Giữ hai subscriber ở Terminal 1 và 2 đang chạy. Trong Terminal 3, dừng `watchfiles` bằng **Ctrl+C** rồi chạy từng lệnh để phát tin theo ý muốn.

```powershell
uv run python broadcasting-fanout-exchange/publisher.py
uv run python broadcasting-fanout-exchange/async_producer.py
```

Mỗi lệnh phát bốn tin. Nếu cả hai subscriber đã sẵn sàng từ đầu, mỗi subscriber nhận tổng cộng tám tin sau hai lệnh.

### Queue cơ bản

Chọn một hàng trong bảng. Chạy consumer trước, sau đó mở terminal khác để chạy producer.

| Phiên bản | Terminal 1 — Nhận tin | Terminal 2 — Gửi tin |
| --- | --- | --- |
| Đồng bộ | `uv run python consumer.py` | `uv run python producer.py` |
| Bất đồng bộ | `uv run python async_consumer.py` | `uv run python async_producer.py` |

Mỗi lần chạy producer gửi một tin `Hello World!` vào queue `hello`. Nếu mở cả hai consumer, mỗi tin chỉ đến một trong hai. Để tự gửi lại khi sửa [producer.py](producer.py), dùng lệnh sau ở Terminal 2.

```powershell
uv run watchfiles --filter python 'uv run python producer.py' producer.py rabbitmq_config.py
```

## Xử lý lỗi thường gặp

| Triệu chứng | Cách kiểm tra |
| --- | --- |
| Không tìm thấy `watchfiles` | Chạy `uv pip install watchfiles` rồi kiểm tra bằng `uv run watchfiles --version`. |
| Không tìm thấy `publisher.py` | Dùng `Get-Location` để kiểm tra thư mục hiện tại. Từ thư mục gốc, đường dẫn đúng là `broadcasting-fanout-exchange/publisher.py`. |
| `Connection refused` | Kiểm tra `docker compose ps` và `Test-NetConnection localhost -Port 5672`. |
| `ACCESS_REFUSED` | Đối chiếu `.env` với tài khoản trên broker. Sửa `.env` không tự đổi mật khẩu của tài khoản đã tồn tại. |
| Có `Sent` nhưng thiếu `Received` | Chờ subscriber in `Listening on` rồi chạy lại publisher. Fanout không phát lại tin cũ cho queue vừa đăng ký. |

## Học tiếp

- [Các bài học RabbitMQ](docs/README.md) từ queue cơ bản đến topic exchange, RPC và retry.
- [Bài tập hệ thống cảnh báo tập trung](assignment-centralized-alert-system/README.md) hướng dẫn gửi cảnh báo và thử nhận tin sau khi hệ thống trung tâm khởi động lại.
