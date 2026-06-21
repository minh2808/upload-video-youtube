import threading
import customtkinter as ctk
from tkinter import messagebox
from src.auth import get_authenticated_services
from src.youtube_uploader import (
    extract_drive_id, 
    get_drive_file_metadata, 
    get_videos_in_folder, 
    upload_video_to_youtube,
    get_recently_uploaded_titles
)

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Google Drive to YouTube Uploader")
        self.geometry("700x600")
        
        self.drive_service = None
        self.youtube_service = None
        self.creds = None
        self.is_uploading = False

        self.setup_ui()
        # Xác thực khi mới bật app
        threading.Thread(target=self.authenticate_google, daemon=True).start()

    def setup_ui(self):
        # Tiêu đề
        self.title_lbl = ctk.CTkLabel(self, text="Auto Upload: Drive ➔ YouTube", font=ctk.CTkFont(size=20, weight="bold"))
        self.title_lbl.pack(pady=15)

        # Tabs
        self.tabview = ctk.CTkTabview(self, width=650, height=400)
        self.tabview.pack(padx=20, pady=10, fill="both", expand=True)

        self.tab_single = self.tabview.add("Upload 1 Video")
        self.tab_batch = self.tabview.add("Upload Thư Mục (Batch)")

        self.setup_single_tab()
        self.setup_batch_tab()

        # Log & Status
        self.status_lbl = ctk.CTkLabel(self, text="Đang chờ xác thực Google...", text_color="orange")
        self.status_lbl.pack(pady=(0, 5))

        self.progress_bar = ctk.CTkProgressBar(self, width=600)
        self.progress_bar.pack(pady=10)
        self.progress_bar.set(0)

    def setup_single_tab(self):
        # Link Drive
        ctk.CTkLabel(self.tab_single, text="Link Google Drive (File):").grid(row=0, column=0, padx=10, pady=10, sticky="w")
        self.single_link_entry = ctk.CTkEntry(self.tab_single, width=400)
        self.single_link_entry.grid(row=0, column=1, padx=10, pady=10)

        # Title
        ctk.CTkLabel(self.tab_single, text="Tiêu đề (Title):").grid(row=1, column=0, padx=10, pady=10, sticky="w")
        self.single_title_entry = ctk.CTkEntry(self.tab_single, width=400)
        self.single_title_entry.grid(row=1, column=1, padx=10, pady=10)

        # Description
        ctk.CTkLabel(self.tab_single, text="Mô tả (Description):").grid(row=2, column=0, padx=10, pady=10, sticky="nw")
        self.single_desc_box = ctk.CTkTextbox(self.tab_single, width=400, height=100)
        self.single_desc_box.grid(row=2, column=1, padx=10, pady=10)

        # Tags
        ctk.CTkLabel(self.tab_single, text="Tags (cách nhau bởi dấu phẩy):").grid(row=3, column=0, padx=10, pady=10, sticky="w")
        self.single_tags_entry = ctk.CTkEntry(self.tab_single, width=400)
        self.single_tags_entry.grid(row=3, column=1, padx=10, pady=10)

        # Privacy
        ctk.CTkLabel(self.tab_single, text="Chế độ bảo mật:").grid(row=4, column=0, padx=10, pady=10, sticky="w")
        self.single_privacy_var = ctk.StringVar(value="private")
        self.single_privacy_menu = ctk.CTkOptionMenu(self.tab_single, values=["public", "private", "unlisted"], variable=self.single_privacy_var)
        self.single_privacy_menu.grid(row=4, column=1, padx=10, pady=10, sticky="w")

        # Upload Button
        self.single_btn = ctk.CTkButton(self.tab_single, text="Bắt đầu Upload", command=self.start_single_upload)
        self.single_btn.grid(row=5, column=0, columnspan=2, pady=20)

    def setup_batch_tab(self):
        # Link Folder
        ctk.CTkLabel(self.tab_batch, text="Link Google Drive (Folder):").grid(row=0, column=0, padx=10, pady=10, sticky="w")
        self.batch_link_entry = ctk.CTkEntry(self.tab_batch, width=400)
        self.batch_link_entry.grid(row=0, column=1, padx=10, pady=10)

        # Privacy
        ctk.CTkLabel(self.tab_batch, text="Chế độ bảo mật (Áp dụng chung):").grid(row=1, column=0, padx=10, pady=10, sticky="w")
        self.batch_privacy_var = ctk.StringVar(value="private")
        self.batch_privacy_menu = ctk.CTkOptionMenu(self.tab_batch, values=["public", "private", "unlisted"], variable=self.batch_privacy_var)
        self.batch_privacy_menu.grid(row=1, column=1, padx=10, pady=10, sticky="w")

        # Status textbox for batch log
        self.batch_log_box = ctk.CTkTextbox(self.tab_batch, width=600, height=180, state="disabled")
        self.batch_log_box.grid(row=2, column=0, columnspan=2, padx=10, pady=10)

        # Upload Button
        self.batch_btn = ctk.CTkButton(self.tab_batch, text="Bắt đầu Upload Hàng Loạt", command=self.start_batch_upload)
        self.batch_btn.grid(row=3, column=0, columnspan=2, pady=10)

    def append_batch_log(self, text):
        self.after(0, self._append_batch_log, text)
        
    def _append_batch_log(self, text):
        self.batch_log_box.configure(state="normal")
        self.batch_log_box.insert("end", text + "\n")
        self.batch_log_box.see("end")
        self.batch_log_box.configure(state="disabled")

    def update_status(self, text, color="white"):
        self.after(0, self._update_status, text, color)
        
    def _update_status(self, text, color):
        self.status_lbl.configure(text=text, text_color=color)

    def update_progress(self, percent):
        self.after(0, self._update_progress, percent)
        
    def _update_progress(self, percent):
        self.progress_bar.set(percent / 100)

    def authenticate_google(self):
        try:
            self.drive_service, self.youtube_service, self.creds = get_authenticated_services()
            self.update_status("Xác thực Google thành công. Sẵn sàng!", "green")
        except Exception as e:
            self.update_status(f"Lỗi xác thực: {str(e)}", "red")
            messagebox.showerror("Lỗi xác thực", str(e))

    def check_ready(self):
        if self.is_uploading:
            messagebox.showwarning("Đang xử lý", "Một tiến trình upload đang diễn ra.")
            return False
        if not self.drive_service or not self.youtube_service:
            messagebox.showerror("Lỗi", "Chưa xác thực Google. Vui lòng kiểm tra lại file client_secrets.json.")
            return False
        return True

    def start_single_upload(self):
        if not self.check_ready(): return
        
        link = self.single_link_entry.get().strip()
        title = self.single_title_entry.get().strip()
        desc = self.single_desc_box.get("1.0", "end-1c").strip()
        tags_raw = self.single_tags_entry.get().strip()
        privacy = self.single_privacy_var.get()
        tags = [t.strip() for t in tags_raw.split(",")] if tags_raw else []

        if not link or not title:
            messagebox.showwarning("Thiếu thông tin", "Vui lòng nhập Link Drive và Tiêu đề.")
            return

        file_id = extract_drive_id(link)
        if not file_id:
            messagebox.showerror("Lỗi Link", "Link Google Drive không hợp lệ.")
            return

        self.is_uploading = True
        self.single_btn.configure(state="disabled")
        self.update_progress(0)
        
        def run():
            try:
                self.update_status("Đang lấy thông tin file từ Drive...", "yellow")
                meta = get_drive_file_metadata(self.drive_service, file_id)
                self.update_status(f"Bắt đầu upload: {meta.get('name')}", "yellow")
                
                vid_id = upload_video_to_youtube(
                    self.drive_service, self.youtube_service, self.creds,
                    meta, title, desc, tags, privacy,
                    progress_callback=self.update_progress
                )
                self.update_status(f"Hoàn tất! YouTube Video ID: {vid_id}", "green")
                self.after(0, lambda: messagebox.showinfo("Thành công", f"Đã upload xong video!\nVideo ID: {vid_id}"))
            except Exception as e:
                self.update_status("Lỗi trong quá trình upload.", "red")
                self.after(0, lambda e=e: messagebox.showerror("Lỗi", str(e)))
            finally:
                self.is_uploading = False
                self.after(0, lambda: self.single_btn.configure(state="normal"))
                
        threading.Thread(target=run, daemon=True).start()

    def start_batch_upload(self):
        if not self.check_ready(): return
        
        link = self.batch_link_entry.get().strip()
        privacy = self.batch_privacy_var.get()

        if not link:
            messagebox.showwarning("Thiếu thông tin", "Vui lòng nhập Link Thư mục Drive.")
            return

        folder_id = extract_drive_id(link)
        if not folder_id:
            messagebox.showerror("Lỗi Link", "Link Thư mục Google Drive không hợp lệ.")
            return

        self.is_uploading = True
        self.batch_btn.configure(state="disabled")
        self.update_progress(0)
        self.batch_log_box.configure(state="normal")
        self.batch_log_box.delete("1.0", "end")
        self.batch_log_box.configure(state="disabled")

        def run():
            try:
                self.update_status("Đang tìm video trong thư mục...", "yellow")
                self.append_batch_log("🔍 Đang quét thư mục Drive...")
                videos = get_videos_in_folder(self.drive_service, folder_id)
                
                if not videos:
                    self.append_batch_log("❌ Không tìm thấy video nào trong thư mục.")
                    self.update_status("Không tìm thấy video.", "red")
                    return
                
                self.append_batch_log(f"✅ Tìm thấy {len(videos)} video. Bắt đầu xử lý...")
                
                self.update_status("Đang kiểm tra lịch sử YouTube để tránh trùng lặp...", "yellow")
                self.append_batch_log("🔍 Đang kiểm tra lịch sử YouTube (Bỏ qua video đã upload)...")
                uploaded_titles = get_recently_uploaded_titles(self.youtube_service)
                
                for index, meta in enumerate(videos, 1):
                    title = meta.get('name', f"Video {index}")
                    
                    if title in uploaded_titles:
                        self.append_batch_log(f"[{index}/{len(videos)}] Đã có trên kênh: {title} ➔ BỎ QUA")
                        continue
                        
                    self.append_batch_log(f"[{index}/{len(videos)}] Đang upload: {title}...")
                    self.update_status(f"Đang upload {index}/{len(videos)}...", "yellow")
                    self.update_progress(0)
                    
                    try:
                        vid_id = upload_video_to_youtube(
                            self.drive_service, self.youtube_service, self.creds,
                            meta, title, "", [], privacy,
                            progress_callback=self.update_progress
                        )
                        self.append_batch_log(f"   ➜ Hoàn tất! Video ID: {vid_id}")
                    except Exception as vid_err:
                        import traceback
                        err_str = traceback.format_exc()
                        with open("error_debug.txt", "a", encoding="utf-8") as f:
                            f.write(f"\n--- ERROR ON {title} ---\n{err_str}\n")
                        self.append_batch_log(f"   ❌ LỖI (Bỏ qua video này): {str(vid_err)}")
                        continue
                        
                self.update_status("Hoàn thành quá trình upload hàng loạt!", "green")
                self.after(0, lambda: messagebox.showinfo("Thành công", f"Đã upload thành công {len(videos)} video!"))
            except Exception as e:
                self.append_batch_log(f"❌ LỖI: {str(e)}")
                self.update_status("Đã xảy ra lỗi trong quá trình upload hàng loạt.", "red")
                self.after(0, lambda e=e: messagebox.showerror("Lỗi", str(e)))
            finally:
                self.is_uploading = False
                self.after(0, lambda: self.batch_btn.configure(state="normal"))

        threading.Thread(target=run, daemon=True).start()

if __name__ == "__main__":
    app = App()
    app.mainloop()
