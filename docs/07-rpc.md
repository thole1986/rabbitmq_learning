# 07 · RPC qua RabbitMQ — một lời gọi, hai tin nhắn

[Danh mục](README.md) · [06 · Độ tin cậy](06-reliable-communication.md) · [08 · Retry và TTL](08-retry-dlx.md)

Khi gọi `result = await client.call(5)`, client muốn nhận lại `120`. Phép tính `5! = 5 × 4 × 3 × 2 × 1` chạy ở một tiến trình khác. Đó là **RPC** (*Remote Procedure Call*, gọi thủ tục từ xa).

Trong ví dụ này, client gửi **yêu cầu** (*request*) chứa `5`. Server tính giai thừa rồi gửi một **phản hồi** (*reply*) mới chứa `120`. RabbitMQ chuyển cả hai tin. Hai thuộc tính giúp nối chúng thành một lần gọi.

- **`reply_to` trả lời câu hỏi “Gửi kết quả về đâu?”** Server lấy tên queue ở đây làm routing key khi gửi phản hồi.
- **`correlation_id` trả lời câu hỏi “Kết quả này thuộc lần gọi nào?”** Server chép lại mã từ yêu cầu. Client dùng mã đó để tìm lời gọi đang chờ.

## 1. Chạy thử trước khi đọc code

Chuẩn bị RabbitMQ, `.env` và `.venv` theo [README gốc](../README.md). Mở hai terminal PowerShell ở **thư mục gốc dự án**. Các lệnh dưới đây chạy trực tiếp ví dụ có sẵn, không cần tạo `routing_lab.py`.

**Terminal 1** chạy server bất đồng bộ.

```powershell
uv run python rpc-remote-procedure-call/async_Server.py
```

Chờ dòng `Awaiting RPC requests on rpc_server_queue`. Ở **terminal 2**, gọi server bằng client đồng bộ.

```powershell
uv run python rpc-remote-procedure-call/Client.py 5
```

| Terminal 1 · Server | Terminal 2 · Client |
| --- | --- |
| `Awaiting RPC requests on rpc_server_queue` | |
| | `Requesting Fact(5)` |
| `called fact(5)` | |
| | `Got the response 120` |

Client thoát sau khi in kết quả. Giữ server chạy và thử ở terminal 2.

```powershell
uv run python rpc-remote-procedure-call/async_Client.py 5 6 5
```

Kết quả lần lượt là `120`, `720`, `120`. Cả ba lần gọi dùng chung một queue phản hồi trong phiên này. Hai lần hỏi `5!` vẫn có hai mã khác nhau. CLI dùng vòng lặp `for` và chờ xong từng lần gọi. Phần 4 sẽ thử hai lời gọi cùng chờ kết quả.

## 2. Theo dấu một lần gọi Fact(5)

Giả sử queue trả lời tên `q.A` và mã lần gọi là `req-101`. Tên và mã trong sơ đồ đã được rút gọn. Chương trình tạo tên queue tự động và dùng UUID cho từng yêu cầu.

```mermaid
sequenceDiagram
    participant C as Client A
    participant B as RabbitMQ
    participant S as Server
    C->>B: Tạo q.A và đăng ký nhận phản hồi
    C->>C: Lưu req-101 vào pending
    C->>B: Gửi 5 tới rpc_server_queue, reply_to=q.A, correlation_id=req-101
    B->>S: Giao yêu cầu
    S->>S: Tính 5! = 120
    S->>B: Gửi 120 tới q.A, correlation_id=req-101
    par Xác nhận phía server
        B-->>S: Xác nhận lần gửi phản hồi
        S-->>B: ACK yêu cầu
    and Nhận kết quả phía client
        B->>C: Giao phản hồi từ q.A
        C->>C: Tìm req-101 và hoàn tất lời gọi
        C-->>B: ACK phản hồi
    end
```

Cả hai lần gửi đều dùng [default exchange](02-default-exchange.md). RabbitMQ tự bind mỗi queue bằng tên của nó. Vì vậy, chỉ cần đổi `routing_key` là có thể gửi tin theo chiều ngược lại.

| Thành phần | Client gửi yêu cầu | Server gửi phản hồi |
| --- | --- | --- |
| Exchange | `""` | `""` |
| Routing key | `rpc_server_queue` | `q.A`, lấy từ `request.reply_to` |
| Thuộc tính `reply_to` | `q.A` | Để trống |
| Thuộc tính `correlation_id` | `req-101` | `req-101`, giữ nguyên |
| Body dạng byte | `b"5"` | `b"120"` |

**Ai thực sự gửi kết quả về?** Trong [async_Server.py](../rpc-remote-procedure-call/async_Server.py), `on_request` gọi [make_reply](../rpc-remote-procedure-call/rpc_config.py) để tính kết quả, rồi thực hiện lệnh publish thứ hai. Đây là phần quyết định đường về trong code.

```python
await channel.default_exchange.publish(
    aio_pika.Message(body=reply, correlation_id=request.correlation_id),
    routing_key=request.reply_to, mandatory=True,
)
```

RabbitMQ định tuyến theo `routing_key`. Nếu server chỉ ACK yêu cầu rồi kết thúc, client vẫn chờ đến khi timeout vì chưa có tin nào chứa `120`.

### Khi có nhiều client hoặc nhiều server

- **Hai client A và B** cùng gửi đến `rpc_server_queue`. A khai báo queue trả lời `q.A`, B khai báo `q.B`. Server đọc `reply_to` trên từng yêu cầu nên biết gửi kết quả về queue nào. Queue trả lời là `exclusive` và bị xóa khi kết nối của client đóng.
- **Hai server** cùng đọc `rpc_server_queue` sẽ chia việc như [hai consumer cùng queue](01-basics.md). Mỗi server đặt `prefetch_count=1` để chỉ giữ một yêu cầu chưa ACK tại một thời điểm. Một yêu cầu có thể được giao lại nếu server mất kết nối trước ACK.
- **Một client gửi nhiều yêu cầu** có thể dùng lại queue trả lời. Muốn biết kết quả nào thuộc lời gọi nào, client tra `correlation_id` trong bộ nhớ của chính nó.

## 3. Bên trong client khi đang chờ

Trong [async_Client.py](../rpc-remote-procedure-call/async_Client.py), mỗi lần gọi tạo một `Future`. Đây là đối tượng đại diện cho kết quả sẽ có sau. Biến `pending` là một dictionary trong tiến trình client, mỗi khóa là một `correlation_id`.

1. `call` lưu `pending[correlation_id] = future` **trước khi publish**. Nhờ vậy, kể cả khi phản hồi đến rất nhanh, callback vẫn tìm được chỗ nhận kết quả.
2. `await future` tạm dừng lời gọi. Event loop vẫn chạy để nhận tin và gọi `on_response`.
3. `on_response` lấy và xóa mục tương ứng bằng `pending.pop(message.correlation_id, None)`. Nếu còn người chờ, `future.set_result(message.body)` chuyển các byte cho lời gọi đó. `read_reply` đổi `b"120"` thành số nguyên `120`.
4. Khối `finally` dọn mục còn lại nếu gửi lỗi hoặc hết thời gian chờ. Phản hồi đến sau khi mục đã bị xóa sẽ được ACK và bỏ qua.

Bản [Client.py](../rpc-remote-procedure-call/Client.py) dùng `concurrent.futures.Future`. Luồng gọi đợi ở `future.result(timeout=...)`, còn worker thread của Pika chạy `on_response`. Hai luồng dùng `Lock` để cập nhật `pending`.

### Nếu phản hồi thứ hai đến trước thì sao?

Giả sử A đang chờ cả `5!` và `6!` trên `q.A`. Bảng dưới mô phỏng một lượt giao sai thứ tự có thêm một phản hồi trùng.

| Sự kiện | Các mã còn trong `pending` sau sự kiện | Client làm gì? |
| --- | --- | --- |
| Gửi `5!` và `6!` | `req-101`, `req-102` | Chờ hai kết quả. |
| Nhận `req-102 → 720` | `req-101` | Hoàn tất lời gọi `6!`. |
| Nhận lại `req-102` | `req-101` | ACK và bỏ qua bản trùng. |
| Nhận `req-101 → 120` | Trống | Hoàn tất lời gọi `5!`. |

Nếu cứ gán phản hồi đầu tiên cho yêu cầu gửi trước, client sẽ kết luận sai rằng `5! = 720`. Đó là lý do client ghép theo mã dù chỉ có một queue phản hồi.

## 4. Thực hành hai lời gọi đồng thời

Giữ server ở terminal 1. Mở **terminal 3** tại thư mục gốc rồi dán nguyên khối PowerShell sau. Dòng đầu chuyển vào thư mục chứa client. Hàm `trace` in mã và nội dung mỗi phản hồi trước khi chuyển tin cho `on_response` xử lý như bình thường.

```powershell
Set-Location .\rpc-remote-procedure-call
@'
import asyncio
import rpc_config as rpc
from async_Client import FactRPCClient


async def main():
    async with await rpc.connect_async() as connection:
        channel = await connection.channel(on_return_raises=True)
        await channel.declare_queue(rpc.SERVER_QUEUE, durable=True)
        replies = await channel.declare_queue(exclusive=True)
        client = FactRPCClient(channel, replies.name)
        print("reply_to =", replies.name)

        async def trace(message):
            print("reply", message.correlation_id, "->", message.body.decode())
            await client.on_response(message)

        await replies.consume(trace)
        results = await asyncio.gather(client.call(5), client.call(6))
        print("results =", results)
        print("pending =", len(client.pending))


asyncio.run(main())
'@ | uv run python -
```

Ví dụ đầu ra với tên queue và UUID rút gọn.

```text
reply_to = q.A
reply req-101 -> 120
reply req-102 -> 720
results = [120, 720]
pending = 0
```

Hai dòng `reply` thể hiện thứ tự callback nhận tin. `asyncio.gather` trả kết quả theo thứ tự đối số `call(5)`, `call(6)` nên `results` vẫn là `[120, 720]` kể cả khi `720` đến trước. Với một server và `prefetch_count=1`, bạn thường thấy phản hồi theo thứ tự gửi. `pending = 0` cho biết client đã giải quyết hết các lời gọi đang chờ.

Để tái hiện phản hồi đảo thứ tự, trùng và đến muộn, chạy [các kiểm thử RPC](../tests/test_rpc.py) ở **terminal 2** tại thư mục gốc. Các kiểm thử chủ động tạo các tình huống này, không cần broker.

```powershell
uv run python -m unittest tests.test_rpc -v
```

## 5. ACK, publisher confirm và kết quả RPC

Trong một lần gọi, server vừa nhận yêu cầu vừa gửi phản hồi. Vì thế có nhiều tín hiệu xác nhận. Hãy đọc từng tín hiệu theo đúng chiều.

| Tín hiệu | Chiều truyền | Điều đã biết |
| --- | --- | --- |
| Publisher confirm cho lần gửi phản hồi | RabbitMQ → Server | Broker đã xử lý lần publish. Vẫn cần kiểm tra trường hợp tin bị trả về. |
| ACK yêu cầu | Server → RabbitMQ | Server đã xử lý xong bản giao từ `rpc_server_queue`. |
| Phản hồi có mã khớp | RabbitMQ → Client | Client đã nhận được nội dung để hoàn tất lời gọi hoặc báo lỗi nghiệp vụ. |
| ACK phản hồi | Client → RabbitMQ | Client đã xử lý bản giao từ queue trả lời, kể cả khi bỏ qua tin trùng. |

Ở luồng thành công, server đợi broker xác nhận lần gửi phản hồi rồi mới ACK yêu cầu. Hai nhánh trong sơ đồ có thể diễn ra xen kẽ. Server không cần đợi client ACK phản hồi.

- [Server.py](../rpc-remote-procedure-call/Server.py) lưu `delivery_tag` của yêu cầu vào `pending_tag`. Callback `on_confirm` dùng tag đó để ACK hoặc NACK yêu cầu. Nhờ `prefetch_count=1`, server này chỉ cần lưu một tag. `delivery_tag` thuộc về channel nhận tin, còn `correlation_id` đi cùng cả hai tin giữa client và server.
- [async_Server.py](../rpc-remote-procedure-call/async_Server.py) bật `publisher_confirms=True` và đợi `await ...publish(...)` bên trong `request.process(requeue=True)`. Khi thoát khối thành công, thư viện ACK yêu cầu.

**Vì sao có thể nhận hai phản hồi cho một yêu cầu?** Giả sử server gửi thành công `120` rồi mất kết nối ngay trước khi ACK yêu cầu. RabbitMQ có thể giao lại yêu cầu chưa ACK cho server khác. Server đó tính lại và gửi thêm `120` với cùng `correlation_id`. Lúc này, nếu client đã nhận bản đầu tiên, mã đó đã rời khỏi `pending` nên bản thứ hai bị bỏ qua.

**Nếu client đã đóng kết nối** thì queue trả lời có thể đã biến mất. Server gửi với `mandatory=True` để nhận biết trường hợp này. RabbitMQ có thể trả tin bằng `Basic.Return` rồi vẫn xác nhận lần publish bằng `Basic.Ack`. Bản đồng bộ ghi nhận ở `on_return`, bản async bắt `PublishError`. Cả hai in `[SKIP] Reply queue is gone.` và kết thúc yêu cầu để tránh lặp vô hạn. Xem [bài 06](06-reliable-communication.md) và [quy tắc xác nhận của RabbitMQ](https://www.rabbitmq.com/docs/confirms).

## 6. Thử khi server ngừng hoạt động

Nhấn **Ctrl+C** ở terminal 1 để dừng server. Giữ RabbitMQ chạy và bảo đảm không còn server khác đọc `rpc_server_queue`. Tại terminal 2 ở thư mục gốc, chạy lại lệnh sau.

```powershell
uv run python rpc-remote-procedure-call/Client.py 5
```

```text
Requesting Fact(5)
No reply for Fact(5) after 5s.
```

Client tự khai báo `rpc_server_queue` nên vẫn có thể gửi khi chưa có server. Nếu mở [RabbitMQ Management](http://localhost:15672) ở mục **Queues and Streams**, bạn có thể thấy `Consumers = 0` và `Ready` tăng trong thời gian ngắn. Hai cơ chế cùng dùng giá trị `TIMEOUT = 5` trong [rpc_config.py](../rpc-remote-procedure-call/rpc_config.py) nhưng tác động ở hai nơi.

| Cơ chế | Nơi áp dụng | Khi hết hạn |
| --- | --- | --- |
| Timeout | Tiến trình client | Client dừng chờ và dọn mã khỏi `pending`. Bản sync tính thời gian chờ sau khi publish. Bản async đặt cả publish và chờ kết quả trong `asyncio.timeout`. |
| TTL của yêu cầu | Queue trên broker | Yêu cầu hết hạn khi còn chờ trong queue sẽ không được giao cho server. Pika truyền `expiration="5000"` theo mili giây. `aio-pika` nhận `expiration=5` theo giây. |

**Timeout không hủy công việc đang chạy.** Giả sử server nhận yêu cầu ở giây thứ 4 và mất 3 giây để xử lý. Client có thể đã ngừng chờ ở giây thứ 5, trong khi server vẫn hoàn tất ở giây thứ 7. Nếu client còn kết nối, callback bỏ qua mã đã hết hạn. Nếu client đã thoát, server xử lý trường hợp queue biến mất như ở phần 5.

Queue yêu cầu dùng `durable=True`. Ví dụ này không đặt chế độ persistent cho từng yêu cầu. Vì vậy, đừng dựa vào độ bền của queue để suy ra rằng một lời gọi đang chờ sẽ tiếp tục sau khi broker khởi động lại. Xem thêm [TTL trong RabbitMQ](https://www.rabbitmq.com/docs/ttl) và [bài 08 về thử lại](08-retry-dlx.md).

## 7. Áp dụng vào hệ thống cảnh báo thành phố

Khi người dân chỉ cần gửi phản ánh, [ứng dụng gửi một chiều](../assignment-centralized-alert-system/mobile_app.py) đã phù hợp. Khi người dân cần biết **“Hồ sơ A-42 đã được phân công chưa?”**, ứng dụng có thể dùng RPC để hỏi dịch vụ quản lý hồ sơ. Đây là ví dụ thiết kế, còn chương trình chạy ở phần 1 xử lý số nguyên.

| Thành phần | Yêu cầu tra cứu | Phản hồi |
| --- | --- | --- |
| Routing key | `alerts.status.rpc` | `q.mobile` |
| `reply_to` | `q.mobile` | Để trống |
| `correlation_id` | `req-201` | `req-201` |
| Body JSON | `{"alert_id":"A-42"}` | `{"status":"assigned"}` |

Người dân bấm **Làm mới**. Ứng dụng hỏi lại `A-42` với mã mới `req-202`. Nếu phản hồi cũ `req-201` đến sau khi lần chờ đầu đã hết hạn, client bỏ qua nó. `alert_id` xác định hồ sơ cần tra cứu, còn `correlation_id` xác định từng lần hỏi.

Với thao tác **tạo hồ sơ**, server có thể đã lưu dữ liệu rồi mất kết nối trước khi ACK. Khi broker giao lại yêu cầu hoặc client thử lại sau timeout, hãy giữ một mã nghiệp vụ ổn định để tránh tạo hai hồ sơ cho cùng sự cố. Mỗi lần client chủ động gọi lại vẫn cần `correlation_id` mới. Nếu việc xử lý kéo dài nhiều phút, dịch vụ có thể trả mã hồ sơ sớm để người dân tra cứu sau.

Đọc tiếp [hướng dẫn chạy cả hai phiên bản](../rpc-remote-procedure-call/README.md) và [hướng dẫn RPC bằng Python của RabbitMQ](https://www.rabbitmq.com/tutorials/tutorial-six-python).
