import customtkinter as ctk
from tkinter import messagebox
import requests, threading, os, time
from cryptography.fernet import Fernet

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

# ====== BẢO MẬT TOKEN ======
KEY_FILE = 'secret.key'
def load_key():
    if not os.path.exists(KEY_FILE):
        key = Fernet.generate_key()
        with open(KEY_FILE, 'wb') as f:
            f.write(key)
    return open(KEY_FILE, 'rb').read()

def encrypt(text): return Fernet(load_key()).encrypt(text.encode()).decode()
def decrypt(text): return Fernet(load_key()).decrypt(text.encode()).decode()

# ====== API GOLIKE ======
class GoLikeAPI:
    def __init__(self, auth, token):
        self.session = requests.Session()
        self.headers = {
            'Authorization': auth,
            't': token,
            'Content-Type': 'application/json;charset=utf-8',
            'User-Agent': 'Mozilla/5.0',
            'Referer': 'https://app.golike.net/account/manager/tiktok'
        }

    def get_accounts(self):
        r = self.session.get('https://gateway.golike.net/api/tiktok-account', headers=self.headers)
        return r.json()

    def get_job(self, account_id):
        params = {'account_id': account_id, 'data': 'null'}
        r = self.session.get('https://gateway.golike.net/api/advertising/publishers/tiktok/jobs', headers=self.headers, params=params)
        return r.json()

    def complete_job(self, ads_id, account_id):
        data = {'ads_id': ads_id, 'account_id': account_id, 'async': True, 'data': None}
        r = self.session.post('https://gateway.golike.net/api/advertising/publishers/tiktok/complete-jobs', headers=self.headers, json=data)
        return r.json()

# ====== GUI TOOL ======
class GoLikeApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("🌸 GoLike TikTok Pro Max Ultra 🌸")
        self.geometry("600x400")
        self.api = None
        self.account_list = []
        self.selected_account_id = None
        self.running = False
        self.total_money = 0
        self.delay = 5
        self.max_fail = 3
        self.fail_count = 0

        self.label = ctk.CTkLabel(self, text="GoLike TikTok Tool", font=("Arial", 24, "bold"))
        self.label.pack(pady=10)

        self.login_btn = ctk.CTkButton(self, text="🔐 Nhập Token", command=self.login)
        self.login_btn.pack(pady=5)

        self.select_btn = ctk.CTkButton(self, text="📂 Chọn Tài Khoản", command=self.select_account)
        self.select_btn.pack(pady=5)

        self.delay_slider = ctk.CTkSlider(self, from_=3, to=15, number_of_steps=12, command=self.set_delay)
        self.delay_slider.set(5)
        self.delay_slider.pack(pady=5)
        ctk.CTkLabel(self, text="⏱ Delay (giây)").pack()

        self.start_btn = ctk.CTkButton(self, text="▶️ Bắt đầu", command=self.start_bot)
        self.start_btn.pack(pady=5)

        self.stop_btn = ctk.CTkButton(self, text="⏹ Dừng", command=self.stop_bot)
        self.stop_btn.pack(pady=5)

        self.status = ctk.CTkLabel(self, text="Trạng thái: Chờ...", text_color="gray")
        self.status.pack(pady=10)

    def set_delay(self, val): self.delay = int(val)

    def login(self):
        auth = ctk.CTkInputDialog(text="Nhập Authorization").get_input()
        token = ctk.CTkInputDialog(text="Nhập Token").get_input()
        if auth and token:
            with open('auth.dat', 'w') as f: f.write(encrypt(auth))
            with open('token.dat', 'w') as f: f.write(encrypt(token))
            messagebox.showinfo("Thành công", "Đã lưu token!")

    def load_api(self):
        try:
            auth = decrypt(open('auth.dat').read())
            token = decrypt(open('token.dat').read())
            self.api = GoLikeAPI(auth, token)
        except:
            messagebox.showerror("Lỗi", "Không thể giải mã token!")

    def select_account(self):
        self.load_api()
        res = self.api.get_accounts()
        if res['status'] != 200:
            messagebox.showerror("Lỗi", "Token không hợp lệ!")
            return
        self.account_list = res['data']
        options = "\n".join([f"{i+1}. {acc['nickname']}" for i, acc in enumerate(self.account_list)])
        choice = ctk.CTkInputDialog(text=options + "\nNhập số tài khoản:").get_input()
        if choice and choice.isdigit():
            idx = int(choice) - 1
            if 0 <= idx < len(self.account_list):
                self.selected_account_id = self.account_list[idx]['id']
                self.status.configure(text=f"Đã chọn: {self.account_list[idx]['nickname']}", text_color="green")

    def start_bot(self):
        if not self.selected_account_id:
            messagebox.showwarning("Chưa chọn", "Hãy chọn tài khoản trước!")
            return
        self.running = True
        threading.Thread(target=self.run_bot).start()

    def stop_bot(self):
        self.running = False
        self.status.configure(text="Trạng thái: Đã dừng", text_color="red")

    def run_bot(self):
        self.status.configure(text="Đang chạy bot...", text_color="blue")
        while self.running:
            try:
                job = self.api.get_job(self.selected_account_id)
                if job['status'] == 200 and job['data']['type'] == 'follow':
                    link = job['data']['link']
                    ads_id = job['data']['id']
                    os.system(f'start {link}' if os.name == 'nt' else f'xdg-open {link}')
                    for i in range(self.delay, 0, -1):
                        self.status.configure(text=f"Chờ {i}s...")
                        time.sleep(1)
                    res = self.api.complete_job(ads_id, self.selected_account_id)
                    if res['status'] == 200:
                        money = res['data']['prices']
                        self.total_money += money
                        self.status.configure(text=f"✅ +{money} | Tổng: {self.total_money}", text_color="green")
                        self.fail_count = 0
                    else:
                        self.fail_count += 1
                        self.status.configure(text="❌ Không nhận được tiền", text_color="orange")
                else:
                    self.status.configure(text="⏳ Không có job phù hợp", text_color="gray")
                    time.sleep(5)
                if self.fail_count >= self.max_fail:
                    self.status.configure(text="⚠️ Đổi tài khoản do lỗi nhiều", text_color="red")
                    self.running = False
            except Exception as e:
                self.status.configure(text=f"Lỗi: {e}", text_color="red")
                time.sleep(5)

if __name__ == "__main__":
    app = GoLikeApp()
    app.mainloop()
