# 07 · RPC — Remote Procedure Call

[Danh mục](README.md) · [Độ tin cậy](06-reliable-communication.md)

**Dùng khi** ứng dụng cần câu trả lời cho một yêu cầu cụ thể, ví dụ “Hồ sơ A-42 đang ở trạng thái nào?”. Nếu người dân chỉ gửi cảnh báo rồi thoát như [bài tập](../assignment-centralized-alert-system/README.md), gửi một chiều là đủ. Tác vụ kéo dài nhiều phút có thể trả mã hồ sơ sớm để người dùng tra cứu sau.

## Hai đường truyền tin

```text
Client ── request ──► alerts.status.rpc ──► Worker
Client ◄── reply ──── callback queue   ◄── Worker
```

| Thuộc tính | Ví dụ | Ý nghĩa |
| --- | --- | --- |
| `reply_to` | `amq.gen-XYZ` | Tên queue client đã tạo để nhận phản hồi. |
| `correlation_id` | `req-101` | Mã ghép phản hồi với một lần gọi. Worker sao chép mã vào phản hồi. |
| Body của request | `{"alert_id":"A-42"}` | Mã hồ sơ cần tra cứu, có thể được hỏi nhiều lần. |
| Body của reply | `{"status":"assigned"}` | Kết quả nghiệp vụ do worker trả về. |

## Ví dụ thiết kế client và worker

Mã giả dưới đây mô tả thứ tự thao tác. Client có một queue phản hồi riêng cho cả phiên và bảng `pending` ánh xạ mã yêu cầu tới đối tượng chờ kết quả.

```text
Khi mở client:
    tạo callback queue với tên tự sinh, exclusive=true
    bắt đầu nhận phản hồi trên callback queue

Khi gọi status(alert_id):
    tạo correlation_id mới
    đăng ký đối tượng chờ vào pending trước khi publish
    thử:
        gửi alert_id đến alerts.status.rpc, kèm reply_to và correlation_id
        chờ phản hồi tối đa 5 giây
    cuối cùng:
        xóa correlation_id khỏi pending kể cả khi timeout hoặc gửi lỗi

Khi client nhận reply:
    tìm đối tượng chờ theo correlation_id
    nếu còn đang chờ, chuyển kết quả cho lời gọi đó
    ACK cả phản hồi đã xử lý lẫn phản hồi trùng hoặc đến muộn

Khi worker nhận request:
    kiểm tra yêu cầu rồi tra cứu alert_id
    publish kết quả qua default exchange với routing_key = request.reply_to
    sao chép request.correlation_id vào thuộc tính phản hồi
    kiểm tra kết quả publish, sau đó ACK request
```

Nếu queue trả lời đã bị xóa khi client ngắt kết nối, xử lý lỗi trả tin bằng cách ghi nhận yêu cầu hết hạn và kết thúc theo chính sách dịch vụ. Tránh đưa yêu cầu đó trở lại queue vô hạn.

## Bài tập kiểm tra

Gửi `req-101` hỏi A-42 và `req-102` hỏi B-19. Worker trả lời theo thứ tự sau.

| Phản hồi | Client xử lý |
| --- | --- |
| `req-102 → closed` | Hoàn tất lời gọi B-19 trước. |
| `req-102 → closed` lần nữa | Bỏ qua vì yêu cầu đã hoàn tất. |
| `req-101 → assigned` sau khi đã timeout | Ghi nhận phản hồi muộn, không gán cho lần gọi mới. |

Timeout cho biết client chưa nhận kết quả đúng hạn. Worker có thể vẫn chạy. Với lệnh thay đổi dữ liệu, dùng mã nghiệp vụ ổn định để chống trùng khi thử lại, đồng thời tạo `correlation_id` mới cho mỗi lần chờ. Nếu worker chết sau khi gửi reply nhưng trước ACK request, client cũng có thể nhận nhiều reply.

Tham khảo [RabbitMQ RPC tutorial](https://www.rabbitmq.com/tutorials/tutorial-six-python).
