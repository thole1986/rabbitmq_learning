# 02 · Default exchange

[Danh mục và khung chạy Python](README.md)

## Khi nào dùng?

Gửi tất cả phản ánh về một trung tâm đã biết tên queue. Đây là cách [mobile_app.py](../assignment-centralized-alert-system/mobile_app.py) gửi tới `demo.city.alerts`. Default exchange là direct exchange đặc biệt có sẵn trong mỗi vhost. Tên khi publish là chuỗi rỗng `""`. RabbitMQ tự bind mỗi queue bằng chính tên queue khi khai báo.

## Thử với hai queue

```python
ex = ch.default_exchange
for event in events:
    await ex.publish(
        aio_pika.Message(body=event.encode()),
        routing_key=a.name,
        mandatory=True,
    )
```

Kết quả dự kiến khi dùng khung chạy trong README

```text
A ['q1.fire.high', 'q3.flood.low', 'q1.fire.low']
B []
```

## Thử thay đổi

Thay `a.name` bằng `b.name` để chuyển cả ba tin sang B. Thử `a.name + ".missing"` để quan sát lỗi do không có đích. Publish không tự tạo queue.

Trong bài tập, cả hai chương trình khai báo cùng một queue durable nên có thể gửi trước khi trung tâm chạy. Nếu muốn đổi tên queue mà không sửa producer, dùng [direct exchange](04-direct-exchange.md) với key nghiệp vụ cố định.

Xem [RabbitMQ Exchanges](https://www.rabbitmq.com/docs/exchanges).
