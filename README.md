# Auto Upload: Google Drive to YouTube

Đây là ứng dụng Desktop (phát triển bằng Python & CustomTkinter) giúp bạn tự động lấy video chất lượng cao từ Google Drive cá nhân và tải thẳng lên kênh YouTube cá nhân của bạn. 

Điểm nổi bật của công cụ này là khả năng **Chuyển tiếp luồng (Streaming Upload)**: Dữ liệu được đọc từng phần nhỏ từ Drive và đẩy trực tiếp sang YouTube mà **không cần lưu file vật lý trên ổ cứng**, giúp tiết kiệm băng thông cục bộ và không tốn dung lượng ổ đĩa, đồng thời giữ nguyên chất lượng gốc (Full HD 1080p, 4K, v.v.).

## Các Tính Năng Chính
1. **Giao diện hiện đại (Dark Mode)**: Dễ nhìn, dễ sử dụng, tích hợp thanh tiến trình tải lên.
2. **Upload 1 Video (Single Mode)**: 
   - Nhập link một video bất kỳ từ Google Drive.
   - Tuỳ chỉnh Tiêu đề, Mô tả, Tags và chế độ hiển thị (Public/Private/Unlisted).
3. **Upload Hàng Loạt (Batch Mode)**: 
   - Chỉ cần dán link của một Thư mục Google Drive.
   - Tool tự động quét tất cả các file video bên trong thư mục.
   - Tự động dùng tên file làm tiêu đề và lần lượt upload từng video một lên YouTube.

---

## Hướng Dẫn Cài Đặt

### 1. Yêu cầu hệ thống
- Môi trường: Đã cài đặt **Python 3.8+**.
- Git (nếu muốn clone code).

### 2. Cài đặt thư viện
Mở Terminal/Command Prompt tại thư mục dự án và chạy:
```bash
pip install -r requirements.txt
```

### 3. Cấu hình API Google (Bắt buộc)
Vì ứng dụng can thiệp vào tài khoản cá nhân của bạn, bạn cần tạo API Key xác thực.
1. Truy cập [Google Cloud Console](https://console.cloud.google.com/).
2. Tạo một Project mới.
3. Vào mục **APIs & Services > Library**, tìm và **Enable (Bật)** 2 thư viện:
   - `Google Drive API`
   - `YouTube Data API v3`
4. Vào mục **OAuth consent screen**, cấu hình màn hình đăng nhập (chọn External, điền tên app tuỳ ý). Trong phần **Test users**, hãy thêm email Google của bạn vào.
5. Vào mục **Credentials > Create Credentials > OAuth client ID**.
   - Chọn *Application type* là **Desktop app**.
   - Nhấn Create.
6. Nhấn nút **Download JSON** để tải file cấu hình về máy. Đổi tên file vừa tải thành `client_secrets.json` và **để vào cùng thư mục chứa file `main_ui.py`**.

---

## Hướng Dẫn Sử Dụng

1. Khởi động công cụ bằng lệnh:
   ```bash
   python main_ui.py
   ```
2. **Lần đầu tiên mở app**, một tab trình duyệt web sẽ tự động bật lên.
   - Đăng nhập bằng tài khoản Google của bạn.
   - Nhấn **Cho phép (Allow)** quyền truy cập xem Google Drive và đăng YouTube.
   - Sau đó trình duyệt sẽ báo "Authentication flow has completed", bạn có thể đóng trình duyệt. App đã tự động tạo file `token.pickle` lưu lại phiên đăng nhập.
3. Trên giao diện App:
   - **Với Tab 1 Video**: Copy link file video Drive dán vào, điền thông tin và nhấn "Bắt đầu Upload".
   - **Với Tab Hàng loạt**: Copy link thư mục Drive dán vào, chọn chế độ (Private/Public) và nhấn "Bắt đầu Upload Hàng Loạt". Bảng Log sẽ chạy để báo cáo tiến độ từng file.

### Lưu ý
- Tốc độ upload phụ thuộc vào kết nối mạng của máy tính bạn (do dữ liệu stream qua RAM của máy tính).
- Nếu không thấy video hiện lên YouTube ngay lập tức, vui lòng chờ vài phút vì YouTube cần thời gian để xử lý định dạng video.

## License
Dự án được xây dựng phục vụ nhu cầu tự động hóa cá nhân. Vui lòng bảo mật file `client_secrets.json` và `token.pickle` của bạn.
