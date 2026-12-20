# Reliable communication

Mỗi tin đi từ publisher qua direct exchange `reliable.logs` đến queue `reliable.tasks`. Các subscriber chia nhau xử lý tin trên cùng queue. Bạn có thể kết hợp publisher sync với subscriber async và ngược lại.

| Routing key | Nội dung |
| --- | --- |
| Error | EMsg |
| Warning | WMsg |
| Info | IMsg |
| Other | OMsg |

## Chạy thử

Mở hai terminal PowerShell tại thư mục gốc `rabbitmq_learning`. Chuẩn bị môi trường theo [README gốc](../README.md). Nếu chạy cluster, đặt [RABBITMQ_ENV_FILE](../README.md#đổi-giữa-một-broker-và-cluster) trong **từng terminal** trước khi chạy. Cả hai bản dùng [rabbitmq_config.py](../rabbitmq_config.py).

**Terminal 1** — chọn một subscriber và chờ dòng `[*] Listening`.

```powershell
uv run python reliable-communication/subscriber.py
# Hoặc
uv run python reliable-communication/async_subscriber.py
```

**Terminal 2** — chạy lần lượt hai publisher. Lệnh thứ ba gửi 10 tin ngẫu nhiên.

```powershell
uv run python reliable-communication/publisher.py Error Warning
uv run python reliable-communication/async_publisher.py Info Other
uv run python reliable-communication/publisher.py
```

Nếu đang ở trong thư mục bài học, dùng `uv run python publisher.py Error`. Từ root cũng có thể chạy `uv run python -m reliable-communication.async_publisher Error`.

Với tin đầu tiên, publisher in `[CONFIRMED] Error EMsg` sau khi broker xác nhận. Subscriber in hai dòng cách nhau khoảng 5 giây.

```text
[WORK] Error EMsg redelivered=False
[ACK] EMsg
```

- Publisher và subscriber đều khai báo exchange, queue bền vững và bốn binding. Publisher có thể chạy trước, chạy lại nhiều lần hoặc gửi khi subscriber offline. Message được đánh dấu persistent. Khả năng khôi phục sau khi broker khởi động lại phụ thuộc vào dữ liệu trên đĩa.
- Publisher chờ confirm từng tin và dùng `mandatory=True` để phát hiện tin không có đích. Nếu quá hạn chờ, kết quả có thể chưa rõ. Gửi lại có thể tạo bản trùng.
- Subscriber dùng `prefetch_count=1` và chỉ ACK sau khi xử lý. Mở thêm một subscriber trong terminal thứ ba để quan sát hai worker chia tải. Một confirm từ broker không cho biết worker đã hoàn thành.
- Dừng chương trình bằng **Ctrl+C**. Để thử giao lại, chạy riêng subscriber async, gửi một tin rồi nhấn **Ctrl+C** lúc thấy `[WORK]` và trước `[ACK]`. Chạy lại subscriber và tìm `redelivered=True`. Trong ứng dụng thực tế cần xử lý được tin trùng. Xem [giải thích về ACK và confirm](../docs/06-reliable-communication.md).

## Tự chạy lại publisher khi lưu file

Từ root, giữ subscriber đang chạy và chọn một lệnh bên dưới. Mỗi lần lưu một file được theo dõi sẽ gửi lại hai tin. Sửa riêng subscriber không kích hoạt publisher.

```powershell
uv run watchfiles --filter python 'uv run python reliable-communication/publisher.py Error Info' reliable-communication/publisher.py reliable-communication/reliable.py rabbitmq_config.py
uv run watchfiles --filter python 'uv run python reliable-communication/async_publisher.py Warning Other' reliable-communication/async_publisher.py reliable-communication/reliable.py rabbitmq_config.py
```
