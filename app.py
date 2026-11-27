import os, sys, threading, queue, ctypes
import tkinter as tk
import numpy as np
import sounddevice as sd
import keyboard
from faster_whisper import WhisperModel

SR = 16000
BLOCK = int(SR * 0.03)
MODEL_DIR = os.path.join(getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__))), "model")

PROMPTS = {
    "bn": "আমি বাংলায় কথা বলছি।",
    "mix": "আমি বাংলা আর English মিলিয়ে বলছি, যেমন meeting, project, email, report ইত্যাদি।",
    "en": "This is English dictation.",
}
LANGS = {"bn": "bn", "mix": "bn", "en": "en"}

# ---------- Windows: type unicode text into the focused app ----------
class KEYBDINPUT(ctypes.Structure):
    _fields_ = [("wVk", ctypes.c_ushort), ("wScan", ctypes.c_ushort), ("dwFlags", ctypes.c_ulong),
                ("time", ctypes.c_ulong), ("dwExtraInfo", ctypes.c_void_p)]
class MOUSEINPUT(ctypes.Structure):
    _fields_ = [("dx", ctypes.c_long), ("dy", ctypes.c_long), ("mouseData", ctypes.c_ulong),
                ("dwFlags", ctypes.c_ulong), ("time", ctypes.c_ulong), ("dwExtraInfo", ctypes.c_void_p)]
class _U(ctypes.Union):
    _fields_ = [("ki", KEYBDINPUT), ("mi", MOUSEINPUT)]
class INPUT(ctypes.Structure):
    _fields_ = [("type", ctypes.c_ulong), ("u", _U)]

def type_text(text):
    data = text.encode("utf-16-le")
    units = [int.from_bytes(data[i:i + 2], "little") for i in range(0, len(data), 2)]
    items = []
    for u in units:
        for flags in (0x0004, 0x0004 | 0x0002):  # UNICODE down, UNICODE up
            i = INPUT(type=1)
            i.u.ki = KEYBDINPUT(0, u, flags, 0, None)
            items.append(i)
    arr = (INPUT * len(items))(*items)
    ctypes.windll.user32.SendInput(len(items), arr, ctypes.sizeof(INPUT))

# ---------- App ----------
class App:
    def __init__(self):
        self.lang = "bn"
        self.listening = False
        self.model = None
        self.audio_q = queue.Queue()
        self.seg_q = queue.Queue()
        self.busy = False

        r = self.root = tk.Tk()
        r.overrideredirect(True)
        r.attributes("-topmost", True)
        r.attributes("-alpha", 0.95)
        r.configure(bg="#1e1e2e")
        w, h = 470, 40
        r.geometry(f"{w}x{h}+{(r.winfo_screenwidth() - w) // 2}+0")

        try:
            self.logo = tk.PhotoImage(file=os.path.join(os.path.dirname(MODEL_DIR), "assets", "logo_small.png"))
            tk.Label(r, image=self.logo, bg="#1e1e2e").pack(side="left", padx=(8, 0))
        except Exception:
            pass
        self.dot = tk.Canvas(r, width=22, height=22, bg="#1e1e2e", highlightthickness=0)
        self.dot.pack(side="left", padx=(10, 4), pady=9)
        self.led = self.dot.create_oval(3, 3, 19, 19, fill="#888", outline="")
        self.mic = tk.Button(r, text="🎤 শুরু", command=self.toggle, bg="#3b3b55", fg="white",
                             relief="flat", font=("Nirmala UI", 10, "bold"), width=8, takefocus=0)
        self.mic.pack(side="left", padx=4, pady=6)

        self.btns = {}
        for key, label in (("bn", "বাংলা"), ("mix", "বাংলা+EN"), ("en", "English")):
            b = tk.Button(r, text=label, command=lambda k=key: self.set_lang(k), relief="flat",
                          font=("Nirmala UI", 9), takefocus=0, bg="#2a2a3d", fg="white")
            b.pack(side="left", padx=2, pady=6)
            self.btns[key] = b
        self.status = tk.Label(r, text="মডেল লোড হচ্ছে…", bg="#1e1e2e", fg="#aaa", font=("Nirmala UI", 8))
        self.status.pack(side="left", padx=6)
        x = tk.Button(r, text="✕", command=self.quit, relief="flat", bg="#1e1e2e", fg="#aaa", takefocus=0)
        x.pack(side="right", padx=4)

        for wdg in (r, self.status, self.dot):
            wdg.bind("<ButtonPress-1>", self._ds)
            wdg.bind("<B1-Motion>", self._dm)

        r.update_idletasks()
        self._no_activate()
        self.set_lang("bn")

        threading.Thread(target=self.load_model, daemon=True).start()
        threading.Thread(target=self.transcribe_loop, daemon=True).start()
        threading.Thread(target=self.record_loop, daemon=True).start()
        keyboard.add_hotkey("ctrl+space", lambda: self.root.after(0, self.toggle))

    def _no_activate(self):
        try:
            u = ctypes.windll.user32
            hwnd = u.GetParent(self.root.winfo_id()) or self.root.winfo_id()
            ex = u.GetWindowLongW(hwnd, -20)
            u.SetWindowLongW(hwnd, -20, ex | 0x08000000 | 0x00000080)  # NOACTIVATE | TOOLWINDOW
        except Exception:
            pass

    def _ds(self, e): self._ox, self._oy = e.x, e.y
    def _dm(self, e):
        self.root.geometry(f"+{self.root.winfo_x() + e.x - self._ox}+{self.root.winfo_y() + e.y - self._oy}")

    def set_lang(self, k):
        self.lang = k
        for key, b in self.btns.items():
            b.configure(bg="#6c63ff" if key == k else "#2a2a3d")

    def set_led(self, color, text=None):
        self.dot.itemconfig(self.led, fill=color)
        if text is not None:
            self.status.configure(text=text)

    def load_model(self):
        try:
            self.model = WhisperModel(MODEL_DIR, device="cpu", compute_type="int8",
                                      cpu_threads=max(2, (os.cpu_count() or 4) - 1))
            self.root.after(0, lambda: self.set_led("#888", "প্রস্তুত (Ctrl+Space)"))
        except Exception as e:
            self.root.after(0, lambda: self.set_led("#f33", f"মডেল ত্রুটি: {e}"[:40]))

    def toggle(self):
        if self.model is None:
            return
        self.listening = not self.listening
        if self.listening:
            self.mic.configure(text="⏹ বন্ধ")
            self.set_led("#e33", "শুনছি…")
        else:
            self.mic.configure(text="🎤 শুরু")
            self.set_led("#888", "প্রস্তুত (Ctrl+Space)")

    def record_loop(self):
        buf, speech, silence, noise = [], False, 0, 0.005
        def cb(indata, frames, t, status):
            self.audio_q.put(indata[:, 0].copy())
        with sd.InputStream(samplerate=SR, channels=1, blocksize=BLOCK, dtype="float32", callback=cb):
            while True:
                blk = self.audio_q.get()
                if not self.listening:
                    buf, speech, silence = [], False, 0
                    continue
                rms = float(np.sqrt(np.mean(blk ** 2)))
                thr = max(0.012, noise * 3)
                if rms > thr:
                    speech, silence = True, 0
                    buf.append(blk)
                else:
                    if not speech:
                        noise = 0.95 * noise + 0.05 * rms
                    else:
                        buf.append(blk)
                        silence += 1
                total = len(buf) * BLOCK / SR
                if speech and (silence * 0.03 >= 0.7 or total > 25):
                    if total > 0.5:
                        self.seg_q.put((np.concatenate(buf), self.lang))
                    buf, speech, silence = [], False, 0

    def transcribe_loop(self):
        while True:
            audio, lang = self.seg_q.get()
            if self.model is None:
                continue
            try:
                self.root.after(0, lambda: self.set_led("#f9a826", "লিখছি…"))
                segs, _ = self.model.transcribe(
                    audio, language=LANGS[lang], beam_size=5, vad_filter=True,
                    initial_prompt=PROMPTS[lang], condition_on_previous_text=False)
                text = " ".join(s.text.strip() for s in segs).strip()
                if text:
                    type_text(text + " ")
            except Exception:
                pass
            finally:
                if self.listening:
                    self.root.after(0, lambda: self.set_led("#e33", "শুনছি…"))

    def quit(self):
        os._exit(0)

if __name__ == "__main__":
    App().root.mainloop()
