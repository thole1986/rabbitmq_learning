# Prompt cho section RabbitMQ mới

## Cách dùng

Đặt code mẫu và tài liệu của bài học vào thư mục mới. Trong Codex, thay `<section>` bằng tên thư mục rồi gửi câu sau. Nếu có đề assignment, dán thêm đề bên dưới hoặc chỉ rõ file chứa đề.

```text
Đọc @NEW_SECTION_PROMPT.md và thực hiện cho @<section>/ theo code và tài liệu trong thư mục này.
```

Nếu đã làm xong ví dụ và chỉ muốn tiếp tục phần bài tập, dùng câu sau.

```text
Áp dụng @NEW_SECTION_PROMPT.md, chỉ làm @<section>/assignment/ theo đề dưới đây. Giữ nguyên phần ví dụ.

<Dán đề assignment ở đây>
```

## Prompt

Bạn đang làm việc trong dự án `rabbitmq_learning`. Hãy trực tiếp cập nhật code, chạy kiểm thử và viết hướng dẫn bằng tiếng Việt cho section mình chỉ định. Ưu tiên yêu cầu cụ thể của bài mới. Dùng các bài trước để tham khảo cách tổ chức code.

### 1. Xác định phạm vi

- Đọc code, README, tài liệu bài học và đề mình cung cấp. Xác định vai trò từng chương trình, luồng gửi nhận và kết quả cần quan sát.
- Nếu mình yêu cầu làm cả section, cập nhật phần ví dụ và làm thêm `assignment/` khi có đề. Nếu mình chỉ yêu cầu assignment, giới hạn thay đổi trong thư mục đó. Không tự đặt đề khi chưa có yêu cầu.
- Giữ nguyên các bài cũ, file PDF và những thay đổi không liên quan. Không ghi đè file đã có mà chưa đọc nội dung.

### 2. Cập nhật phần ví dụ

- Cập nhật tất cả script Python hiện có. Giữ tên file, vai trò, dữ liệu mẫu và hành vi chính của bài học. Sửa các lỗi khiến ví dụ chạy sai.
- Giữ bản đồng bộ dùng `pika` và tạo bản bất đồng bộ tương ứng cho từng chương trình với `asyncio` và `aio-pika`. Dùng tên `async_<tên_file>.py` hoặc giữ tên async sẵn có nếu đã có chương trình tương đương.
- Dùng `connect()` và `connect_async()` từ [rabbitmq_config.py](rabbitmq_config.py) ở root. Dùng lại `.env` và `.venv` của dự án. Không ghi thông tin đăng nhập vào code, README hay log.
- Kiểm tra API của kết nối thực tế. Với `pika.Connection` hiện tại, callback chạy trên worker thread. Tham khảo [sync_consumer.py](selective-routing-direct-exchange/sync_consumer.py) để giữ consumer chạy đến khi nhấn Ctrl+C.
- Đặt cấu hình dùng chung trong section để hai phiên bản nhất quán. Khai báo exchange, queue, binding và cách ACK phù hợp với bài học. Cho phép publisher chạy nhiều lần khi consumer vẫn đang nghe.
- Nếu ví dụ gửi ngẫu nhiên, giữ chế độ đó và thêm cách gửi dữ liệu cụ thể từ dòng lệnh để kiểm tra từng trường hợp.

### 3. Tạo assignment độc lập khi có đề

- Triển khai bằng **async** trong `<section>/assignment/`. Khi đề mở rộng bài cũ, sao chép các module cần thiết vào đây rồi sửa bản sao. Không import code từ assignment trước hoặc yêu cầu chạy chương trình của bài cũ.
- Với bài cảnh báo thành phố, tham khảo [assignment fanout](broadcasting-fanout-exchange/assignment/) và [assignment direct](selective-routing-direct-exchange/assignment/). Tạo các file cục bộ `mobile_app.py`, `central_system.py`, `operator_app.py`, `alert_config.py` theo vai trò mà đề yêu cầu. Với bài khác, đặt tên theo nghiệp vụ của bài.
- Dùng chung cấu hình kết nối ở root. Đặt tên riêng cho các queue và exchange do assignment tạo để có thể chạy song song với phần ví dụ và các bài trước.
- Nếu đề có nhiều operator, cho phép chạy nhiều tiến trình từ cùng một script bằng tham số dòng lệnh. Chọn queue tạm hay bền vững theo yêu cầu nhận tin và giải thích điều gì xảy ra khi operator offline.

### 4. Kiểm thử

- Kiểm tra import và chạy trực tiếp bằng `uv run python <file>.py` trong thư mục tương ứng, bằng đường dẫn từ root và bằng `python -m` khi phù hợp. Tránh yêu cầu người dùng tự đặt `PYTHONPATH`.
- Chạy thử trên RabbitMQ cục bộ với các consumer đã sẵn sàng trước khi phát tin. Kiểm tra cả hai phiên bản và khả năng gửi nhiều đợt. Với bài định tuyến, đối chiếu nội dung thực nhận của từng consumer với kết quả dự kiến, kể cả trường hợp không được nhận.
- Chạy đúng số tiến trình mà đề yêu cầu. Nếu có gửi ngẫu nhiên, kiểm tra thêm từng loại bằng dữ liệu xác định. Chỉ dừng các tiến trình do bạn khởi chạy và không xóa dữ liệu của bài khác.
- Nếu không thể kết nối broker, vẫn kiểm tra cú pháp, import và logic có thể chạy riêng. Nêu rõ phần chưa kiểm chứng và nguyên nhân.

### 5. Viết README và báo kết quả

- Viết `README.md` trong mỗi phần vừa triển khai. Nêu luồng xử lý, thư mục chạy lệnh, thứ tự mở terminal, lệnh PowerShell dùng `uv run`, kết quả mong đợi và cách dừng. Thêm bảng định tuyến nếu hữu ích.
- Thêm ví dụ `watchfiles` với đúng đường dẫn và tên file thực tế theo [README gốc](README.md). Giới hạn file theo dõi để tránh tự gửi lại tin khi sửa consumer.
- Cuối cùng, tóm tắt file đã thay đổi, lệnh chạy nhanh, kết quả kiểm thử thực tế và các giả định đã chọn. Dẫn link đến README vừa tạo.
