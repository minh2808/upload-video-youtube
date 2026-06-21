import os
import pickle
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build

# Quyền truy cập: Đọc Drive, Tải lên YouTube, và Đọc thông tin kênh YouTube
SCOPES = [
    'https://www.googleapis.com/auth/drive.readonly',
    'https://www.googleapis.com/auth/youtube.upload',
    'https://www.googleapis.com/auth/youtube.readonly'
]

def get_authenticated_services():
    """
    Xác thực người dùng qua OAuth 2.0.
    Tự động mở trình duyệt nếu chưa có token, hoặc làm mới token nếu đã hết hạn.
    Trả về: drive_service, youtube_service, credentials
    """
    creds = None
    # token.pickle lưu thông tin token đăng nhập của người dùng.
    if os.path.exists('token.pickle'):
        with open('token.pickle', 'rb') as token:
            creds = pickle.load(token)
            
    # Nếu chưa có thông tin đăng nhập hợp lệ
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not os.path.exists('client_secrets.json'):
                raise FileNotFoundError(
                    "Không tìm thấy file 'client_secrets.json'. Vui lòng tải từ Google Cloud Console và đặt vào cùng thư mục với ứng dụng."
                )
            
            flow = InstalledAppFlow.from_client_secrets_file(
                'client_secrets.json', SCOPES)
            creds = flow.run_local_server(port=0)
            
        # Lưu token lại cho những lần sau
        with open('token.pickle', 'wb') as token:
            pickle.dump(creds, token)

    # Khởi tạo các dịch vụ
    drive_service = build('drive', 'v3', credentials=creds)
    youtube_service = build('youtube', 'v3', credentials=creds)

    return drive_service, youtube_service, creds
