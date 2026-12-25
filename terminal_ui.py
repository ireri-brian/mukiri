import ctypes
import json
import sys
import threading
import time
import tkinter as tk
from tkinter import scrolledtext

from agent import MukiriAgent
from config import MONITOR_INTERVAL
from core.analyzer import analyze_system
from memory.database import save_snapshot
from tools.battery import get_battery_info
from tools.fps import get_fps_info
from tools.monitor import take_snapshot
from tools.network import get_network_info


# Liquid glass palette
GLASS_BG = "#0c1218"
GLASS_CARD = "#131c26"
GLASS_BORDER = "#355068"
GLASS_BORDER_HOVER = "#7dd3fc"
TEXT_MAIN = "#e6f4ff"
TEXT_DIM = "#8aa8c2"
TEXT_OK = "#6ee7b7"
TEXT_WARN = "#fbbf24"
ACCENT = "#7dd3fc"
FONT_FAMILY = "Consolas"

IDLE_ALPHA = 0.25
HOVER_ALPHA = 0.94

# Win32 constants for click-through overlay
GWL_EXSTYLE = -20
WS_EX_LAYERED = 0x00080000
WS_EX_TRANSPARENT = 0x00000020
VK_CONTROL = 0x11
VK_MENU = 0x12  # Alt
VK_M = 0x4D
VK_OEM_PLUS = 0xBB
VK_OEM_MINUS = 0xBD
VK_ADD = 0x6B       # Numpad +
VK_SUBTRACT = 0x6D  # Numpad -

MIN_ALPHA = 0.15
MAX_ALPHA = 1.0
ALPHA_STEP = 0.08


def get_top_hwnd(root):
    hwnd = ctypes.windll.user32.GetParent(root.winfo_id())
    return hwnd if hwnd else root.winfo_id()


def set_click_through(root, enabled):
    """Toggle Win32 click-through so mouse events pass to apps underneath."""
    try:
        root.update_idletasks()
        hwnd = get_top_hwnd(root)
        user32 = ctypes.windll.user32
        style = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
        if enabled:
            new_style = style | WS_EX_LAYERED | WS_EX_TRANSPARENT
        else:
            new_style = (style | WS_EX_LAYERED) & ~WS_EX_TRANSPARENT
        user32.SetWindowLongW(hwnd, GWL_EXSTYLE, new_style)
        return True
    except Exception:
        return False


def ascii_bar(percent, width=10):
    clamped = max(0, min(100, percent))
    filled = int(round((clamped / 100) * width))
    return "[" + ("█" * filled) + ("·" * (width - filled)) + "]"


def format_battery_readout(battery):
    if not battery.get("available"):
        return "N/A"
    pct = battery["percentage"]
    if battery.get("plugged_in"):
        if pct >= 100:
            return f"{pct}% | FULL"
        full_at = battery.get("predicted_full") or "--:--"
        return f"{pct}% | AC | FULL {full_at}"
    os_off = battery.get("predicted_shutdown") or "--:--"
    grd_off = battery.get("gradient_shutdown") or "--:--"
    return f"{pct}% | OFF {os_off} | GRD {grd_off}"


class RECT(ctypes.Structure):
    _fields_ = [
        ("left", ctypes.c_long),
        ("top", ctypes.c_long),
        ("right", ctypes.c_long),
        ("bottom", ctypes.c_long),
    ]


def get_work_area(root):
    """Returns (left, top, right, bottom) excluding the Windows taskbar."""
    try:
        SPI_GETWORKAREA = 0x0030
        rect = RECT()
        ok = ctypes.windll.user32.SystemParametersInfoW(
            SPI_GETWORKAREA, 0, ctypes.byref(rect), 0
        )
        if ok:
            return rect.left, rect.top, rect.right, rect.bottom
    except Exception:
        pass
    return 0, 0, root.winfo_screenwidth(), root.winfo_screenheight()


def apply_windows_rounded_corners(root):
    """Best-effort Windows 11 rounded corners for the floating glass overlay."""
    try:
        root.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(root.winfo_id())
        if hwnd:
            DWMWA_WINDOW_CORNER_PREFERENCE = 33
            DWMWCP_ROUND = ctypes.c_int(2)
            ctypes.windll.dwmapi.DwmSetWindowAttribute(
                hwnd,
                DWMWA_WINDOW_CORNER_PREFERENCE,
                ctypes.byref(DWMWCP_ROUND),
                ctypes.sizeof(DWMWCP_ROUND),
            )
    except Exception:
        pass


class MukiriCRTTerminal:
    def __init__(self, root, position="bottom"):
        self.root = root
        self.position = position  # "top" or "bottom"
        self.root.title("MUKIRI")
        self.root.configure(bg=GLASS_BG)
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.root.attributes("-alpha", IDLE_ALPHA)

        self.collapsed_height = 28
        self.expanded_height = 260
        self.output_open = False

        self.stop_event = threading.Event()
        self.stream_monitor = False
        self.cmd_history = []
        self.history_index = 0

        self.base_alpha = IDLE_ALPHA
        self._current_alpha = IDLE_ALPHA
        self._target_alpha = IDLE_ALPHA
        self._drag_offset = (0, 0)
        self.click_through = True
        self._hotkey_was_down = False
        self._plus_was_down = False
        self._minus_was_down = False

        self.agent = MukiriAgent()
        self._build_ui()
        self._position_bar(self.collapsed_height)
        apply_windows_rounded_corners(self.root)
        self._apply_click_through(True)
        self._bind_hover_and_drag()

        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

        self.monitor_thread = threading.Thread(
            target=self._monitor_loop,
            daemon=True
        )
        self.monitor_thread.start()

        self.root.after(150, self._check_hover_loop)
        self.root.after(100, self._check_hotkey_loop)

    def _position_bar(self, height):
        left, top, right, bottom = get_work_area(self.root)
        avail_w = right - left
        if self.position == "bottom":
            w = max(480, avail_w)
            x = left
            y = max(top, bottom - height)
        else:
            right_clearance = 160  # Leave room for window minimize/maximize/close buttons
            w = max(480, avail_w - right_clearance)
            x = left
            y = top
        self.root.geometry(f"{w}x{height}+{x}+{y}")

    def _build_ui(self):
        # Outer glass border frame
        self.shell = tk.Frame(
            self.root,
            bg=GLASS_BG,
            highlightthickness=1,
            highlightbackground=GLASS_BORDER,
            highlightcolor=GLASS_BORDER_HOVER
        )
        self.shell.pack(fill=tk.BOTH, expand=True)

        # LINE 1: prioritized live telemetry spanning full screen width
        self.line1 = tk.Frame(self.shell, bg=GLASS_BG)
        self.line1.pack(fill=tk.X, padx=10, pady=(4, 1))

        self.cpu_var = tk.StringVar(value="CPU --.-%")
        self.ram_var = tk.StringVar(value="RAM --.-%")
        self.disk_var = tk.StringVar(value="DISK --.-%")
        self.batt_var = tk.StringVar(value="BATT ---")
        self.fps_var = tk.StringVar(value="--Hz")
        self.net_var = tk.StringVar(value="DN 0 B/s (0 B)  UP 0 B/s (0 B)")
        self.status_var = tk.StringVar(value="")

        tk.Label(
            self.line1,
            textvariable=self.cpu_var,
            bg=GLASS_BG,
            fg=TEXT_MAIN,
            font=(FONT_FAMILY, 9, "bold"),
            anchor="w"
        ).pack(side=tk.LEFT, padx=(0, 14))

        tk.Label(
            self.line1,
            textvariable=self.ram_var,
            bg=GLASS_BG,
            fg=TEXT_MAIN,
            font=(FONT_FAMILY, 9),
            anchor="w"
        ).pack(side=tk.LEFT, padx=(0, 14))

        tk.Label(
            self.line1,
            textvariable=self.disk_var,
            bg=GLASS_BG,
            fg=TEXT_DIM,
            font=(FONT_FAMILY, 9),
            anchor="w"
        ).pack(side=tk.LEFT, padx=(0, 14))

        tk.Label(
            self.line1,
            textvariable=self.batt_var,
            bg=GLASS_BG,
            fg=TEXT_MAIN,
            font=(FONT_FAMILY, 9, "bold"),
            anchor="w"
        ).pack(side=tk.LEFT, padx=(0, 14))

        tk.Label(
            self.line1,
            textvariable=self.fps_var,
            bg=GLASS_BG,
            fg=TEXT_OK,
            font=(FONT_FAMILY, 9, "bold"),
            anchor="w"
        ).pack(side=tk.LEFT, padx=(0, 14))

        tk.Label(
            self.line1,
            textvariable=self.net_var,
            bg=GLASS_BG,
            fg=ACCENT,
            font=(FONT_FAMILY, 9),
            anchor="w"
        ).pack(side=tk.LEFT, padx=(0, 8))

        self.close_btn = tk.Label(
            self.line1,
            text="×",
            bg=GLASS_BG,
            fg=TEXT_DIM,
            font=(FONT_FAMILY, 10, "bold"),
            cursor="hand2",
            padx=4
        )
        self.close_btn.pack(side=tk.RIGHT)
        self.close_btn.bind("<Button-1>", lambda _e: self._on_close())

        self.toggle_btn = tk.Label(
            self.line1,
            text="▾",
            bg=GLASS_BG,
            fg=TEXT_DIM,
            font=(FONT_FAMILY, 9),
            cursor="hand2",
            padx=4
        )
        self.toggle_btn.pack(side=tk.RIGHT)
        self.toggle_btn.bind("<Button-1>", lambda _e: self._toggle_output())

        self.ghost_label = tk.Label(
            self.line1,
            text="GHOST [Ctrl+Alt+M]",
            bg=GLASS_BG,
            fg=TEXT_DIM,
            font=(FONT_FAMILY, 8),
            padx=6
        )
        self.ghost_label.pack(side=tk.RIGHT)

        # LINE 2: command input on left + status/Swahili message on right (hidden in 1-line mode)
        self.line2 = tk.Frame(self.shell, bg=GLASS_CARD)

        tk.Label(
            self.line2,
            text="SEMAJE >",
            bg=GLASS_CARD,
            fg=ACCENT,
            font=(FONT_FAMILY, 9, "bold")
        ).pack(side=tk.LEFT, padx=(6, 4), pady=2)

        self.entry = tk.Entry(
            self.line2,
            bg=GLASS_CARD,
            fg=TEXT_MAIN,
            insertbackground=ACCENT,
            insertwidth=2,
            selectbackground=ACCENT,
            selectforeground=GLASS_BG,
            font=(FONT_FAMILY, 9),
            relief=tk.FLAT,
            borderwidth=0
        )
        self.entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 12), pady=2)
        self.entry.bind("<Return>", self._on_submit)
        self.entry.bind("<Up>", self._on_history_up)
        self.entry.bind("<Down>", self._on_history_down)
        self.entry.bind("<Button-1>", lambda _e: self.entry.focus_force())

        self.status_label = tk.Label(
            self.line2,
            textvariable=self.status_var,
            bg=GLASS_CARD,
            fg=TEXT_OK,
            font=(FONT_FAMILY, 8),
            anchor="e"
        )
        self.status_label.pack(side=tk.RIGHT, padx=(8, 6), pady=2)

        # Expandable output drawer (hidden until toggled or a command runs)
        self.output = scrolledtext.ScrolledText(
            self.shell,
            bg=GLASS_CARD,
            fg=TEXT_MAIN,
            insertbackground=ACCENT,
            selectbackground=ACCENT,
            selectforeground=GLASS_BG,
            font=(FONT_FAMILY, 9),
            wrap=tk.WORD,
            borderwidth=0,
            highlightthickness=1,
            highlightbackground=GLASS_BORDER,
            state=tk.DISABLED
        )
        self.output.tag_configure("warn", foreground=TEXT_WARN)
        self.output.tag_configure("dim", foreground=TEXT_DIM)

    def _bind_hover_and_drag(self):
        self.line1.bind("<ButtonPress-1>", self._start_drag)
        self.line1.bind("<B1-Motion>", self._on_drag)

    def _start_drag(self, event):
        self._drag_offset = (
            event.x_root - self.root.winfo_x(),
            event.y_root - self.root.winfo_y(),
        )

    def _on_drag(self, event):
        x = event.x_root - self._drag_offset[0]
        y = event.y_root - self._drag_offset[1]
        self.root.geometry(f"+{x}+{y}")

    def _adjust_alpha(self, delta):
        self.base_alpha = round(max(MIN_ALPHA, min(MAX_ALPHA, self.base_alpha + delta)), 2)
        self._target_alpha = self.base_alpha
        self._current_alpha = self.base_alpha
        self.root.attributes("-alpha", self._current_alpha)
        mode = "GHOST" if self.click_through else "INTERACTIVE"
        self.ghost_label.configure(text=f"{mode} {int(round(self.base_alpha * 100))}% [Ctrl+Alt+M]")

    def _apply_click_through(self, enabled):
        self.click_through = enabled
        set_click_through(self.root, enabled)
        pct = int(round(self.base_alpha * 100))
        if enabled:
            self.ghost_label.configure(text=f"GHOST {pct}% [Ctrl+Alt+M]", fg=TEXT_DIM)
            self._set_output_open(False)
            self._set_hover_state(False)
        else:
            self.ghost_label.configure(text=f"INTERACTIVE {pct}% [Ctrl+Alt+M]", fg=ACCENT)
            self._set_output_open(True)
            self._set_hover_state(True)
            self.entry.focus_force()

    def _check_hotkey_loop(self):
        if self.stop_event.is_set():
            return
        try:
            user32 = ctypes.windll.user32
            mods = (
                (user32.GetAsyncKeyState(VK_CONTROL) & 0x8000)
                and (user32.GetAsyncKeyState(VK_MENU) & 0x8000)
            )
            m_down = bool(mods and (user32.GetAsyncKeyState(VK_M) & 0x8000))
            plus_down = bool(mods and (
                (user32.GetAsyncKeyState(VK_OEM_PLUS) & 0x8000)
                or (user32.GetAsyncKeyState(VK_ADD) & 0x8000)
            ))
            minus_down = bool(mods and (
                (user32.GetAsyncKeyState(VK_OEM_MINUS) & 0x8000)
                or (user32.GetAsyncKeyState(VK_SUBTRACT) & 0x8000)
            ))

            if m_down and not self._hotkey_was_down:
                self._apply_click_through(not self.click_through)
            if plus_down and not self._plus_was_down:
                self._adjust_alpha(ALPHA_STEP)
            if minus_down and not self._minus_was_down:
                self._adjust_alpha(-ALPHA_STEP)

            self._hotkey_was_down = m_down
            self._plus_was_down = plus_down
            self._minus_was_down = minus_down
        except Exception:
            pass
        self.root.after(80, self._check_hotkey_loop)

    def _check_hover_loop(self):
        if self.stop_event.is_set():
            return
        try:
            if not self.click_through:
                self._set_hover_state(True)
            else:
                px, py = self.root.winfo_pointerxy()
                rx = self.root.winfo_rootx()
                ry = self.root.winfo_rooty()
                rw = self.root.winfo_width()
                rh = self.root.winfo_height()
                inside = (rx <= px <= rx + rw) and (ry <= py <= ry + rh)
                self._set_hover_state(inside)
        except tk.TclError:
            return
        self.root.after(120, self._check_hover_loop)

    def _set_hover_state(self, hovering):
        target = max(self.base_alpha, HOVER_ALPHA) if hovering else self.base_alpha
        border = GLASS_BORDER_HOVER if hovering else GLASS_BORDER
        self.shell.configure(highlightbackground=border)
        if abs(target - self._target_alpha) > 0.01:
            self._target_alpha = target
            self._animate_alpha()

    def _animate_alpha(self):
        if self.stop_event.is_set():
            return
        diff = self._target_alpha - self._current_alpha
        if abs(diff) <= 0.03:
            self._current_alpha = self._target_alpha
            self.root.attributes("-alpha", self._current_alpha)
            return
        self._current_alpha += diff * 0.35
        self.root.attributes("-alpha", round(self._current_alpha, 3))
        self.root.after(25, self._animate_alpha)

    def _set_output_open(self, open_state):
        if self.output_open == open_state:
            return
        self.output_open = open_state
        x = self.root.winfo_x()
        y = self.root.winfo_y()
        w = self.root.winfo_width()
        _, top, _, bottom = get_work_area(self.root)
        if open_state:
            self.line2.pack(fill=tk.X, padx=10, pady=(1, 4))
            self.output.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 8))
            self.toggle_btn.configure(text="▴")
            new_y = max(top, bottom - self.expanded_height) if self.position == "bottom" else y
            self.root.geometry(f"{w}x{self.expanded_height}+{x}+{new_y}")
        else:
            self.output.pack_forget()
            self.line2.pack_forget()
            self.toggle_btn.configure(text="▾")
            new_y = max(top, bottom - self.collapsed_height) if self.position == "bottom" else y
            self.root.geometry(f"{w}x{self.collapsed_height}+{x}+{new_y}")

    def _toggle_output(self):
        self._set_output_open(not self.output_open)

    def _append(self, text, tag=None):
        self.output.configure(state=tk.NORMAL)
        if tag:
            self.output.insert(tk.END, text, tag)
        else:
            self.output.insert(tk.END, text)
        self.output.see(tk.END)
        self.output.configure(state=tk.DISABLED)

    def _monitor_loop(self):
        interval = max(0.5, float(MONITOR_INTERVAL))
        while not self.stop_event.is_set():
            cycle_start = time.monotonic()
            try:
                data = take_snapshot(interval=interval)
                save_snapshot(data)
                analysis = analyze_system(data)
                battery = get_battery_info()
                network = get_network_info()
                fps_info = get_fps_info()

                if not self.stop_event.is_set():
                    self.root.after(0, self._update_monitor_ui, data, analysis, battery, network, fps_info)
            except Exception as error:
                if not self.stop_event.is_set():
                    self.root.after(0, self._append, f"\nMonitor error: {error}\n", "warn")

            remaining = max(0.0, interval - (time.monotonic() - cycle_start))
            if remaining > 0 and self.stop_event.wait(remaining):
                break

    def _update_monitor_ui(self, data, analysis, battery, network, fps_info):
        cpu = data["cpu"]
        ram = data["ram"]
        disk = data["disk"]
        procs = data["processes"]

        batt_txt = format_battery_readout(battery)
        down_txt = network.get("down", "0 B/s")
        up_txt = network.get("up", "0 B/s")
        total_down = network.get("total_down", "0 B")
        total_up = network.get("total_up", "0 B")
        fps_txt = fps_info.get("display", "--")

        self.cpu_var.set(f"CPU {ascii_bar(cpu, 8)} {cpu:5.1f}%")
        self.ram_var.set(f"RAM {ascii_bar(ram, 8)} {ram:5.1f}%")
        self.disk_var.set(f"DISK {disk:4.1f}%")
        self.batt_var.set(f"BATT {batt_txt}")
        self.fps_var.set(fps_txt)
        self.net_var.set(f"DN {down_txt} ({total_down})  UP {up_txt} ({total_up})")

        status = analysis.get("status", "")
        is_warn = status == "WARNING"
        msg = analysis.get("message", "")
        self.status_var.set(f"{status} // {msg}" if status else msg)
        self.status_label.configure(fg=TEXT_WARN if is_warn else TEXT_OK)

        if self.stream_monitor:
            line = (
                f"[MON] CPU {cpu:5.1f}% | RAM {ram:5.1f}% | "
                f"DISK {disk:5.1f}% | PROC {procs} | DN {down_txt} UP {up_txt}\n"
            )
            self._append(line, "warn" if is_warn else "dim")

    def _on_history_up(self, _event):
        if not self.cmd_history:
            return "break"
        self.history_index = max(0, self.history_index - 1)
        self.entry.delete(0, tk.END)
        self.entry.insert(0, self.cmd_history[self.history_index])
        return "break"

    def _on_history_down(self, _event):
        if not self.cmd_history:
            return "break"
        self.history_index = min(len(self.cmd_history), self.history_index + 1)
        self.entry.delete(0, tk.END)
        if self.history_index < len(self.cmd_history):
            self.entry.insert(0, self.cmd_history[self.history_index])
        return "break"

    def _on_submit(self, _event):
        command = self.entry.get()
        self.entry.delete(0, tk.END)
        cleaned = command.strip().lower()

        self._set_output_open(True)
        self._append(f"\nSEMAJE > {command}\n")
        if command.strip():
            self.cmd_history.append(command)
            self.history_index = len(self.cmd_history)

        if cleaned == "exit":
            self._append("\nUmenizima sindio, nita kushow mimi ni nani\n", "warn")
            self.stop_event.set()
            self.root.after(900, self.root.destroy)
            return

        if cleaned == "clear":
            self.output.configure(state=tk.NORMAL)
            self.output.delete("1.0", tk.END)
            self.output.configure(state=tk.DISABLED)
            self._set_output_open(False)
            return

        if cleaned == "monitor":
            self.stream_monitor = not self.stream_monitor
            state = "ON" if self.stream_monitor else "OFF"
            self._append(f"LIVE MONITOR STREAM: {state}\n")
            return

        threading.Thread(
            target=self._run_command,
            args=(command,),
            daemon=True
        ).start()

    def _run_command(self, command):
        try:
            response = self.agent.process(command)
            formatted = (
                json.dumps(response, indent=4, default=str)
                if isinstance(response, (dict, list, tuple))
                else str(response)
            )
            self.root.after(0, self._append, formatted + "\n")
        except Exception as error:
            self.root.after(0, self._append, f"\nAgent error: {error}\n", "warn")

    def _on_close(self):
        self.stop_event.set()
        self.root.destroy()


def launch_crt(position="bottom"):
    root = tk.Tk()
    MukiriCRTTerminal(root, position=position)
    root.mainloop()


if __name__ == "__main__":
    pos = "top" if "--top" in sys.argv else "bottom"
    launch_crt(position=pos)
