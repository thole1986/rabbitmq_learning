# 03 · Fanout exchange

[Danh mục và khung chạy Python](README.md)

## Khi nào dùng?

Màn hình trực ban A và nhật ký B đều cần mọi tin. Fanout gửi một bản tới mỗi queue đã bind, bỏ qua routing key. Nếu hai worker cùng đọc B, chúng chia nhau xử lý bản dành cho B.

## Thử với hai queue

```python
ex = await ch.declare_exchange(
    "lab.city.fanout", aio_pika.ExchangeType.FANOUT, auto_delete=True
)
await a.bind(ex)
await b.bind(ex)
for event in events:
    await ex.publish(
        aio_pika.Message(body=event.encode()),
        routing_key=event,
        mandatory=True,
    )
```

Kết quả dự kiến khi dùng khung chạy trong README

```text
A ['q1.fire.high', 'q3.flood.low', 'q1.fire.low']
B ['q1.fire.high', 'q3.flood.low', 'q1.fire.low']
```

## Thử thay đổi

Bỏ `await b.bind(ex)` rồi chạy lại. B sẽ trống dù queue vẫn tồn tại. Bind sau khi publish không lấy lại tin cũ.

Màn hình chỉ quan tâm tin trực tiếp có thể dùng queue tạm. Với nhật ký, tạo queue bền vững và bind trước khi phát tin để giữ tin lúc worker nghỉ. Xem thêm [bài 06](06-reliable-communication.md).

Xem [RabbitMQ Exchanges](https://www.rabbitmq.com/docs/exchanges).
