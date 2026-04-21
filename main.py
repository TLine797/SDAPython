import tkinter as tk
from tkinter import filedialog, ttk, messagebox
import json
import os
import time
import base64
import hmac
import hashlib
import struct

APP_TITLE = "Steam Guard Linux GUI"

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(SCRIPT_DIR, "config.json")
MAFOLDER = os.path.join(SCRIPT_DIR, "maFiles")


def ensure_environment():
    if not os.path.exists(MAFOLDER):
        os.makedirs(MAFOLDER)

    if not os.path.exists(CONFIG_PATH):
        with open(CONFIG_PATH, "w") as f:
            json.dump({"mafiles_path": ""}, f, indent=4)


def load_config():
    try:
        with open(CONFIG_PATH, "r") as f:
            return json.load(f)
    except:
        return {"mafiles_path": ""}


def save_config(cfg):
    with open(CONFIG_PATH, "w") as f:
        json.dump(cfg, f, indent=4)


def show_tutorial(root):
    win = tk.Toplevel(root)
    win.title("Welcome")
    win.geometry("500x300")

    text = (
        "Steam Guard Linux GUI\n\n"
        "1. Put .maFile files in the 'maFiles' folder next to this app\n"
        "2. Or click 'Change Folder' to select another location\n"
        "3. Select an account to view codes\n\n"
        "Codes refresh every 30 seconds"
    )

    tk.Label(win, text=text, justify="left", padx=20, pady=20).pack()
    tk.Button(win, text="Got it", command=win.destroy).pack(pady=10)


def generate_code(shared_secret):
    key = base64.b64decode(shared_secret)
    timestamp = int(time.time() // 30)

    msg = struct.pack(">Q", timestamp)
    hmac_hash = hmac.new(key, msg, hashlib.sha1).digest()

    offset = hmac_hash[-1] & 0x0F
    code_int = struct.unpack(">I", hmac_hash[offset:offset+4])[0] & 0x7FFFFFFF

    chars = "23456789BCDFGHJKMNPQRTVWXY"
    code = ""

    for _ in range(5):
        code += chars[code_int % len(chars)]
        code_int //= len(chars)

    return code


def seconds_left():
    return 30 - (int(time.time()) % 30)


class SteamGUI:
    def __init__(self, root):
        self.root = root
        self.root.title(APP_TITLE)
        self.root.geometry("650x450")

        ensure_environment()
        self.cfg = load_config()
        self.accounts = []

        left = ttk.Frame(root)
        left.pack(side="left", fill="y", padx=10, pady=10)

        ttk.Label(left, text="Accounts", font=("Arial", 12)).pack(pady=(0, 5))

        self.listbox = tk.Listbox(left, width=30, height=20)
        self.listbox.pack(fill="y", expand=True)
        self.listbox.bind("<<ListboxSelect>>", lambda e: self.update_code())

        btn_frame = ttk.Frame(left)
        btn_frame.pack(pady=10)

        ttk.Button(btn_frame, text="Change Folder", command=self.choose_folder).pack()

        right = ttk.Frame(root)
        right.pack(side="right", fill="both", expand=True, padx=10, pady=10)

        self.title_label = ttk.Label(right, text="No account selected", font=("Arial", 14))
        self.title_label.pack(pady=10)

        self.code_label = ttk.Label(right, text="------", font=("Courier", 32, "bold"))
        self.code_label.pack(pady=10)

        self.timer_label = ttk.Label(right, text="30s", font=("Arial", 14))
        self.timer_label.pack(pady=5)

        ttk.Button(right, text="Refresh", command=self.update_code).pack(pady=10)

        folder = self.cfg.get("mafiles_path")

        if not folder:
            show_tutorial(self.root)
            folder = MAFOLDER
            self.cfg["mafiles_path"] = folder
            save_config(self.cfg)

        if not os.path.exists(folder):
            os.makedirs(folder)

        self.load_accounts(folder)

        self.tick()

    def choose_folder(self):
        folder = filedialog.askdirectory()
        if not folder:
            return

        self.cfg["mafiles_path"] = folder
        save_config(self.cfg)
        self.load_accounts(folder)

    def load_accounts(self, folder):
        self.accounts.clear()
        self.listbox.delete(0, tk.END)

        for file in os.listdir(folder):
            if file.endswith(".maFile"):
                path = os.path.join(folder, file)

                try:
                    with open(path, "r") as f:
                        data = json.load(f)

                    secret = data.get("shared_secret")
                    name = data.get("account_name") or file

                    if secret:
                        self.accounts.append((name, secret))
                        self.listbox.insert(tk.END, name)

                except:
                    pass

    def update_code(self):
        sel = self.listbox.curselection()
        if not sel:
            return

        idx = sel[0]
        self.current_name, self.current_secret = self.accounts[idx]

        self.refresh_display()

    def refresh_display(self):
        if not hasattr(self, "current_secret"):
            return

        code = generate_code(self.current_secret)
        self.title_label.config(text=self.current_name)
        self.code_label.config(text=code)

    def tick(self):
        remaining = seconds_left()
        self.timer_label.config(text=f"{remaining}s remaining")

        if remaining == 30 or remaining == 0:
            self.refresh_display()

        self.root.after(1000, self.tick)


if __name__ == "__main__":
    root = tk.Tk()
    app = SteamGUI(root)
    root.mainloop()
