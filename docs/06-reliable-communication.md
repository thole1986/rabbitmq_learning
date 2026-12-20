# 06 · Reliable communication — gửi và xử lý tin khi có lỗi

[Danh mục](README.md) · [07 · RPC](07-rpc.md) · [Xử lý tin lỗi](08-retry-dlx.md)

Giả sử mỗi phản ánh phải tạo một hồ sơ trong cơ sở dữ liệu. Hãy xét riêng từng chặng vì mỗi tín hiệu chỉ xác nhận một phần của quá trình.

```text
Producer ── publish ──► RabbitMQ ── delivery ──► Consumer ──► Database
         ◄── confirm ──          ◄── ACK ──────         ◄── commit
```

| Rủi ro | Cơ chế | Giới hạn |
| --- | --- | --- |
| Không có queue khớp | Publish với `mandatory=True` và xử lý tin trả về | Chỉ phát hiện khi không có đích. Nếu cần hai queue nhưng chỉ một queue khớp, vẫn phải kiểm tra binding. |
| Mất kết nối khi gửi | Publisher confirms cho biết broker đã nhận trách nhiệm với tin | Có thể nhận confirm cho tin không định tuyến được. Confirm không chứng minh consumer đã xử lý. |
| Broker khởi động lại | Queue durable và message persistent. Với exchange tự tạo cần giữ cấu hình, khai báo durable và tránh tự xóa | Cần giữ dữ liệu trên đĩa. Muốn chịu lỗi nút, cân nhắc quorum queue trên cụm có đa số thành viên hoạt động. |
| Worker chết giữa chừng | ACK sau khi thao tác nghiệp vụ hoàn tất | Tin chưa ACK có thể được giao lại sau khi channel đóng. |

## Ví dụ gửi bằng aio-pika

Đoạn tích hợp dưới đây giả định `connection` đã mở và `alert_id` là mã duy nhất do ứng dụng lưu trước lần gửi đầu. Giữ nguyên mã khi gửi lại cùng một sự cố.

```python
ch = await connection.channel(publisher_confirms=True, on_return_raises=True)
queue = await ch.declare_queue("lab.alerts.inbox", durable=True)
await ch.default_exchange.publish(
    aio_pika.Message(
        body="Ngập nước".encode(),
        message_id=alert_id,
        delivery_mode=aio_pika.DeliveryMode.PERSISTENT,
    ),
    routing_key=queue.name,
    mandatory=True,
    timeout=5,
)
```

Nếu broker trả tin vì không có đích, kiểm tra routing key và binding trước khi gửi lại. Nếu hết thời gian chờ confirm, trạng thái có thể chưa rõ. Lưu tin chưa xác nhận để thử lại với cùng ID. RabbitMQ không tự loại trùng chỉ vì hai tin có cùng `message_id`.

## Ví dụ xử lý trùng

Worker lưu hồ sơ `A-42` thành công rồi mất mạng trước ACK. Broker giao lại `A-42`. Để lần thứ hai không tạo hồ sơ mới, đặt khóa duy nhất trên `alert_id`. Ví dụ SQL cho PostgreSQL với hai tham số do ứng dụng truyền vào

```sql
INSERT INTO alerts (alert_id, description)
VALUES ($1, $2)
ON CONFLICT (alert_id) DO NOTHING;
```

1. Kiểm tra ID và nội dung trước khi ghi. Nếu cùng ID nhưng khác nội dung, ghi nhận xung đột để điều tra.
2. Commit giao dịch rồi mới `await message.ack()` trên channel đã nhận tin. Nếu dùng `async with message.process()`, để context manager ACK khi thoát thành công.
3. Nếu còn gửi thông báo ra ngoài, ghi yêu cầu gửi vào bảng outbox trong cùng giao dịch và dùng khóa chống trùng ở bên nhận. Khóa duy nhất của bảng hồ sơ chỉ bảo vệ thao tác ghi hồ sơ.

Đây là cách xử lý có tính **idempotent** trong luồng có thể giao nhiều lần (at-least-once).

## Đối chiếu demo

[Ứng dụng gửi](../assignment-centralized-alert-system/mobile_app.py) dùng persistent message. [Trung tâm](../assignment-centralized-alert-system/central_system.py) ACK sau khi in thành công. Demo chưa lưu hồ sơ, chưa chống trùng và chưa cấu hình retry. Việc in hai lần vẫn có thể xảy ra nếu tiến trình dừng ngay sau khi in.

Đọc thêm [RabbitMQ Reliability Guide](https://www.rabbitmq.com/docs/reliability) và [Publisher confirms và consumer ACK](https://www.rabbitmq.com/docs/confirms).
