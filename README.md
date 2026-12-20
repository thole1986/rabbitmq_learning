# Học RabbitMQ với Python

Với queue `hello`, các consumer chia nhau nhận tin. Với [fanout](#fanout-exchange), mỗi subscriber nhận đủ mọi tin phát sau khi đăng ký. Bài [direct exchange](selective-routing-direct-exchange/README.md) minh họa lọc theo routing key. Bài [topic exchange](topic-exchange-pattern-based-routing/README.md) dùng mẫu để lọc log và [phân phối phản ánh theo loại và độ ưu tiên](topic-exchange-pattern-based-routing/assignment/README.md). Bài [reliable communication](reliable-communication/README.md) hướng dẫn xác nhận gửi, ACK sau xử lý và thử giao lại tin khi worker dừng đột ngột.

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

Tạo `.env` cạnh [docker-compose.yml](docker-compose.yml) từ [file mẫu](.env.example) nếu chưa có.

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

Điền `RABBITMQ_DEFAULT_USER` và `RABBITMQ_DEFAULT_PASS` trong `.env` bằng tài khoản dùng chung của broker đơn và cluster trên máy. Docker Compose và các ứng dụng Python đều đọc hai biến này. Git bỏ qua `.env`. Giữ thông tin đăng nhập trong file đó.

Để khởi động broker đơn của dự án, mở Docker Desktop rồi chạy hai lệnh sau.

```powershell
docker compose up -d rabbitmq
docker compose ps
```

Đợi trạng thái `healthy`. Python kết nối qua cổng `5672`. Bạn có thể đăng nhập [RabbitMQ Management](http://localhost:15672) bằng tài khoản trong `.env` để xem exchange và queue. Kiểm tra đăng nhập AMQP bằng lệnh sau.

```powershell
uv run python -c "from rabbitmq_config import connect; c = connect(); print(c.is_open); c.close()"
```

Kết quả mong đợi là `True`. Nếu gặp `ACCESS_REFUSED` sau khi đổi `.env`, hãy kiểm tra tài khoản đã lưu trên broker. RabbitMQ chỉ dùng hai biến mặc định để tạo tài khoản khi khởi tạo dữ liệu lần đầu. Tạo lại container với volume cũ vẫn giữ mật khẩu cũ. Hãy đồng bộ mật khẩu trên broker và trong `.env`, sau đó chạy lại ứng dụng.

## Đổi giữa một broker và cluster

[RabbitMQAdapter](rabbitmq_config.py) dùng chung cho các ví dụ Python. Mặc định, adapter đọc `.env` cạnh `rabbitmq_config.py` và kết nối đến `127.0.0.1:5672`. Với một broker, chỉ cần hai biến tài khoản như trên. Đặt `RABBITMQ_HOST` nếu dùng host khác.

Nếu broker đơn và node đầu tiên của cluster dùng chung tài khoản và cổng `5672`, bạn có thể giữ nguyên `.env` ở thư mục gốc khi chuyển đổi. Để Python thử thêm các node khác, thêm các dòng sau vào `.env` hoặc bỏ dấu `#` nếu đã có sẵn. Chỉnh cổng theo cấu hình Docker của cluster.

```dotenv
RABBIT1_AMQP_PORT=5672
RABBIT2_AMQP_PORT=5673
RABBIT3_AMQP_PORT=5674
```

Nếu muốn dùng riêng file `.env` của cluster, đảm bảo file đó có cả hai biến tài khoản và các cổng AMQP. Trong **mỗi terminal** chạy producer hoặc consumer, đặt đường dẫn trước khi chạy Python. Thay đường dẫn ví dụ bằng đường dẫn đến file của bạn.

```powershell
$env:RABBITMQ_ENV_FILE = 'D:\docker-resources\rabbitmq-cluster\.env'
uv run python consumer.py
```

Để quay về broker đơn, dừng ứng dụng bằng **Ctrl+C**, đảm bảo broker đơn đã chạy với tài khoản trong `.env` của dự án rồi chạy lại trong terminal đó.

```powershell
Remove-Item Env:RABBITMQ_ENV_FILE -ErrorAction SilentlyContinue
uv run python consumer.py
```

Biến môi trường của tiến trình ưu tiên hơn giá trị cùng tên trong file. Nếu đặt `RABBITMQ_PORT`, adapter chỉ dùng cổng này dù có các biến đánh số. Nếu bỏ biến này, adapter thử các cổng theo thứ tự số node và dừng khi kết nối thành công. Khi cả hai môi trường dùng chung tài khoản và broker đơn chạy ở cổng đầu tiên, bạn có thể giữ nguyên danh sách cổng.

Các hàm `connect()` và `await connect_async()` đọc lại cấu hình mỗi lần gọi. Bạn cũng có thể tạo adapter riêng để dùng cho nhiều kết nối.

```python
from rabbitmq_config import RabbitMQAdapter

broker = RabbitMQAdapter.from_env()
with broker.connect() as connection:
    channel = connection.channel()
    print(channel.is_open)
```

- `connect()` dùng `pika.Connection`. Với code gọi `channel.start_consuming()`, dùng `broker.connect_blocking()`. Nếu đang chạy mà mất kết nối, code đồng bộ cần mở lại connection, channel và đăng ký lại consumer.
- `await broker.connect_async()` dùng `aio_pika.connect_robust`. Khi mất kết nối, client thử cổng tiếp theo trong cấu hình đã nạp và khôi phục channel. Hãy khởi động lại ứng dụng khi đổi file cấu hình hoặc tài khoản.

Việc chọn file chỉ ảnh hưởng tới ứng dụng Python. [docker-compose.yml](docker-compose.yml) trong repo khởi động một broker. Broker này và node đầu tiên của cluster cùng dùng cổng `5672` nên cần tránh chạy cả hai cùng lúc.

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
