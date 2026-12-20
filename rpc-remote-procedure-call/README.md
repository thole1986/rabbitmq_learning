# RPC qua RabbitMQ · Tính giai thừa

Client gọi `Fact(5)`, server tính `5!` rồi trả về `120`. Cả hai chiều đều đi qua default exchange của RabbitMQ. Mỗi lần gọi có một `correlation_id` riêng để client ghép đúng phản hồi với yêu cầu.

```text
Client ── 5 ───► rpc_server_queue ──► Server
Client ◄─ 120 ── queue trả lời    ◄── Server
```

## Chạy thử với hai terminal PowerShell

Chuẩn bị RabbitMQ, `.env` và `.venv` theo [README gốc](../README.md). Các chương trình dùng [rabbitmq_config.py](../rabbitmq_config.py) của dự án. Dùng Python 3.11 trở lên cho `asyncio.timeout`.

Mở hai terminal ở thư mục gốc. Chạy lệnh sau trong cả hai terminal.

```powershell
Set-Location .\rpc-remote-procedure-call
```

Chọn một lệnh ở mỗi hàng. Hai phiên bản dùng cùng giao thức nên có thể chạy client đồng bộ với server bất đồng bộ và ngược lại.

| Terminal | Đồng bộ · pika | Bất đồng bộ · aio-pika |
| --- | --- | --- |
| 1 · Server | `uv run python Server.py` | `uv run python async_Server.py` |
| 2 · Client | `uv run python Client.py` | `uv run python async_Client.py` |

Đợi terminal 1 in `Awaiting RPC requests on rpc_server_queue` rồi mới chạy client. Server sẽ in `called fact(5)`. Terminal 2 sẽ in hai dòng sau rồi thoát.

```text
Requesting Fact(5)
Got the response 120
```

Giữ server chạy. Ở terminal 2, thử gửi nhiều yêu cầu qua một kết nối rồi mở một client khác.

```powershell
uv run python Client.py 0 1 5 10
uv run python async_Client.py 6 5 6
```

Lệnh đầu trả về lần lượt `1`, `1`, `120` và `3628800`. Lệnh sau trả về `720`, `120` và `720`. Bạn có thể chạy hai client đồng thời ở hai terminal riêng. Mỗi client chỉ nhận kết quả của mình. Nếu chạy hai server, chúng chia nhau xử lý các yêu cầu trong cùng queue.

Nhấn **Ctrl+C** ở terminal 1 để dừng server. Chạy lại client khi không có server để thử timeout. Với đầu vào mặc định, chương trình báo `No reply for Fact(5) after 5s.` rồi thoát với mã lỗi. Khởi động lại server để tiếp tục thử.

## Đường đi của một yêu cầu

1. [Client.py](Client.py) hoặc [async_Client.py](async_Client.py) khai báo `rpc_server_queue` với `durable=True`. Mỗi client tạo thêm một queue `exclusive` có tên riêng do RabbitMQ sinh và bắt đầu nghe trước khi gửi.
2. Mỗi lần gọi, client tạo một UUID, lưu đối tượng chờ vào `pending` rồi gửi số nguyên tới `rpc_server_queue`. Thuộc tính `reply_to` chứa tên queue trả lời, còn `correlation_id` chứa UUID của lần gọi.
3. [Server.py](Server.py) hoặc [async_Server.py](async_Server.py) lấy từng yêu cầu với `prefetch_count=1`, tính giai thừa và gửi kết quả tới `reply_to` kèm cùng `correlation_id`. Server chờ broker xác nhận lần gửi phản hồi rồi mới ACK yêu cầu. Ở bản đồng bộ, callback xác nhận và callback nhận yêu cầu chạy trên cùng worker thread nên việc ACK được thực hiện trong `on_confirm`.
4. Client tra `pending` bằng `correlation_id`, trả kết quả cho lời gọi tương ứng rồi bỏ mã đó khỏi bảng. Client ACK cả phản hồi trùng hoặc đến muộn và bỏ qua nội dung của chúng. Khi kết nối đóng, RabbitMQ xóa queue trả lời.

[Thông số chung và hàm tính](rpc_config.py) áp dụng cho cả hai bản.

| Tình huống | Hành vi |
| --- | --- |
| Bỏ qua đối số | Client yêu cầu `5!` như ví dụ gốc. |
| Nhập số âm, số thập phân hoặc số lớn hơn `1000` | CLI từ chối trước khi gửi. Giới hạn này giữ kết quả ở kích thước phù hợp để chuyển thành chuỗi thập phân. |
| Gửi thẳng nội dung sai vào queue kèm đủ thông tin trả lời | Server trả `ERROR: ...` và tiếp tục phục vụ. |
| Thiếu `reply_to`, thiếu `correlation_id` hoặc tự trỏ về queue yêu cầu | Server in `[SKIP]` và loại yêu cầu để tránh lặp. |
| Client đã ngắt kết nối khi server trả lời | Broker trả lại phản hồi không định tuyến được. Server in `[SKIP]` và kết thúc yêu cầu. |

Client chờ tối đa 5 giây cho phản hồi và đặt thời hạn 5 giây cho yêu cầu còn nằm trong queue. Một yêu cầu đã được server nhận vẫn có thể chạy xong sau khi client hết hạn chờ. Xem thêm [bài học RPC](../docs/07-rpc.md).

## Chạy với watchfiles

Trong thư mục `rpc-remote-procedure-call`, dùng lệnh sau ở terminal 1 nếu muốn tự khởi động lại server khi sửa code.

```powershell
uv run watchfiles --filter python 'uv run python Server.py' Server.py rpc_config.py ..\rabbitmq_config.py
```

Đợi server sẵn sàng rồi chạy lệnh sau ở terminal 2. Lệnh gọi `Fact(6)` ngay lần đầu và mỗi khi lưu `async_Client.py`. Việc sửa server hoặc cấu hình chung sẽ không tự gửi lại yêu cầu.

```powershell
uv run watchfiles --filter python 'uv run python async_Client.py 6' async_Client.py
```

Dừng `watchfiles` bằng **Ctrl+C** trong từng terminal.

## Chạy từ thư mục gốc

Có thể dùng đường dẫn file hoặc `python -m` mà không cần đặt `PYTHONPATH`. Chạy hai lệnh đầu ở hai terminal khác nhau. Lệnh cuối chạy [kiểm thử RPC](../tests/test_rpc.py) độc lập với broker.

```powershell
uv run python rpc-remote-procedure-call/async_Server.py
uv run python -m rpc-remote-procedure-call.Client 5
uv run python -m unittest tests.test_rpc -v
```
