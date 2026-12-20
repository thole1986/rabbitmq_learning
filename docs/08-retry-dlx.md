# 08 · Retry, TTL và dead lettering

[Danh mục](README.md) · [Xác nhận và chống trùng](06-reliable-communication.md) · [07 · RPC và timeout](07-rpc.md)

**Dùng khi** consumer có thể gặp lỗi tạm thời hoặc tin sai định dạng. Nếu liên tục đưa cùng một tin lỗi về đầu queue, worker có thể tốn tài nguyên mà không xử lý được tin mới.

| Tình huống | Quyết định |
| --- | --- |
| Lưu hồ sơ thành công | ACK sau commit. |
| Cơ sở dữ liệu tạm ngừng | Chờ một khoảng rồi thử lại có giới hạn. |
| Thiếu mã hồ sơ, JSON sai | Cách ly để điều tra vì chờ thêm không tự sửa nội dung. |
| Vượt giới hạn thử lại | Cách ly, ghi lý do và báo cho người vận hành. |

## Ví dụ thiết kế chờ 30 giây

DLX (dead-letter exchange) là exchange nhận tin được broker chuyển đi khi có sự kiện như bị từ chối với `requeue=False` hoặc hết hạn. DLQ (dead-letter queue) là queue được bind để lưu các tin cần điều tra. TTL là thời gian sống của tin trong queue.

```text
alerts.work (direct) ── key process ──► alerts.main ──► worker
          ▲                                               │
          │                                 lỗi tạm thời  │
          └──── hết TTL 30 giây ─── alerts.retry.30s ◄────┘

alerts.main ── reject, requeue=false ──► alerts.errors ── key failed ──► alerts.dlq
```

Tạo hai exchange direct và bind các queue theo sơ đồ. Áp dụng các thông số sau bằng policy cho từng queue. Đây là ví dụ cấu hình logic, chưa được cài vào broker của bài tập.

| Queue | Các khóa policy |
| --- | --- |
| `alerts.main` | `dead-letter-exchange = alerts.errors`, `dead-letter-routing-key = failed` |
| `alerts.retry.30s` | `message-ttl = 30000` (mili giây), `dead-letter-exchange = alerts.work`, `dead-letter-routing-key = process` |
| `alerts.dlq` | Giữ tin để kiểm tra, không tự động chuyển ngược về main. |

Không chạy consumer trên queue chờ. Khi tin hết hạn, RabbitMQ chuyển tin qua DLX về luồng xử lý. Thời gian nhận lại có thể dài hơn 30 giây.

## Giới hạn ba lần thử lại

1. Worker đọc header ứng dụng `retry_count`, mặc định 0.
2. Nếu lỗi tạm thời và bộ đếm dưới 3, tạo bản gửi lại giữ nguyên `message_id`, tăng bộ đếm và publish qua default exchange tới `alerts.retry.30s`. Kiểm tra confirm và tin trả về trước khi ACK bản gốc.
3. Nếu gửi lại thất bại, giữ bản gốc chưa ACK và thực hiện phục hồi có khoảng nghỉ. Đóng channel sẽ khiến tin chưa ACK có thể được giao lại. Theo dõi cả số lần giao lại khi hạ tầng lỗi.
4. Nếu lỗi vĩnh viễn hoặc bộ đếm đã là 3, gọi `await message.reject(requeue=False)` trên tin ở `alerts.main`. Với cấu hình trên, tin đi tới `alerts.dlq`. Nếu thiếu DLX, tin bị từ chối có thể bị loại bỏ.

Ba lần thử lại cộng lần đầu là bốn lần xử lý theo luồng bình thường. Sự cố giữa publish và ACK vẫn có thể gây trùng. Khi kiểm tra DLQ, xem `message_id`, `retry_count`, header `x-death` và log lỗi ứng dụng. Sửa nguyên nhân trước khi phát lại.

**Lưu ý về mất tin** — Dead lettering mặc định có thể mất tin nếu đích không sẵn sàng. Với dữ liệu quan trọng, xem điều kiện cấu hình at-least-once dead lettering cho quorum queue và kiểm tra cả đường chuyển tin khi broker gặp lỗi.

Đọc thêm [RabbitMQ DLX](https://www.rabbitmq.com/docs/dlx), [TTL](https://www.rabbitmq.com/docs/ttl) và [Quorum queues](https://www.rabbitmq.com/docs/quorum-queues).
