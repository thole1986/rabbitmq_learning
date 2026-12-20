# RabbitMQ qua ví dụ cảnh báo thành phố

| Câu hỏi | Bài học |
| --- | --- |
| Tin đi qua những thành phần nào? | [01 · Kiến thức nền](01-basics.md) |
| Đã biết tên queue đích? | [02 · Default exchange](02-default-exchange.md) |
| Mỗi dịch vụ cần một bản? | [03 · Fanout exchange](03-fanout-exchange.md) |
| Chọn đích theo mã chính xác? | [04 · Direct exchange](04-direct-exchange.md) |
| Lọc theo quận, sự cố và mức độ? | [05 · Pattern-based routing với topic exchange](05-topic-exchange.md) |
| Làm sao phát hiện mất tin và xử lý trùng? | [06 · Reliable communication](06-reliable-communication.md) |
| Làm sao ghép đúng phản hồi khi nhiều lời gọi cùng chờ kết quả? | [07 · RPC qua ví dụ tính giai thừa và tra cứu hồ sơ](07-rpc.md) |
| Tin lỗi nên đi đâu? | [08 · Retry, TTL và dead lettering](08-retry-dlx.md) |

Exchange quyết định nơi nhận. Cơ chế xác nhận và thử lại có thể dùng cùng mọi kiểu định tuyến. RPC quy định cách hai ứng dụng hỏi và trả lời qua message.

**Thực hành RPC** dùng [client và server có sẵn](../rpc-remote-procedure-call/README.md). Mở hai terminal tại thư mục gốc và làm theo [bài 07](07-rpc.md) để gọi `Fact(5)`, quan sát hai mã `correlation_id` trên cùng một queue trả lời và thử dừng server. Khung `routing_lab.py` bên dưới chỉ dùng cho các bài 02–05.

## Chạy các bài 02–05

Chuẩn bị RabbitMQ, `.venv` và `.env` theo [README của bài tập](../assignment-centralized-alert-system/README.md). Ở thư mục gốc, cạnh [rabbitmq_config.py](../rabbitmq_config.py), tạo file nháp `routing_lab.py` với nội dung dưới đây. Thay dòng `pass` bằng khối Python trong bài muốn thử, thụt vào 4 dấu cách.

```python
import asyncio
import aio_pika
from rabbitmq_config import connect_async


async def route(ch, a, b, events):
    pass


async def main():
    async with await connect_async() as connection:
        ch = await connection.channel(publisher_confirms=True, on_return_raises=True)
        a = await ch.declare_queue(exclusive=True)
        b = await ch.declare_queue(exclusive=True)
        events = ["q1.fire.high", "q3.flood.low", "q1.fire.low"]
        await route(ch, a, b, events)
        for label, queue in [("A", a), ("B", b)]:
            items = []
            while True:
                msg = await queue.get(fail=False)
                if msg is None:
                    break
                async with msg.process():
                    items.append(msg.body.decode())
            print(label, items)


if __name__ == "__main__":
    asyncio.run(main())
```

Chạy từng bài riêng bằng PowerShell ở thư mục gốc.

```powershell
.\.venv\Scripts\python.exe routing_lab.py
```

Ba tin lần lượt mô phỏng cháy khẩn cấp ở quận 1, ngập mức thấp ở quận 3 và cháy mức thấp ở quận 1. Nội dung tin trùng với mã sự kiện để dễ quan sát. Broker dùng routing key khi định tuyến theo khóa, không đọc nội dung để suy ra khóa.

A và B là hai queue tạm được broker đặt tên, tự xóa khi kết nối đóng. Exchange tự tạo dùng `auto_delete=True` để dọn sau khi mất binding cuối cùng. Hàm `get` lấy từng tin cho đến khi queue trống. Trong dịch vụ chạy liên tục, dùng vòng lặp như [central_system.py](../assignment-centralized-alert-system/central_system.py).
