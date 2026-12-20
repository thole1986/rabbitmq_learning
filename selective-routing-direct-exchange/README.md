# Chọn nơi nhận log bằng direct exchange

Hai publisher gửi log đến `logs_exchange`. RabbitMQ so sánh chính xác routing key của từng tin với các key mà mỗi queue đã đăng ký. Mỗi consumer có một queue tạm riêng. Vì vậy một tin `Warning` có thể xuất hiện đồng thời trên ba terminal.

| Routing key | Nội dung | Alarm | FileWriter | Screen |
| --- | --- | :---: | :---: | :---: |
| `Error` | `EMsg` | ✓ | | ✓ |
| `Warning` | `WMsg` | ✓ | ✓ | ✓ |
| `Info` | `IMsg` | | | ✓ |
| `Other` | `OMsg` | | | |

## Chạy thử

Chuẩn bị RabbitMQ, `.env` và `.venv` theo [README gốc](../README.md). Mở bốn terminal PowerShell tại thư mục gốc dự án. Chạy lệnh sau trong từng terminal.

```powershell
Set-Location .\selective-routing-direct-exchange
```

Chọn một lệnh trên mỗi hàng. Có thể kết hợp consumer đồng bộ và bất đồng bộ. Đợi ba consumer in `Listening on` trước khi chạy publisher ở terminal 4.

| Terminal | Đồng bộ · Pika | Bất đồng bộ · aio-pika |
| --- | --- | --- |
| 1 · Alarm | `uv run python alarmraiser.py` | `uv run python async_alarmraiser.py` |
| 2 · FileWriter | `uv run python fiewriter.py` | `uv run python async_fiewriter.py` |
| 3 · Screen | `uv run python screenprinter.py` | `uv run python async_screenprinter.py` |
| 4 · Publisher | `uv run python publisher.py Error Warning Info Other` | `uv run python async_publisher.py Error Warning Info Other` |

FileWriter giữ tên file `fiewriter.py` theo bài gốc và mô phỏng thao tác ghi file bằng cách in log ra terminal. Các lệnh trên không tạo file log.

## Kiểm tra kết quả

Sau khi gửi bốn tin theo thứ tự trong bảng, Alarm nhận hai tin, FileWriter nhận một tin và Screen nhận ba tin. Ví dụ terminal 3 sẽ in các dòng sau.

```text
[Screen] Error: EMsg
[Screen] Warning: WMsg
[Screen] Info: IMsg
```

Publisher vẫn in `[Sent] Other: OMsg`. Không có queue nào trong bài đăng ký `Other` nên cả ba consumer đều im lặng với tin này.

Giữ các consumer đang chạy và thử thêm ở terminal 4.

```powershell
# Chỉ Alarm và Screen nhận tin này
uv run python async_publisher.py Error

# Cả ba consumer đều nhận hai tin
uv run python publisher.py Warning Warning

# Bỏ danh sách key để gửi 10 tin ngẫu nhiên
uv run python async_publisher.py
```

Nhấn **Ctrl+C** để dừng từng consumer. Queue tạm bị xóa khi kết nối đóng. Các consumer mở sau sẽ chỉ nhận được tin phát từ khi queue của chúng đã bind vào exchange.

## Đọc code

- [routing.py](routing.py) chứa tên exchange, nội dung mẫu và các key cho từng vai trò. Sửa `BINDINGS` tại đây rồi khởi động lại consumer để thử quy tắc mới.
- [publisher.py](publisher.py) và [async_publisher.py](async_publisher.py) dùng chung các key có phân biệt chữ hoa, chữ thường.
- Các file của Alarm, FileWriter và Screen chọn vai trò rồi gọi [sync_consumer.py](sync_consumer.py) hoặc [async_consumer.py](async_consumer.py) để tạo queue, bind từng key và nhận log.
- Cả hai phiên bản dùng [rabbitmq_config.py](../rabbitmq_config.py) để kết nối. Xem thêm [bài học direct exchange](../docs/04-direct-exchange.md).
