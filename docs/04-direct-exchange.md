# 04 · Direct exchange

[Danh mục và khung chạy Python](README.md)

## Khi nào dùng?

Đội cứu hỏa A chỉ nhận `fire`, đội chống ngập B chỉ nhận `flood`. Producer lấy trường thứ hai của mã sự kiện làm routing key. Direct so sánh toàn bộ key với từng binding key, có phân biệt chữ hoa và chữ thường.

## Thử với hai queue

```python
ex = await ch.declare_exchange(
    "lab.city.direct", aio_pika.ExchangeType.DIRECT, auto_delete=True
)
await a.bind(ex, routing_key="fire")
await b.bind(ex, routing_key="flood")
for event in events:
    await ex.publish(
        aio_pika.Message(body=event.encode()),
        routing_key=event.split(".")[1],
        mandatory=True,
    )
```

Kết quả dự kiến khi dùng khung chạy trong README

```text
A ['q1.fire.high', 'q1.fire.low']
B ['q3.flood.low']
```

## Thử thay đổi

Thêm `await b.bind(ex, routing_key="fire")` trước vòng lặp. B nhận đủ ba tin, A vẫn nhận hai tin cháy. Một key có thể khớp nhiều queue, một queue cũng có thể đăng ký nhiều key.

Nếu gửi nguyên `q1.fire.high` thì binding `fire` không khớp. Dấu `*` trong direct chỉ là ký tự thường. Chuyển sang [topic](05-topic-exchange.md) khi cần lọc theo mẫu.

Xem [RabbitMQ Exchanges](https://www.rabbitmq.com/docs/exchanges).
