# Bài 02 · Phát cảnh báo đến nhiều operator

Người dân gửi một cảnh báo bằng [mobile_app.py](mobile_app.py). [Trung tâm](central_system.py) đọc tin từ queue riêng `demo.city.alerts.02` và chuyển nguyên nội dung sang fanout exchange `demo.city.alerts.fanout`. Mỗi [ứng dụng operator](operator_app.py) nhận một bản qua queue riêng.

```text
mobile_app.py → demo.city.alerts.02 → central_system.py
                                             ↓
                                  demo.city.alerts.fanout
                                    ├─ queue A → Operator-1
                                    ├─ queue B → Operator-2
                                    └─ queue C → Operator-3
```

## Chạy thử với ba operator

Chuẩn bị `.venv`, `.env` và RabbitMQ theo [README gốc](../../README.md). Bài 02 dùng chung [cấu hình kết nối](../../rabbitmq_config.py) của dự án và khai báo queue, exchange trong [alert_config.py](alert_config.py). Hai bài có thể chạy cùng lúc vì mỗi bài có queue đầu vào riêng.

Mở năm terminal PowerShell tại thư mục gốc `rabbitmq_learning`. Trong mỗi terminal, chuyển vào thư mục bài 02.

```powershell
Set-Location .\broadcasting-fanout-exchange\assignment-02
```

**Terminal 1** chạy trung tâm. Chờ dòng `Forwarding demo.city.alerts.02 -> demo.city.alerts.fanout`.

```powershell
uv run python central_system.py
```

**Terminal 2, 3 và 4** chạy mỗi lệnh dưới đây trong một terminal riêng.

```powershell
uv run python operator_app.py Operator-1
uv run python operator_app.py Operator-2
uv run python operator_app.py Operator-3
```

Chờ cả ba in `Listening on` với ba tên queue khác nhau. Tên operator chỉ dùng để hiển thị. Mỗi lần chạy ứng dụng sẽ tạo một queue tạm riêng bằng `exclusive=True` và bind queue đó vào exchange.

**Terminal 5** gửi một cảnh báo từ ứng dụng người dân.

```powershell
uv run python mobile_app.py "Ngập nước tại đường Nguyễn Huệ"
```

## Kiểm tra kết quả

Terminal 5 in `[SENT]`. Terminal 1 tiếp tục chờ tin và không in nội dung cảnh báo. Mỗi terminal operator hiển thị một dòng tương ứng.

```text
[Operator-1] [ALERT] Ngập nước tại đường Nguyễn Huệ
[Operator-2] [ALERT] Ngập nước tại đường Nguyễn Huệ
[Operator-3] [ALERT] Ngập nước tại đường Nguyễn Huệ
```

Thử dừng Operator-3 bằng **Ctrl+C**, gửi tin mới và mở lại Operator-3. Chỉ hai operator đang nghe nhận được tin đó. Gửi thêm một tin khi cả ba đã sẵn sàng để kiểm tra cả ba cùng nhận lại.

## Khi nào cảnh báo được giữ lại?

- **Trung tâm đang tắt.** Ứng dụng người dân gửi tin persistent vào queue durable. Tin chờ trong queue nếu không có consumer nào khác đang đọc. Để cả ba nhận được tin đang chờ, hãy chạy các operator trước khi mở lại trung tâm.
- **Trung tâm đang chạy.** Trung tâm ACK tin đầu vào sau khi RabbitMQ xác nhận lần phát. Xác nhận này không đảm bảo từng operator đã đọc tin. Với `mandatory=False`, nếu chưa có queue nào bind thì cảnh báo đã phát sẽ không được lưu để gửi lại.
- **Operator ngắt kết nối.** RabbitMQ xóa queue tạm của operator đó. Trong [RabbitMQ Management](http://localhost:15672), mở **Exchanges → demo.city.alerts.fanout → Bindings** để xem các queue đang đăng ký.

Nhấn **Ctrl+C** trong các terminal còn chạy để kết thúc bài thử.
