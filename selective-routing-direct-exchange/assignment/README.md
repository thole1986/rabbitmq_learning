# Phân loại phản ánh của người dân bằng direct exchange

[Ứng dụng người dân](mobile_app.py) gửi nguyên văn mọi tin vào queue `demo.city.alerts.03`. [Trung tâm](central_system.py) lấy phần trước dấu `:` đầu tiên làm routing key rồi chuyển nguyên văn tin qua direct exchange `demo.city.alerts.direct`.

| Ví dụ do người dân gửi | Routing key | Queue nhận | Người nhận |
| --- | --- | --- | --- |
| `Alert: Có cháy ở chợ.` | `Alert` | `demo.city.alerts.direct.Alert` | Operator-1 |
| `Suggestion: Nên lắp thêm đèn đường.` | `Suggestion` | `demo.city.alerts.direct.Suggestion` | Operator-2 |
| `Complaint: Mất điện từ 18:30.` | `Complaint` | `demo.city.alerts.direct.Complaint` | Operator-3 |

## Chạy thử với năm terminal

Chuẩn bị RabbitMQ, `.env` và `.venv` theo [README gốc](../../README.md). Bài này có mã nguồn, queue và exchange riêng. Các chương trình dùng chung [cấu hình kết nối](../../rabbitmq_config.py) của dự án. Bạn có thể chạy song song với bài fanout.

Trong mỗi terminal PowerShell, bắt đầu từ thư mục gốc dự án và chuyển vào thư mục bài tập.

```powershell
Set-Location .\selective-routing-direct-exchange\assignment
```

Chạy mỗi lệnh dưới đây ở một terminal riêng. Chờ trung tâm in `Routing` và ba operator in `Listening on` trước khi chạy lệnh cuối để dễ quan sát.

| Terminal | Lệnh |
| --- | --- |
| 1 · Trung tâm | `uv run python central_system.py` |
| 2 · Cảnh báo | `uv run python operator_app.py Operator-1` |
| 3 · Đề xuất | `uv run python operator_app.py Operator-2` |
| 4 · Khiếu nại | `uv run python operator_app.py Operator-3` |
| 5 · Người dân | `uv run python mobile_app.py` |

Ứng dụng người dân xáo trộn chín tin mẫu rồi gửi từng tin. Nếu các queue ban đầu trống, mỗi operator nhận đúng ba tin thuộc loại của mình. Đối chiếu các dòng `[SENT]` ở terminal 5 với nội dung trên từng màn hình operator. Chạy lại lệnh ở terminal 5 để thử một thứ tự khác.

## Gửi từng tin

Chạy lần lượt trong terminal 5.

```powershell
uv run python mobile_app.py "Alert: Có cháy ở chợ."
uv run python mobile_app.py "Suggestion: Nên lắp thêm đèn đường."
uv run python mobile_app.py "Complaint: Mất điện từ 18:30."
```

Chỉ Operator-3 nhận tin cuối và phần giờ `18:30` vẫn nguyên vẹn. Tên loại phân biệt chữ hoa và chữ thường. Ứng dụng từ chối tin thiếu dấu `:`, sai loại hoặc có nội dung trống. Nếu tin sai định dạng đi thẳng vào queue đầu vào, trung tâm in `[SKIP]` và tiếp tục xử lý tin sau.

## Thử khi operator tạm dừng

1. Dừng Operator-2 bằng **Ctrl+C** rồi gửi một tin `Suggestion`.
2. Trong [RabbitMQ Management](http://localhost:15672), mở **Queues and Streams** và tìm `demo.city.alerts.direct.Suggestion`. Tin sẽ chờ tại queue này.
3. Chạy lại `uv run python operator_app.py Operator-2` để nhận tin đang chờ.

Trung tâm tạo và bind cả ba queue trước khi đọc tin. Các queue dùng `durable=True`, tin được gửi ở chế độ persistent. Nếu mở hai tiến trình cùng tên operator, chúng cùng đọc một queue và chia nhau nhận tin. Xem [alert_config.py](alert_config.py) để thay đổi ánh xạ giữa operator và loại tin.

Nhấn **Ctrl+C** ở các terminal còn chạy để kết thúc.
