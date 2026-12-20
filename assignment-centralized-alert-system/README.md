# Mô phỏng hệ thống cảnh báo tập trung với RabbitMQ

Mỗi lần chạy ứng dụng di động giả lập, người dân gửi một cảnh báo rồi ứng dụng thoát. Hệ thống trung tâm chạy liên tục và in từng cảnh báo ra terminal. Demo dùng RabbitMQ trên máy cá nhân và chỉ hiển thị tin trong terminal.

```text
mobile_app.py  ──►  RabbitMQ (demo.city.alerts)  ──►  central_system.py
  Producer                   Queue                       Consumer
```

## 1. Chuẩn bị môi trường

Các lệnh dưới đây dùng PowerShell trên Windows. Demo đã được chạy với Python 3.12.10. Nếu đã có môi trường `.venv`, file `.env` và RabbitMQ đang chạy, chuyển đến [bước 3](#3-chạy-demo).

**Chạy lệnh từ thư mục gốc `rabbitmq_learning` trong cả hai terminal.** Hai chương trình dùng chung [rabbitmq_config.py](../rabbitmq_config.py) ở thư mục gốc và import tên queue từ [__init__.py](__init__.py). Dùng `python -m` như bên dưới để Python tìm được các module này.

```powershell
Set-Location D:\my_coding\rabbitmq_learning
```

Nếu lưu dự án ở nơi khác, thay đường dẫn trên bằng thư mục chứa [requirements.txt](../requirements.txt). Khi cài đặt lần đầu, tạo môi trường ảo và cài thư viện.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Tạo file `.env` bên cạnh [docker-compose.yml](../docker-compose.yml) nếu chưa có. Ví dụ cho môi trường demo cục bộ mới:

```dotenv
RABBITMQ_DEFAULT_USER=demo_user
RABBITMQ_DEFAULT_PASS=demo_password
```

Nếu RabbitMQ đã có tài khoản, dùng thông tin đăng nhập hiện tại của broker. Giữ file `.env` riêng tư. Với cluster, đặt `RABBITMQ_ENV_FILE` trong cả hai terminal theo [hướng dẫn chọn cấu hình](../README.md#đổi-giữa-một-broker-và-cluster) rồi chuyển đến bước 3. Bạn cũng có thể chạy trực tiếp `uv run python assignment-centralized-alert-system/central_system.py` từ thư mục gốc.

## 2. Khởi động RabbitMQ

Nếu dùng Docker Desktop, mở Docker Desktop rồi kiểm tra container hiện có.

```powershell
docker ps -a --filter name=rabbitmq
```

- Nếu container `rabbitmq` đang chạy và đã mở cổng `5672` trên máy, dùng luôn container đó.
- Nếu container của demo đang dừng, chạy `docker start rabbitmq`.
- Nếu chưa có container, chạy hai lệnh sau và đợi trạng thái `healthy`.

```powershell
docker compose up -d rabbitmq
docker compose ps
```

Ứng dụng kết nối qua cổng `5672`. Để quan sát queue, mở [RabbitMQ Management](http://localhost:15672), đăng nhập bằng tài khoản RabbitMQ rồi tìm `demo.city.alerts` trong danh sách queue. Queue xuất hiện sau lần đầu một trong hai chương trình kết nối và khai báo queue thành công.

## 3. Chạy demo

### Terminal 1 — Mở màn hình trung tâm

```powershell
.\.venv\Scripts\python.exe -m assignment-centralized-alert-system.central_system
```

Khi thấy dòng sau, giữ terminal này mở.

```text
Waiting for alerts. Press Ctrl+C to stop.
```

### Terminal 2 — Gửi cảnh báo

Mở PowerShell thứ hai tại thư mục gốc dự án. Đặt toàn bộ nội dung trong dấu ngoặc kép để chương trình nhận một đối số duy nhất.

```powershell
.\.venv\Scripts\python.exe -m assignment-centralized-alert-system.mobile_app "Ngập nước tại đường Nguyễn Huệ"
.\.venv\Scripts\python.exe -m assignment-centralized-alert-system.mobile_app "Cây đổ tại đường Lê Lợi"
```

Sau mỗi lệnh, ứng dụng in một dòng `[SENT]` rồi trả quyền điều khiển về PowerShell.

```text
[SENT] Ngập nước tại đường Nguyễn Huệ
[SENT] Cây đổ tại đường Lê Lợi
```

Terminal 1 hiển thị hai cảnh báo và tiếp tục chờ tin mới.

```text
[ALERT] Ngập nước tại đường Nguyễn Huệ
[ALERT] Cây đổ tại đường Lê Lợi
```

Nhấn **Ctrl+C** ở Terminal 1 để dừng hệ thống trung tâm. RabbitMQ vẫn chạy và có thể tiếp tục nhận tin.

## 4. Thử gửi khi trung tâm đang tắt

Thử nghiệm này cho thấy vai trò của hàng đợi. Đảm bảo không còn chương trình nào khác đang đọc `demo.city.alerts`.

1. Dừng chương trình ở Terminal 1 bằng `Ctrl+C`, giữ RabbitMQ hoạt động.
2. Chạy lệnh dưới đây ở Terminal 2.

   ```powershell
   .\.venv\Scripts\python.exe -m assignment-centralized-alert-system.mobile_app "Tin thử khi trung tâm đang tắt"
   ```

3. Mở RabbitMQ Management và chọn queue `demo.city.alerts`. Nếu queue ban đầu trống, sau khi cập nhật thống kê, mục **Ready** sẽ hiển thị 1 tin đang chờ.
4. Chạy lại lệnh mở trung tâm ở Terminal 1. Dòng `[ALERT] Tin thử khi trung tâm đang tắt` sẽ xuất hiện mà không cần gửi lại.
5. Sau khi xử lý xong, **Ready** và **Unacked** (số tin đã giao nhưng chưa được xác nhận) đều về 0 nếu không có thêm tin.

## 5. Đọc mã nguồn theo luồng gửi nhận

1. Cả hai chương trình gọi `connect_async()`, mở channel và khai báo cùng queue với `durable=True`. Vì cả hai đều khai báo queue nên có thể chạy chương trình nào trước cũng được.
2. [mobile_app.py](mobile_app.py) loại bỏ khoảng trắng ở hai đầu, từ chối tin rỗng và mã hóa nội dung thành UTF-8. Chương trình gửi tin qua `default_exchange` với `routing_key` bằng tên queue. RabbitMQ chuyển tin đến queue trùng tên.
3. [central_system.py](central_system.py) dùng `async for` trên `queue.iterator()` để chờ từng tin, giải mã UTF-8 và in ngay ra terminal.
4. Khi khối `async with message.process()` kết thúc thành công, `aio-pika` gửi xác nhận (ACK) cho RabbitMQ. Dòng `[SENT]` ở ứng dụng gửi không đảm bảo trung tâm đã in tin. Hãy quan sát `[ALERT]` để kiểm tra đầu nhận.

Queue được khai báo **durable** và từng tin được đánh dấu **persistent** để RabbitMQ có thể khôi phục các tin đang chờ sau khi khởi động lại với cùng dữ liệu. Cấu hình Compose lưu dữ liệu trong volume `rabbitmq_data`.

Nếu chạy nhiều bản trung tâm cùng đọc một queue, RabbitMQ phân phối các tin giữa các consumer. Để theo dõi toàn bộ cảnh báo trên một màn hình trong demo, chỉ chạy một bản trung tâm.

## 6. Xử lý lỗi thường gặp

| Triệu chứng | Cách xử lý |
| --- | --- |
| `ModuleNotFoundError` hoặc lỗi relative import | Kiểm tra thư mục hiện tại bằng `Get-Location`. Chạy từ thư mục gốc với `-m` và đúng đường dẫn Python của `.venv`. |
| Thiếu `aio_pika` hoặc `dotenv` | Cài lại thư viện bằng lệnh `pip install -r requirements.txt` với Python trong `.venv` như bước 1. |
| Docker báo tên `/rabbitmq` đã được dùng | Kiểm tra container hiện có theo bước 2. Nếu đúng broker của demo, dùng lại container đó. |
| `Connection refused` | Kiểm tra RabbitMQ đã sẵn sàng và chạy `Test-NetConnection localhost -Port 5672`. Kết quả mong đợi là `TcpTestSucceeded : True`. |
| `ACCESS_REFUSED` hoặc thiếu thông tin đăng nhập | Kiểm tra file `.env` ở thư mục gốc và tài khoản thực tế trên broker. Thay đổi `.env` không tự cập nhật mật khẩu tài khoản đã tồn tại. |
| `unrecognized arguments` hoặc `Alert text cannot be empty.` | Nhập nội dung có ít nhất một ký tự khác khoảng trắng và đặt cả câu trong dấu ngoặc kép. |
| Có `[SENT]` nhưng chưa thấy `[ALERT]` | Kiểm tra Terminal 1 còn chạy, tên queue và số consumer trong RabbitMQ Management. Xem bước 4 nếu tin còn ở trạng thái **Ready**. |
