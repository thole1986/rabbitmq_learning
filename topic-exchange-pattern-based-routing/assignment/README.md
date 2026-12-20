# Phân phối phản ánh theo loại và độ ưu tiên

Người dân gửi `Category: Priority: Nội dung`. Ví dụ, với `Complaint: High: Mất điện từ 18:30.`, trung tâm tạo routing key `Complaint.High`. Operator-1, Operator-3 và Operator-4 đều in nguyên văn tin này. Operator-2 chỉ nhận `Alert`.

1. [mobile_app.py](mobile_app.py) gửi tin vào queue đầu vào `demo.city.alerts.04` qua default exchange.
2. [central_system.py](central_system.py) tách hai trường đầu và publish một lần vào topic exchange `demo.city.alerts.topic`. Độ ưu tiên ở đây là một phần của routing key, không thay đổi thứ tự xử lý trong queue.
3. RabbitMQ chuyển tin đến các queue có binding phù hợp. Mỗi tiến trình [operator_app.py](operator_app.py) đọc queue của mình, in tin ra terminal rồi ACK.

| Operator | Binding | Tin nhận | Số tin trong một đợt mẫu |
| --- | --- | --- | ---: |
| Operator-1 | `*.High` | Mọi tin ưu tiên High | 3 |
| Operator-2 | `Alert.*` | Mọi cảnh báo | 3 |
| Operator-3 | `Complaint.High` | Khiếu nại ưu tiên High | 1 |
| Operator-4 | `#` | Mọi tin hợp lệ | 9 |

`*` khớp đúng một phần của key. `#` khớp từ không đến nhiều phần. Bốn queue có tên dạng `demo.city.alerts.topic.Operator-1`. Xem [alert_config.py](alert_config.py) để kiểm tra binding và định dạng tin.

## Chạy với sáu terminal PowerShell

Chuẩn bị RabbitMQ, `.env` và `.venv` theo [README gốc](../../README.md). Bài tập dùng chung [cấu hình kết nối](../../rabbitmq_config.py) và chạy độc lập với các bài trước. Trong mỗi terminal, bắt đầu ở thư mục gốc và chạy lệnh sau.

```powershell
Set-Location .\topic-exchange-pattern-based-routing\assignment
```

Chạy từng lệnh trên một terminal riêng. Chờ trung tâm in `Routing` và cả bốn operator in `Listening on` trước khi chạy lệnh cuối.

| Terminal | Lệnh |
| --- | --- |
| 1 · Trung tâm | `uv run python central_system.py` |
| 2 | `uv run python operator_app.py Operator-1` |
| 3 | `uv run python operator_app.py Operator-2` |
| 4 | `uv run python operator_app.py Operator-3` |
| 5 | `uv run python operator_app.py Operator-4` |
| 6 · Người dân | `uv run python mobile_app.py` |

Mỗi lần chạy không có tham số, ứng dụng xáo trộn chín tin mẫu để gửi đủ mọi cặp loại và độ ưu tiên. Nếu các queue ban đầu trống, đối chiếu từng dòng `[SENT]` với số operator trong bảng sau. Ví dụ, `1, 2, 4` nghĩa là tin xuất hiện đúng một lần ở mỗi màn hình của Operator-1, Operator-2 và Operator-4.

| Loại | Low | Med | High |
| --- | --- | --- | --- |
| Alert | 2, 4 | 2, 4 | 1, 2, 4 |
| Suggestion | 4 | 4 | 1, 4 |
| Complaint | 4 | 4 | 1, 3, 4 |

## Thử từng tin và thử khi operator offline

Giữ các tiến trình đang chạy. Tại terminal 6, thử hai lệnh sau.

```powershell
uv run python mobile_app.py "Alert: High: Có cháy ở chợ."
uv run python mobile_app.py "Suggestion: Low: Nên lắp thêm đèn đường."
```

Tin đầu xuất hiện ở operator 1, 2 và 4. Chỉ operator 4 nhận tin thứ hai.

Dừng Operator-3 ở terminal 4 bằng **Ctrl+C** rồi gửi tin sau tại terminal 6.

```powershell
uv run python mobile_app.py "Complaint: High: Mất điện từ 18:30."
```

Operator-1 và Operator-4 nhận ngay. Mở lại `uv run python operator_app.py Operator-3` tại terminal 4 để nhận tin đang chờ.

```text
[Operator-3] Complaint: High: Mất điện từ 18:30.
```

Trung tâm bind sẵn bốn queue trước khi đọc tin. Các queue và topic exchange đều durable, tin được gửi ở chế độ persistent. Trung tâm chỉ ACK tin hợp lệ sau khi broker xác nhận lần publish. Hai tiến trình cùng tên operator sẽ chia nhau đọc một queue.

Tên loại và mức ưu tiên phân biệt chữ hoa, chữ thường. Ứng dụng chỉ tách hai dấu `:` đầu tiên nên giữ nguyên giờ `18:30`. Tin thiếu trường, sai loại, sai mức ưu tiên hoặc có nội dung trống bị từ chối ở CLI. Nếu gửi trực tiếp tin sai định dạng vào queue đầu vào, trung tâm in `[SKIP]`, ACK và đọc tin kế tiếp.

## Tự chạy lại với watchfiles

Trong thư mục `assignment`, dùng lệnh sau ở terminal 6 để gửi chín tin mẫu khi khởi động và mỗi lần lưu `mobile_app.py`.

```powershell
uv run watchfiles --filter python 'uv run python mobile_app.py' mobile_app.py
```

Sửa `operator_app.py` hoặc `central_system.py` sẽ không gửi lại tin. Nhấn **Ctrl+C** để dừng `watchfiles` và từng chương trình đang chạy.
