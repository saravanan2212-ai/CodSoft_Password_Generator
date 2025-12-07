"""
All-in-one Password Generator GUI
Features:
- Secure password generation (secrets module)
- Options: length, uppercase, numbers, symbols, count
- Show/Hide password toggle
- Copy password to clipboard
- Save passwords to file
- Generate and display QR code for a selected password
- Optional colorful terminal preview (colorama)
"""

import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import secrets
import string
import os
import sys

# Optional imports (graceful fallback)
try:
    import qrcode
    from PIL import Image, ImageTk
    QR_AVAILABLE = True
except Exception:
    QR_AVAILABLE = False

try:
    import pyperclip
    PYPERCLIP_AVAILABLE = True
except Exception:
    PYPERCLIP_AVAILABLE = False

try:
    from colorama import Fore, Style, init as colorama_init
    colorama_init(autoreset=True)
    COLORAMA_AVAILABLE = True
except Exception:
    COLORAMA_AVAILABLE = False

# --------------------------
# Password generation logic
# --------------------------
def generate_password(length:int, use_upper:bool, use_numbers:bool, use_symbols:bool) -> str:
    pool = string.ascii_lowercase
    if use_upper:
        pool += string.ascii_uppercase
    if use_numbers:
        pool += string.digits
    if use_symbols:
        pool += string.punctuation

    if not pool:
        raise ValueError("At least one character set must be selected.")

    # Use secrets for cryptographically secure generation
    return ''.join(secrets.choice(pool) for _ in range(length))

def evaluate_strength(pw: str) -> str:
    score = 0
    if any(c.islower() for c in pw): score += 1
    if any(c.isupper() for c in pw): score += 1
    if any(c.isdigit() for c in pw): score += 1
    if any(c in string.punctuation for c in pw): score += 1
    if len(pw) >= 12 and score >= 3:
        return "Strong"
    if len(pw) >= 8 and score >= 2:
        return "Medium"
    return "Weak"

# --------------------------
# GUI
# --------------------------
class PasswordGeneratorApp:
    def __init__(self, root):
        self.root = root
        self.root.title("🔐 Perfect Password Generator")
        # make window a reasonable size and center it
        w, h = 700, 520
        ws = root.winfo_screenwidth(); hs = root.winfo_screenheight()
        x = (ws - w)//2; y = (hs - h)//2
        root.geometry(f"{w}x{h}+{x}+{y}")
        root.minsize(640, 480)

        self.setup_styles()
        self.create_widgets()

    def setup_styles(self):
        style = ttk.Style(self.root)
        # Try to use a nicer theme when available
        try:
            style.theme_use('clam')
        except Exception:
            pass
        style.configure("TButton", font=("Segoe UI", 10, "bold"))
        style.configure("TLabel", font=("Segoe UI", 10))
        style.configure("Header.TLabel", font=("Segoe UI", 14, "bold"))

    def create_widgets(self):
        top = ttk.Frame(self.root, padding=12)
        top.pack(fill="x")

        ttk.Label(top, text="Perfect Password Generator", style="Header.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(top, text="Generate strong random passwords with options", foreground="#555555").grid(row=1, column=0, sticky="w", pady=(2,8))

        # Options frame
        opts = ttk.LabelFrame(self.root, text="Options", padding=(12,10))
        opts.pack(fill="x", padx=12, pady=6)

        ttk.Label(opts, text="Length:").grid(row=0, column=0, sticky="w")
        self.length_var = tk.IntVar(value=12)
        self.spin_length = ttk.Spinbox(opts, from_=4, to=128, textvariable=self.length_var, width=6)
        self.spin_length.grid(row=0, column=1, sticky="w", padx=(4,12))

        self.upper_var = tk.BooleanVar(value=True)
        self.num_var = tk.BooleanVar(value=True)
        self.sym_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(opts, text="Include Uppercase", variable=self.upper_var).grid(row=0, column=2, sticky="w", padx=6)
        ttk.Checkbutton(opts, text="Include Numbers", variable=self.num_var).grid(row=0, column=3, sticky="w", padx=6)
        ttk.Checkbutton(opts, text="Include Symbols", variable=self.sym_var).grid(row=0, column=4, sticky="w", padx=6)

        ttk.Label(opts, text="How many passwords to generate:").grid(row=1, column=0, pady=(8,0), sticky="w")
        self.count_var = tk.IntVar(value=1)
        self.spin_count = ttk.Spinbox(opts, from_=1, to=20, textvariable=self.count_var, width=6)
        self.spin_count.grid(row=1, column=1, sticky="w", padx=(4,12), pady=(8,0))

        # Buttons frame
        btn_frame = ttk.Frame(self.root, padding=(12,6))
        btn_frame.pack(fill="x", padx=12)

        self.btn_generate = ttk.Button(btn_frame, text="Generate", command=self.on_generate)
        self.btn_generate.grid(row=0, column=0, padx=4)
        self.btn_copy_all = ttk.Button(btn_frame, text="Copy All", command=self.copy_all)
        self.btn_copy_all.grid(row=0, column=1, padx=4)
        self.btn_save = ttk.Button(btn_frame, text="Save to File", command=self.save_to_file)
        self.btn_save.grid(row=0, column=2, padx=4)
        self.btn_qr = ttk.Button(btn_frame, text="Generate QR for Selected", command=self.on_qr)
        self.btn_qr.grid(row=0, column=3, padx=4)
        self.btn_clear = ttk.Button(btn_frame, text="Clear", command=self.clear_results)
        self.btn_clear.grid(row=0, column=4, padx=4)

        # Terminal preview option
        self.terminal_preview_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(btn_frame, text="Show colorful terminal preview", variable=self.terminal_preview_var).grid(row=0, column=5, padx=8)

        # Results frame: left listbox, right details
        res_frame = ttk.Frame(self.root, padding=(12,8))
        res_frame.pack(fill="both", expand=True, padx=12, pady=(2,12))

        # List of generated passwords
        left = ttk.LabelFrame(res_frame, text="Generated Passwords", padding=(8,8))
        left.pack(side="left", fill="both", expand=True, padx=(0,8))

        self.lb = tk.Listbox(left, font=("Consolas", 12), selectmode="browse")
        self.lb.pack(fill="both", expand=True, padx=4, pady=4)
        self.lb.bind("<<ListboxSelect>>", self.on_select)

        # Right details frame
        right = ttk.LabelFrame(res_frame, text="Details / Controls", padding=(8,8), width=280)
        right.pack(side="right", fill="y")

        ttk.Label(right, text="Selected password:").pack(anchor="w")
        self.entry_pw = ttk.Entry(right, font=("Consolas", 13), width=30)
        self.entry_pw.pack(pady=(4,6))

        # show/hide toggle
        self.show_var = tk.BooleanVar(value=True)
        self.show_btn = ttk.Checkbutton(right, text="Show password (toggle)", variable=self.show_var, command=self.on_toggle_show)
        self.show_btn.pack(anchor="w")

        # Strength label
        self.str_label = ttk.Label(right, text="Strength: -")
        self.str_label.pack(anchor="w", pady=(8,4))

        # Buttons under details
        ctrl_frame = ttk.Frame(right)
        ctrl_frame.pack(pady=(10,0), fill="x")
        ttk.Button(ctrl_frame, text="Copy (clipboard)", command=self.copy_selected).grid(row=0, column=0, padx=4, pady=2)
        ttk.Button(ctrl_frame, text="Save Selected", command=self.save_selected).grid(row=0, column=1, padx=4, pady=2)
        ttk.Button(ctrl_frame, text="QR (popup)", command=self.on_qr).grid(row=1, column=0, padx=4, pady=6)
        ttk.Button(ctrl_frame, text="Remove Selected", command=self.remove_selected).grid(row=1, column=1, padx=4, pady=6)

        # Status bar
        self.status = ttk.Label(self.root, text="Ready", anchor="w")
        self.status.pack(side="bottom", fill="x")

        # internal state
        self.generated = []  # store generated passwords

        # initialize show/hide visual
        self.on_toggle_show()

    # ---------- core actions ----------
    def on_generate(self):
        try:
            length = int(self.length_var.get())
            if length < 4:
                messagebox.showwarning("Length too short", "Choose length >= 4 (recommended >= 8).")
                return
            count = int(self.count_var.get())
            if count < 1 or count > 50:
                messagebox.showwarning("Count out of range", "Choose 1-50 passwords.")
                return
        except Exception:
            messagebox.showerror("Invalid input", "Please enter valid numeric values.")
            return

        use_upper = self.upper_var.get()
        use_numbers = self.num_var.get()
        use_symbols = self.sym_var.get()

        if not (use_upper or use_numbers or use_symbols or True):
            # this branch won't happen because lowercase is always included, but kept for completeness
            messagebox.showerror("Options", "Select at least one character category.")
            return

        self.generated.clear()
        self.lb.delete(0, tk.END)

        for i in range(count):
            try:
                pw = generate_password(length, use_upper, use_numbers, use_symbols)
            except Exception as e:
                messagebox.showerror("Error", str(e))
                return
            self.generated.append(pw)
            self.lb.insert(tk.END, f"{i+1}. {pw}")

            # optionally print to terminal with colors
            if self.terminal_preview_var.get():
                self.print_color_terminal(i+1, pw)

        self.status.config(text=f"Generated {len(self.generated)} password(s).")
        if self.generated:
            self.lb.selection_set(0)
            self.on_select()

    def on_select(self, event=None):
        sel = self.lb.curselection()
        if not sel:
            self.entry_pw.delete(0, tk.END)
            self.str_label.config(text="Strength: -")
            return
        idx = sel[0]
        pw = self.generated[idx]
        self.entry_pw.delete(0, tk.END)
        self.entry_pw.insert(0, pw if self.show_var.get() else "*" * len(pw))
        self.str_label.config(text=f"Strength: {evaluate_strength(pw)}")

    def on_toggle_show(self):
        # toggles whether entry shows actual password or masked
        sel = self.lb.curselection()
        if sel:
            idx = sel[0]
            pw = self.generated[idx]
            self.entry_pw.delete(0, tk.END)
            if self.show_var.get():
                self.entry_pw.insert(0, pw)
            else:
                self.entry_pw.insert(0, "*" * len(pw))
        # configure entry to show/hide characters visually (readonly then replaced)
        # we keep entry readable for copy; mask done by replacing chars

    def copy_selected(self):
        sel = self.lb.curselection()
        if not sel:
            messagebox.showinfo("Copy", "Select a password first.")
            return
        pw = self.generated[sel[0]]
        try:
            # prefer pyperclip if available
            if PYPERCLIP_AVAILABLE:
                pyperclip.copy(pw)
            else:
                # fallback to tkinter clipboard
                self.root.clipboard_clear()
                self.root.clipboard_append(pw)
            messagebox.showinfo("Copied", "Password copied to clipboard.")
        except Exception as e:
            messagebox.showwarning("Clipboard failed", f"Could not copy: {e}")

    def copy_all(self):
        if not self.generated:
            messagebox.showinfo("Copy All", "No generated passwords.")
            return
        text = "\n".join(self.generated)
        try:
            if PYPERCLIP_AVAILABLE:
                pyperclip.copy(text)
            else:
                self.root.clipboard_clear()
                self.root.clipboard_append(text)
            messagebox.showinfo("Copied", "All passwords copied to clipboard.")
        except Exception as e:
            messagebox.showwarning("Clipboard failed", f"Could not copy: {e}")

    def save_selected(self):
        sel = self.lb.curselection()
        if not sel:
            messagebox.showinfo("Save", "Select a password first.")
            return
        pw = self.generated[sel[0]]
        self.save_text_to_file(pw, title="Save Selected Password")

    def save_to_file(self):
        if not self.generated:
            messagebox.showinfo("Save", "No generated passwords.")
            return
        text = "\n".join(self.generated)
        self.save_text_to_file(text, title="Save Generated Passwords")

    def save_text_to_file(self, text, title="Save to file"):
        import tkinter.filedialog as fd
        f = fd.asksaveasfilename(title=title, defaultextension=".txt",
                                 filetypes=[("Text files","*.txt"), ("All files","*.*")])
        if not f:
            return
        try:
            with open(f, "w", encoding="utf-8") as fh:
                fh.write(text + "\n")
            messagebox.showinfo("Saved", f"Saved to {f}")
        except Exception as e:
            messagebox.showerror("Error", f"Could not save: {e}")

    def clear_results(self):
        self.generated.clear()
        self.lb.delete(0, tk.END)
        self.entry_pw.delete(0, tk.END)
        self.str_label.config(text="Strength: -")
        self.status.config(text="Cleared.")

    def remove_selected(self):
        sel = self.lb.curselection()
        if not sel:
            messagebox.showinfo("Remove", "Select a password first.")
            return
        idx = sel[0]
        del self.generated[idx]
        self.lb.delete(idx)
        # re-label listbox items
        for i in range(idx, self.lb.size()):
            self.lb.delete(i)
        # re-insert remaining correctly
        self.lb.delete(0, tk.END)
        for i, pw in enumerate(self.generated):
            self.lb.insert(tk.END, f"{i+1}. {pw}")
        self.entry_pw.delete(0, tk.END)
        self.str_label.config(text="Strength: -")
        self.status.config(text="Removed selected.")

    def print_color_terminal(self, i, pw):
        # print colored output to terminal if colorama installed
        if COLORAMA_AVAILABLE:
            print(f"{Fore.CYAN}{i}. {Fore.GREEN}{pw} {Fore.MAGENTA}[{evaluate_strength(pw)}]{Style.RESET_ALL}")
        else:
            print(f"{i}. {pw} [{evaluate_strength(pw)}]")

    def on_qr(self):
        sel = self.lb.curselection()
        if not sel:
            messagebox.showinfo("QR", "Select a password to generate QR code.")
            return
        if not QR_AVAILABLE:
            messagebox.showwarning("QR not available",
                                   "QR functionality requires 'qrcode' and 'Pillow' packages.\n"
                                   "Install with: pip install qrcode[pil] pillow")
            return
        pw = self.generated[sel[0]]
        # create QR image
        qr = qrcode.QRCode(box_size=10, border=2)
        qr.add_data(pw)
        qr.make(fit=True)
        img = qr.make_image(fill_color="black", back_color="white")
        # show in popup
        win = tk.Toplevel(self.root)
        win.title("QR Code")
        # resize to reasonable display
        maxsize = 360
        img_w, img_h = img.size
        scale = min(maxsize / img_w, maxsize / img_h, 1.0)
        if scale < 1.0:
            new_size = (int(img_w*scale), int(img_h*scale))
            img = img.resize(new_size)
        tk_img = ImageTk.PhotoImage(img)
        lbl = ttk.Label(win, image=tk_img)
        lbl.image = tk_img
        lbl.pack(padx=10, pady=10)
        ttk.Label(win, text=f"QR for selected password (length {len(pw)})").pack(pady=(0,8))
        ttk.Button(win, text="Save QR to file", command=lambda i=img: self.save_qr_image(i)).pack(pady=(4,8))

    def save_qr_image(self, pil_image):
        import tkinter.filedialog as fd
        f = fd.asksaveasfilename(title="Save QR Image", defaultextension=".png",
                                 filetypes=[("PNG Image","*.png"), ("All files","*.*")])
        if not f:
            return
        try:
            pil_image.save(f)
            messagebox.showinfo("Saved", f"QR saved to: {f}")
        except Exception as e:
            messagebox.showerror("Error", f"Could not save: {e}")

# --------------------------
# Run the app
# --------------------------
def main():
    root = tk.Tk()
    app = PasswordGeneratorApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()
