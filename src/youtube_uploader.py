import io
import re
import requests
from googleapiclient.http import MediaIoBaseUpload
from googleapiclient.errors import HttpError

class DriveStream(io.RawIOBase):
    """
    Wrapper để đọc dữ liệu dạng stream trực tiếp từ Google Drive.
    Hỗ trợ seek() bằng cách mở lại connection với header Range, 
    giúp YouTube API có thể tải lại chunk nếu gặp lỗi mạng.
    """
    def __init__(self, file_id, file_size, creds):
        self.file_id = file_id
        self.file_size = int(file_size)
        self.creds = creds
        self._pos = 0
        self.url = f"https://www.googleapis.com/drive/v3/files/{self.file_id}?alt=media"
        self.response = None
        self._open_stream()

    def _open_stream(self, start=0):
        from google.auth.transport.requests import Request
        if self.response:
            self.response.close()
            
        if start >= self.file_size:
            # Nếu vị trí start bằng hoặc vượt quá kích thước file, nghĩa là đã đến cuối file (EOF).
            # Không cần gọi mạng nữa, chỉ trả về rỗng.
            import io
            self.response = None
            self.raw = io.BytesIO(b"")
            return
            
        # Tự động refresh token nếu hết hạn (thường sau 1 tiếng)
        if not self.creds.valid or self.creds.expired:
            self.creds.refresh(Request())
            
        headers = {"Authorization": f"Bearer {self.creds.token}"}
        if start > 0:
            headers["Range"] = f"bytes={start}-"
        # Thêm timeout (60 giây) để tránh bị treo vĩnh viễn
        self.response = requests.get(self.url, headers=headers, stream=True, timeout=60)
        
        if self.response.status_code >= 400:
            raise Exception(f"Lỗi từ Google Drive: HTTP {self.response.status_code} - {self.response.text}")
            
        self.raw = self.response.raw

    def read(self, size=-1):
        import time
        max_retries = 5
        retries = 0
        while retries < max_retries:
            try:
                data = self.raw.read(size)
                self._pos += len(data)
                return data
            except Exception as e:
                retries += 1
                if retries >= max_retries:
                    raise Exception(f"Không thể đọc luồng mạng từ Google Drive sau nhiều lần thử lại: {e}")
                print(f"Mạng chập chờn (Lần {retries}), đang tự động kết nối lại...")
                time.sleep(2)
                self._open_stream(start=self._pos)

    def tell(self):
        return self._pos

    def seek(self, offset, whence=io.SEEK_SET):
        if whence == io.SEEK_SET:
            target = offset
        elif whence == io.SEEK_CUR:
            target = self._pos + offset
        elif whence == io.SEEK_END:
            target = self.file_size + offset
        else:
            raise ValueError("Invalid whence")

        if target != self._pos:
            self._pos = target
            self._open_stream(start=self._pos)
        return self._pos

    def seekable(self):
        return True

    def readable(self):
        return True

    def close(self):
        if self.response:
            self.response.close()
        super().close()


def extract_drive_id(url):
    """Trích xuất ID file hoặc folder từ link Google Drive"""
    # Regex cho file (d/ID/view, id=ID)
    file_match = re.search(r"/d/([a-zA-Z0-9_-]+)|id=([a-zA-Z0-9_-]+)", url)
    if file_match:
        return file_match.group(1) or file_match.group(2)
    # Regex cho folder (folders/ID)
    folder_match = re.search(r"folders/([a-zA-Z0-9_-]+)", url)
    if folder_match:
        return folder_match.group(1)
    return None

def get_drive_file_metadata(drive_service, file_id):
    """Lấy thông tin metadata của 1 file trên Drive"""
    return drive_service.files().get(
        fileId=file_id, 
        fields="id, name, size, mimeType"
    ).execute()

def get_videos_in_folder(drive_service, folder_id):
    """Lấy danh sách các file video trong một thư mục Drive"""
    videos = []
    page_token = None
    query = f"'{folder_id}' in parents and mimeType contains 'video/' and trashed = false"
    while True:
        response = drive_service.files().list(
            q=query,
            spaces='drive',
            fields='nextPageToken, files(id, name, size, mimeType)',
            pageToken=page_token
        ).execute()
        for file in response.get('files', []):
            videos.append(file)
        page_token = response.get('nextPageToken', None)
        if page_token is None:
            break
    return videos

def get_recently_uploaded_titles(youtube_service):
    """Lấy danh sách (set) tiêu đề các video đã upload (50 video gần nhất) trên kênh"""
    titles = set()
    try:
        channels_response = youtube_service.channels().list(
            mine=True,
            part='contentDetails'
        ).execute()
        
        for channel in channels_response.get('items', []):
            uploads_list_id = channel['contentDetails']['relatedPlaylists']['uploads']
            
            request = youtube_service.playlistItems().list(
                playlistId=uploads_list_id,
                part='snippet',
                maxResults=50
            )
            response = request.execute()
            for item in response.get('items', []):
                titles.add(item['snippet']['title'])
    except Exception as e:
        print(f"Không thể kiểm tra lịch sử YouTube: {e}")
    return titles

def upload_video_to_youtube(drive_service, youtube_service, creds, file_metadata, title, description, tags, privacy_status, progress_callback):
    """
    Upload 1 video từ Drive lên YouTube bằng cơ chế Streaming chunk-by-chunk.
    """
    mime_type = file_metadata.get('mimeType', '')
    if mime_type == 'application/vnd.google-apps.folder':
        raise ValueError("Link bạn dán là Thư mục. Vui lòng chuyển sang Tab 'Upload Thư Mục (Batch)'.")
    if mime_type == 'application/vnd.google-apps.shortcut':
        raise ValueError("Link bạn dán là Shortcut. Vui lòng copy link của File Video gốc.")
    if 'video' not in mime_type.lower():
        raise ValueError(f"File này không phải là Video (Định dạng: {mime_type}).")

    file_id = file_metadata['id']
    file_size = int(file_metadata.get('size', 0))
    
    if file_size == 0:
        raise ValueError("File có dung lượng = 0. Không thể upload.")

    # Tạo stream object
    stream = DriveStream(file_id, file_size, creds)
    
    body = {
        'snippet': {
            'title': title,
            'description': description,
            'tags': tags,
            'categoryId': '22' # 22 = People & Blogs
        },
        'status': {
            'privacyStatus': privacy_status,
            'selfDeclaredMadeForKids': False
        }
    }
    
    # Chunk size là 8MB (8 * 1024 * 1024)
    chunk_size = 8 * 1024 * 1024
    
    media = MediaIoBaseUpload(
        stream, 
        mimetype=file_metadata.get('mimeType', 'video/mp4'), 
        chunksize=chunk_size, 
        resumable=True
    )
    
    request = youtube_service.videos().insert(
        part=','.join(body.keys()),
        body=body,
        media_body=media
    )
    
    response = None
    while response is None:
        try:
            status, response = request.next_chunk()
            if status:
                progress = int(status.progress() * 100)
                if progress_callback:
                    progress_callback(progress)
        except HttpError as e:
            stream.close()
            if e.resp.status in [500, 502, 503, 504]:
                # Google Server lỗi tạm thời, có thể retry nhưng trong app này ta chỉ raise lỗi.
                raise Exception(f"Lỗi phía máy chủ Google: {e}")
            else:
                raise Exception(f"Lỗi HTTP: {e}")
                
    stream.close()
    if progress_callback:
        progress_callback(100)
        
    return response.get('id')
