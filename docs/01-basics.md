# 01 · Đường đi của một cảnh báo

[Danh mục](README.md) · [Bài tiếp theo](02-default-exchange.md)

```text
Producer → Exchange ── binding ──► Queue → Consumer
              ↑                      │
         routing key            giữ tin chờ xử lý
```

| Khái niệm | Vai trò |
| --- | --- |
| Broker | Tiến trình RabbitMQ tiếp nhận, định tuyến và lưu tin trong queue. |
| Virtual host | Không gian tên và phân quyền. Hai queue cùng tên ở hai vhost độc lập với nhau. |
| Connection | Kết nối mạng tới broker. Dịch vụ chạy lâu thường tái sử dụng kết nối. |
| Channel | Phiên AMQP bên trong connection để khai báo, gửi, nhận và xác nhận. |
| Producer | Ứng dụng gửi message gồm nội dung dạng byte và thuộc tính như `message_id`. |
| Exchange | Điểm nhận lệnh publish, chọn đích theo loại exchange và binding. |
| Binding | Liên kết giữa exchange và queue. Binding key đặt điều kiện nhận với direct hoặc topic. |
| Routing key | Chuỗi bên gửi gắn với lần publish. Fanout bỏ qua chuỗi này. |
| Consumer | Ứng dụng nhận tin từ queue và xử lý. |

## Vì sao hai màn hình không cùng hiện một tin?

Chạy hai bản [trung tâm](../assignment-centralized-alert-system/central_system.py) rồi gửi 10 tin đánh số. Hai consumer cùng đọc một queue sẽ chia việc. Khi mọi tin được xử lý thành công ngay lần đầu, hai màn hình hiện tổng cộng 10 dòng. Tỷ lệ có thể khác 5/5. Nếu consumer mất kết nối trước ACK, tin có thể được giao lại.

Muốn mỗi màn hình thấy đủ tin, dùng [fanout](03-fanout-exchange.md) và một queue riêng cho mỗi màn hình.

## Quan sát trên [Management UI](http://localhost:15672)

Dừng trung tâm, gửi ba tin rồi mở lại. Theo dõi queue `demo.city.alerts`.

- **Ready** là số tin chờ giao. Nếu tăng liên tục, kiểm tra số consumer và tốc độ xử lý.
- **Unacked** là số tin đã giao và chờ xác nhận. Nếu giữ mức cao, kiểm tra tác vụ chậm hoặc thiếu ACK.
- **Consumers** đếm đăng ký nhận liên tục. Lệnh `get` trong bài thực hành lấy từng tin nên không tạo đăng ký thường trực.

Đặt `await ch.set_qos(prefetch_count=5)` trước khi đăng ký một consumer dùng ACK thủ công để giới hạn 5 tin đang chờ ACK ở consumer đó. Prefetch không giới hạn độ dài queue hay tự tạo tác vụ song song.

Xem [RabbitMQ AMQP concepts](https://www.rabbitmq.com/tutorials/amqp-concepts) và [Acknowledgements](https://www.rabbitmq.com/docs/confirms).
