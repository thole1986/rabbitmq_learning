# Lọc sự kiện hệ thống bằng topic exchange

Publisher gửi mỗi sự kiện một lần vào topic exchange `system_exchange`. RabbitMQ so khớp routing key với mẫu mà từng queue đã đăng ký. Chẳng hạn, `W.M.A3.C2` vừa là cảnh báo từ C2, vừa yêu cầu hành động A3 nên hai consumer cùng nhận tin.

| Vị trí trong key | Trường | Giá trị |
| --- | --- | --- |
| 1 | Severity | `E` (Error), `W` (Warning), `I` (Info) |
| 2 | Priority | `H` (High), `M` (Med), `L` (Low) |
| 3 | Action | `A1`, `A2`, `A3` |
| 4 | Component | `C1`, `C2`, `C3` |

Trong binding, `#` khớp từ không đến nhiều phần, còn `*` khớp đúng một phần. Dấu chấm ngăn cách các phần. [routing.py](routing.py) chứa ba mẫu, tên exchange và danh sách 81 key hợp lệ.

| Consumer | Binding | Nhận khi |
| --- | --- | --- |
| ErrorHandler | `E.#` | Severity là `E` |
| WarningsFromC2 | `W.#.C2` | Severity là `W` và component là `C2` |
| A3ActionTaker | `#.A3.#` | Có phần `A3` trong key |

## Chạy với bốn terminal PowerShell

Chuẩn bị RabbitMQ, `.env` và `.venv` theo [README gốc](../README.md). Mở bốn terminal tại thư mục gốc và chạy lệnh sau ở mỗi terminal.

```powershell
Set-Location .\topic-exchange-pattern-based-routing
```

Chọn một lệnh trên mỗi hàng, có thể kết hợp hai phiên bản. Chờ cả ba consumer in `Listening on` rồi mới chạy publisher.

| Terminal | Đồng bộ · pika | Bất đồng bộ · aio-pika |
| --- | --- | --- |
| 1 | `uv run python errorhandlingsub.py` | `uv run python async_errorhandlingsub.py` |
| 2 | `uv run python allwarningsfromC2.py` | `uv run python async_allwarningsfromC2.py` |
| 3 | `uv run python A3actiontaker.py` | `uv run python async_A3actiontaker.py` |
| 4 | `uv run python publisher.py E.H.A3.C1 W.M.A3.C2 W.L.A1.C2 I.L.A2.C1` | `uv run python async_publisher.py E.H.A3.C1 W.M.A3.C2 W.L.A1.C2 I.L.A2.C1` |

Đối chiếu từng dòng `[Sent]` ở terminal 4 với ba terminal còn lại.

| Routing key | ErrorHandler | WarningsFromC2 | A3ActionTaker |
| --- | :---: | :---: | :---: |
| `E.H.A3.C1` | ✓ | | ✓ |
| `W.M.A3.C2` | | ✓ | ✓ |
| `W.L.A1.C2` | | ✓ | |
| `I.L.A2.C1` | | | |

Ví dụ, terminal 3 sẽ in hai dòng sau.

```text
[A3ActionTaker] E.H.A3.C1 ::::: <Message>
[A3ActionTaker] W.M.A3.C2 ::::: <Message>
```

Tin cuối không khớp mẫu nào nên cả ba consumer đều bỏ qua. Giữ các consumer đang chạy và thử thêm ở terminal 4.

```powershell
# Mỗi lệnh không có tham số gửi 10 tin ngẫu nhiên, có thể trùng key
uv run python publisher.py
uv run python async_publisher.py

# Chỉ terminal 3 nhận tin
uv run python async_publisher.py I.L.A3.C1
```

Nhấn **Ctrl+C** để dừng từng consumer. Exchange được khai báo `durable=True`. Mỗi consumer dùng một queue tạm `exclusive` và ACK tự động vì bài này chỉ in log. Khi đóng kết nối, RabbitMQ xóa queue đó. Consumer mở lại chỉ nhận tin từ lúc bind queue mới. Mở cả hai phiên bản của cùng một vai trò sẽ cho hai bản in riêng biệt.

## Tự chạy lại publisher với watchfiles

Từ thư mục section, chạy lệnh sau thay cho lệnh ở terminal 4.

```powershell
uv run watchfiles --filter python 'uv run python publisher.py W.M.A3.C2' publisher.py routing.py ..\rabbitmq_config.py
```

Lệnh gửi một tin ngay khi chạy và gửi lại khi lưu một trong ba file được liệt kê. Sửa file consumer sẽ không phát lại tin. Khi đổi binding, khởi động lại consumer trước khi kiểm tra. Dừng `watchfiles` bằng **Ctrl+C**.

Xem thêm [bài học về wildcard](../docs/05-topic-exchange.md) và [assignment hệ thống cảnh báo thành phố](assignment/README.md).
