import os
import sys
import json
import base64
import hashlib
import shutil
import string
import ctypes
import tkinter as tk
from tkinter import messagebox, simpledialog

# Works both as a .py script and as a packaged .exe
if getattr(sys, "frozen", False):
    BASE_DIR = os.path.dirname(sys.executable)
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

QUARANTINE_DIR = os.path.join(BASE_DIR, "_Quarantine")
CONFIG_FILE = os.path.join(BASE_DIR, "config.dat")
TEACHERS_FILE = os.path.join(BASE_DIR, "teachers.txt")
DEVELOPER_PASS = "oriwo123"

ALLOWED_EXTS = {
    ".docx", ".doc", ".odt", ".txt",   # Word / Documents
    ".xlsx", ".xls", ".ods", ".csv",   # Excel / Spreadsheets
    ".pub", ".pptx", ".ppt", ".odp",   # Publisher / Presentations
    ".pdf"
}

SAFE_NAMES = {
    "portable_suite.py",
    "USBWhitelistGuard.exe",
    "config.dat",
    "teachers.txt",
    "_Quarantine",
    "System Volume Information",
}

DRIVE_REMOVABLE = 2

# Modern Dark Theme Palette
BG = "#0f172a"          # Deep slate background
CARD = "#1e293b"        # Card / surface color
TEXT = "#f8fafc"        # Primary text
MUTED = "#94a3b8"       # Secondary text
GREEN = "#10b981"       # Emerald (Admin Unlocked)
RED = "#ef4444"         # Rose/Red (Locked / Danger)
AMBER = "#f59e0b"       # Warning / Quarantine

os.makedirs(QUARANTINE_DIR, exist_ok=True)


def get_removable_drives() -> set:
    drives = set()
    if os.name != "nt":
        return drives
    bitmask = ctypes.windll.kernel32.GetLogicalDrives()
    for letter in string.ascii_uppercase:
        if bitmask & 1:
            path = f"{letter}:\\"
            if ctypes.windll.kernel32.GetDriveTypeW(path) == DRIVE_REMOVABLE:
                drives.add(path)
        bitmask >>= 1
    return drives


def hash_password(password: str, salt: bytes) -> str:
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 390000)
    return base64.b64encode(dk).decode()


class USBGuardApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("USB Whitelist Guard")
        self.root.geometry("680x500")
        self.root.minsize(640, 460)
        self.root.configure(bg=BG)
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)

        self.admin_unlocked = False
        self.guard_active = True
        self.known_drives = get_removable_drives()

        if not os.path.exists(CONFIG_FILE):
            self.setup_admin_password()
        else:
            self.build_ui()
            self.run_watchdog()

    def make_btn(self, parent, text, cmd, bg_color=CARD, fg_color=TEXT):
        return tk.Button(
            parent,
            text=text,
            command=cmd,
            bg=bg_color,
            fg=fg_color,
            activebackground="#334155",
            activeforeground="white",
            font=("Segoe UI", 9, "bold"),
            relief="flat",
            bd=0,
            pady=10,
            cursor="hand2",
        )

    def setup_admin_password(self):
        pw = simpledialog.askstring(
            "First-Time Setup",
            "Create an Administrator Password for USB Whitelist Guard:",
            show="*",
            parent=self.root,
        )
        if not pw:
            self.root.destroy()
            return

        salt = os.urandom(16)
        config = {
            "salt": base64.b64encode(salt).decode(),
            "hash": hash_password(pw, salt),
        }
        with open(CONFIG_FILE, "w") as f:
            json.dump(config, f)

        messagebox.showinfo("Ready", "Admin password saved. USB Whitelist Guard is active!")
        self.build_ui()
        self.run_watchdog()

    def verify_admin(self) -> bool:
        if self.admin_unlocked:
            return True

        with open(CONFIG_FILE, "r") as f:
            config = json.load(f)

        salt = base64.b64decode(config["salt"])
        pw = simpledialog.askstring(
            "Admin Required",
            "Enter Administrator Password:",
            show="*",
            parent=self.root,
        )
        if not pw or hash_password(pw, salt) != config["hash"]:
            messagebox.showerror("Access Denied", "Incorrect Administrator Password.")
            return False

        self.admin_unlocked = True
        self.update_status()
        return True

    def lock_admin(self):
        self.admin_unlocked = False
        self.update_status()
        messagebox.showinfo("Locked", "Admin mode locked. Guard is protecting the system.")

    def on_closing(self):
        if self.verify_admin():
            self.root.destroy()
        else:
            self.log("[ALERT] Unauthorized attempt to close the Guard was blocked.")

    def build_ui(self):
        # Top Header Bar
        header = tk.Frame(self.root, bg=CARD, pady=14, padx=20)
        header.pack(fill=tk.X)

        title_frame = tk.Frame(header, bg=CARD)
        title_frame.pack(side=tk.LEFT)
        tk.Label(
            title_frame,
            text="🛡  USB Whitelist Guard",
            font=("Segoe UI", 15, "bold"),
            fg=TEXT,
            bg=CARD,
        ).pack(anchor="w")
        tk.Label(
            title_frame,
            text="Productivity Protection & Flash Drive Monitor",
            font=("Segoe UI", 9),
            fg=MUTED,
            bg=CARD,
        ).pack(anchor="w")

        self.status_badge = tk.Label(
            header,
            text="PROTECTED",
            font=("Segoe UI", 9, "bold"),
            fg="white",
            bg=RED,
            padx=14,
            pady=6,
        )
        self.status_badge.pack(side=tk.RIGHT)

        # Activity Log Card
        log_card = tk.Frame(self.root, bg=CARD, padx=14, pady=12)
        log_card.pack(fill=tk.BOTH, expand=True, padx=20, pady=(16, 12))

        tk.Label(
            log_card,
            text="Live Activity & Security Log",
            font=("Segoe UI", 10, "bold"),
            fg=TEXT,
            bg=CARD,
        ).pack(anchor="w", pady=(0, 6))

        self.log_box = tk.Listbox(
            log_card,
            bg="#0b1120",
            fg="#cbd5e1",
            selectbackground="#3b82f6",
            font=("Consolas", 9),
            relief="flat",
            bd=0,
            highlightthickness=0,
        )
        self.log_box.pack(fill=tk.BOTH, expand=True)

        # Clean 5-Button Control Bar
        controls = tk.Frame(self.root, bg=BG)
        controls.pack(fill=tk.X, padx=20, pady=(0, 20))

        self.make_btn(controls, "Unlock Admin", self.verify_admin, bg_color=GREEN).grid(row=0, column=0, padx=5, pady=5, sticky="ew")
        self.make_btn(controls, "Lock Admin", self.lock_admin, bg_color="#334155").grid(row=0, column=1, padx=5, pady=5, sticky="ew")
        self.make_btn(controls, "Toggle Guard", self.toggle_guard, bg_color="#334155").grid(row=0, column=2, padx=5, pady=5, sticky="ew")

        self.make_btn(controls, "View Quarantine", self.view_quarantine, bg_color=AMBER, fg_color="#0f172a").grid(row=1, column=0, padx=5, pady=5, sticky="ew")
        self.make_btn(controls, "Delete Quarantined", self.clear_quarantine, bg_color=RED).grid(row=1, column=1, columnspan=2, padx=5, pady=5, sticky="ew")

        for i in range(3):
            controls.columnconfigure(i, weight=1)

        self.update_status()
        self.log("[SYSTEM] USB Whitelist Guard started. Monitoring USB ports...")

    def update_status(self):
        if self.admin_unlocked:
            mode = "ADMIN UNLOCKED"
            color = GREEN
        else:
            mode = "PROTECTED"
            color = RED
        guard = "ON" if self.guard_active else "PAUSED"
        self.status_badge.config(text=f"{mode}  •  GUARD {guard}", bg=color)

    def log(self, message: str):
        self.log_box.insert(tk.END, message)
        self.log_box.see(tk.END)

    def toggle_guard(self):
        if not self.verify_admin():
            return
        self.guard_active = not self.guard_active
        self.update_status()
        self.log(f"[ADMIN] Whitelist Guard set to {'ON' if self.guard_active else 'PAUSED'}.")

    def get_teachers_list(self) -> str:
        if os.path.exists(TEACHERS_FILE):
            with open(TEACHERS_FILE, "r", encoding="utf-8") as f:
                content = f.read().strip()
                if content:
                    return content
        return "No teachers listed yet. Please contact the system administrator."

    def handle_usb_inserted(self, drive_path: str):
        """Shows a custom dialog: Admin, Student, or I don't know the password."""
        self.root.lift()
        dialog = tk.Toplevel(self.root)
        dialog.title("USB Drive Detected")
        dialog.geometry("420x250")
        dialog.configure(bg=BG)
        dialog.attributes("-topmost", True)
        dialog.grab_set()
        dialog.resizable(False, False)

        tk.Label(
            dialog,
            text=f"USB Drive Detected: {drive_path}",
            font=("Segoe UI", 12, "bold"),
            fg=TEXT,
            bg=BG,
        ).pack(pady=(20, 6))

        tk.Label(
            dialog,
            text="Please select your role to continue:",
            font=("Segoe UI", 10),
            fg=MUTED,
            bg=BG,
        ).pack(pady=(0, 16))

        def choose_admin():
            dialog.destroy()
            if self.verify_admin():
                self.log(f"[ADMIN] USB access granted: {drive_path}")
                messagebox.showinfo("Admin Verified", f"Full access allowed on {drive_path}.")
            else:
                self.log(f"[ALERT] Failed Admin login for {drive_path}. Scanning as Student...")
                self.scan_usb_drive(drive_path)

        def choose_student():
            dialog.destroy()
            self.log(f"[STUDENT] Scanning USB drive for unwanted files: {drive_path}")
            self.scan_usb_drive(drive_path)

        def choose_forgot():
            dialog.destroy()
            is_admin = messagebox.askyesno(
                "Password Help",
                "Are you an Admin?",
                parent=self.root,
            )
            if is_admin:
                dev_pw = simpledialog.askstring(
                    "Developer Verification",
                    "Enter the password provided by the developer:",
                    show="*",
                    parent=self.root,
                )
                if dev_pw == DEVELOPER_PASS:
                    self.admin_unlocked = True
                    self.update_status()
                    self.log(f"[ADMIN-DEV] Developer override granted for {drive_path}.")
                    messagebox.showinfo("Verified", f"Developer password accepted. Access granted to {drive_path}.")
                else:
                    self.log(f"[ALERT] Failed developer password attempt for {drive_path}.")
                    messagebox.showerror("Access Denied", "Incorrect developer password. Scanning drive as Student.")
                    self.scan_usb_drive(drive_path)
            else:
                teachers = self.get_teachers_list()
                messagebox.showinfo(
                    "Consult a Teacher",
                    f"Please consult one of the listed teachers for help:\n\n{teachers}",
                    parent=self.root,
                )
                self.log(f"[STUDENT] Prompted to consult teachers for {drive_path}.")
                self.scan_usb_drive(drive_path)

        btn_frame = tk.Frame(dialog, bg=BG)
        btn_frame.pack(fill=tk.X, padx=30)

        self.make_btn(btn_frame, "I am an Admin", choose_admin, bg_color=GREEN).pack(fill=tk.X, pady=4)
        self.make_btn(btn_frame, "I am a Student (Scan USB)", choose_student, bg_color=AMBER, fg_color="#0f172a").pack(fill=tk.X, pady=4)
        self.make_btn(btn_frame, "I don't know the password", choose_forgot, bg_color="#334155").pack(fill=tk.X, pady=4)

    def scan_usb_drive(self, drive_path: str):
        blocked_count = 0
        for root_dir, dirs, files in os.walk(drive_path):
            dirs[:] = [d for d in dirs if d not in SAFE_NAMES]
            for name in files:
                if name in SAFE_NAMES:
                    continue
                ext = os.path.splitext(name)[1].lower()
                if ext not in ALLOWED_EXTS:
                    src = os.path.join(root_dir, name)
                    dest = os.path.join(QUARANTINE_DIR, name)
                    if os.path.exists(dest):
                        base, e = os.path.splitext(name)
                        dest = os.path.join(QUARANTINE_DIR, f"{base}_dup{e}")
                    try:
                        shutil.move(src, dest)
                        self.log(f"[BLOCKED] Student USB scan moved: {name}")
                        blocked_count += 1
                    except Exception as err:
                        self.log(f"[ERROR] Could not move {name}: {err}")

        if blocked_count == 0:
            messagebox.showinfo("Scan Complete", f"Clean! No unwanted files found on {drive_path}.")
        else:
            messagebox.showwarning(
                "Scan Complete",
                f"{blocked_count} unwanted file(s) were blocked and moved to _Quarantine.",
            )

    def run_watchdog(self):
        current_drives = get_removable_drives()
        new_drives = current_drives - self.known_drives
        self.known_drives = current_drives

        for drive in new_drives:
            self.log(f"[USB] New drive detected: {drive}")
            self.handle_usb_inserted(drive)

        if self.guard_active and not self.admin_unlocked:
            for item in os.listdir(BASE_DIR):
                if item in SAFE_NAMES:
                    continue
                full_path = os.path.join(BASE_DIR, item)
                if os.path.isfile(full_path):
                    ext = os.path.splitext(item)[1].lower()
                    if ext not in ALLOWED_EXTS:
                        dest = os.path.join(QUARANTINE_DIR, item)
                        try:
                            shutil.move(full_path, dest)
                            self.log(f"[BLOCKED] Moved unwanted file to _Quarantine: {item}")
                        except Exception as e:
                            self.log(f"[ERROR] Could not move {item}: {e}")

        self.root.after(2000, self.run_watchdog)

    def view_quarantine(self):
        items = os.listdir(QUARANTINE_DIR)
        if not items:
            messagebox.showinfo("Quarantine", "No blocked files in _Quarantine.")
        else:
            messagebox.showwarning("Blocked Files", "\n".join(items))

    def clear_quarantine(self):
        if not self.verify_admin():
            return

        items = os.listdir(QUARANTINE_DIR)
        if not items:
            messagebox.showinfo("Quarantine", "Quarantine is already empty.")
            return

        for item in items:
            os.remove(os.path.join(QUARANTINE_DIR, item))
        self.log("[ADMIN] Permanently deleted all quarantined files.")
        messagebox.showinfo("Cleaned", "All blocked files deleted from _Quarantine.")


def verify_uninstall_password():
    """Called silently by the Inno Setup uninstaller before deleting the app."""
    root = tk.Tk()
    root.withdraw()
    if not os.path.exists(CONFIG_FILE):
        root.destroy()
        sys.exit(0)

    with open(CONFIG_FILE, "r") as f:
        config = json.load(f)

    salt = base64.b64decode(config["salt"])
    pw = simpledialog.askstring(
        "Uninstall Protected",
        "Enter Administrator Password to uninstall USB Whitelist Guard:",
        show="*",
        parent=root,
    )
    if pw and hash_password(pw, salt) == config["hash"]:
        root.destroy()
        sys.exit(0)
    else:
        messagebox.showerror("Access Denied", "Incorrect password. Uninstall cancelled.")
        root.destroy()
        sys.exit(1)


if __name__ == "__main__":
    if "--verify-uninstall" in sys.argv:
        verify_uninstall_password()
    else:
        root = tk.Tk()
        app = USBGuardApp(root)
        root.mainloop()