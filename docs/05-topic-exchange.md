# 05 · Pattern-based routing với topic exchange

[Danh mục và khung chạy Python](README.md)

## Khi nào dùng?

Trung tâm quận 1 (A) nhận mọi sự cố trong quận. Đội theo dõi ngập (B) nhận tin ngập ở mọi quận. Topic tách routing key thành các phần bằng dấu chấm. Chọn thứ tự cố định `quận.sự_cố.mức_độ` và đặt ký tự đại diện ở binding key.

## Thử với hai queue

```python
ex = await ch.declare_exchange(
    "lab.city.topic", aio_pika.ExchangeType.TOPIC, auto_delete=True
)
await a.bind(ex, routing_key="q1.#")
await b.bind(ex, routing_key="*.flood.*")
for event in events:
    await ex.publish(
        aio_pika.Message(body=event.encode()),
        routing_key=event,
        mandatory=True,
    )
```

Kết quả dự kiến khi dùng khung chạy trong README

```text
A ['q1.fire.high', 'q1.fire.low']
B ['q3.flood.low']
```

## Thử thay đổi

| Mẫu | Khớp | Không khớp |
| --- | --- | --- |
| `q1.*` | `q1.fire` | `q1.fire.high` |
| `q1.#` | `q1` và `q1.fire.high` | `q10.fire.high` |
| `*.*.high` | `q3.fire.high` | `q3.fire.high.night` |
| `#.fire.#` | `fire` và `q1.fire.low` | `q1.wildfire.low` |

`*` khớp đúng một phần, `#` khớp từ không đến nhiều phần. Mẫu `#` nhận mọi key. Mẫu không có wildcard hoạt động như so khớp chính xác.

Thêm `await b.bind(ex, routing_key="*.*.high")` trước vòng lặp. B nhận thêm `q1.fire.high`. Nếu hai mẫu của B cùng khớp một lần publish, RabbitMQ vẫn chỉ đưa một bản vào B. Việc giao lại do mất ACK là trường hợp khác.

Khi thêm trường mới, kiểm tra các mẫu có số phần cố định. Ví dụ thêm tiền tố `city` sẽ khiến `*.flood.*` bỏ sót tin.

Xem [RabbitMQ Exchanges](https://www.rabbitmq.com/docs/exchanges).
