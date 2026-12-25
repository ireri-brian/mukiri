import json
import threading
import time
import tkinter as tk
from tkinter import scrolledtext

from agent import MukiriAgent
from config import MONITOR_INTERVAL
from core.analyzer import analyze_system
from memory.database import save_snapshot
from tools.battery import get_battery_info
from tools.monitor import take_snapshot
from tools.network import get_network_info


BG = "#040a04"
BG_BAR = "#081408"
FG = "#33ff33"
FG_DIM = "#1b8f1b"
FG_WARN = "#ffb000"
FONT_FAMILY = "Consolas"


def ascii_bar(percent, width=10):
    clamped = max(0, min(100, percent))
    filled = int(round((clamped / 100) * width))
    return "[" + ("#" * filled) + ("-" * (width - filled)) + "]"


def format_battery_readout(battery):
    if not battery.get("available"):
        return "N/A"
    pct = battery["percentage"]
    if battery.get("plugged_in"):
        return f"{pct}% | AC"
    os_off = battery.get("predicted_shutdown") or "--:--"
    grd_off = battery.get("gradient_shutdown") or "--:--"
    return f"{pct}% | OFF {os_off} | GRD {grd_off}"


class MukiriCRTTerminal:
    def __init__(self, root):
        self.root = root
        self.root.title("MUKIRI")
        self.root.geometry("640x400")
        self.root.minsize(520, 300)
        self.root.configure(bg=BG)

        self.stop_event = threading.Event()
        self.stream_monitor = False
        self.cmd_history = []
        self.history_index = 0

        self.agent = MukiriAgent()
        self._build_ui()
        self._print_boot_banner()

        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

        self.monitor_thread = threading.Thread(
            target=self._monitor_loop,
            daemon=True
        )
        self.monitor_thread.start()

        self.entry.focus_set()

    def _build_ui(self):
        # Compact live telemetry strip
        self.stats_frame = tk.Frame(self.root, bg=BG, highlightthickness=1, highlightbackground=FG_DIM)
        self.stats_frame.pack(fill=tk.X, padx=8, pady=(8, 4))

        self.stats_var = tk.StringVar(value="CPU  [----------]  --.-%   RAM  [----------]  --.-%")
        self.stats_var2 = tk.StringVar(value="DISK [----------]  --.-%   PROC ---   BATT ---")
        self.net_var = tk.StringVar(value="NET  DN 0 B/s        UP 0 B/s")
        self.status_var = tk.StringVar(value="")

        tk.Label(
            self.stats_frame,
            textvariable=self.stats_var,
            bg=BG,
            fg=FG,
            font=(FONT_FAMILY, 10),
            anchor="w"
        ).pack(fill=tk.X, padx=8, pady=(4, 0))

        tk.Label(
            self.stats_frame,
            textvariable=self.stats_var2,
            bg=BG,
            fg=FG,
            font=(FONT_FAMILY, 10),
            anchor="w"
        ).pack(fill=tk.X, padx=8, pady=(1, 0))

        tk.Label(
            self.stats_frame,
            textvariable=self.net_var,
            bg=BG,
            fg=FG,
            font=(FONT_FAMILY, 10),
            anchor="w"
        ).pack(fill=tk.X, padx=8, pady=(1, 0))

        self.status_label = tk.Label(
            self.stats_frame,
            textvariable=self.status_var,
            bg=BG,
            fg=FG,
            font=(FONT_FAMILY, 9),
            anchor="w"
        )
        self.status_label.pack(fill=tk.X, padx=8, pady=(1, 4))

        # Terminal output area
        self.output = scrolledtext.ScrolledText(
            self.root,
            bg=BG,
            fg=FG,
            insertbackground=FG,
            selectbackground=FG,
            selectforeground=BG,
            font=(FONT_FAMILY, 10),
            wrap=tk.WORD,
            borderwidth=0,
            highlightthickness=1,
            highlightbackground=FG_DIM,
            highlightcolor=FG,
            state=tk.DISABLED
        )
        self.output.tag_configure("warn", foreground=FG_WARN)
        self.output.tag_configure("dim", foreground=FG_DIM)
        self.output.pack(fill=tk.BOTH, expand=True, padx=8, pady=4)

        # Retro input line
        input_frame = tk.Frame(self.root, bg=BG_BAR, highlightthickness=1, highlightbackground=FG)
        input_frame.pack(fill=tk.X, padx=8, pady=(2, 8))

        tk.Label(
            input_frame,
            text="SEMAJE > ",
            bg=BG_BAR,
            fg=FG,
            font=(FONT_FAMILY, 10, "bold")
        ).pack(side=tk.LEFT, padx=(6, 0), pady=4)

        self.entry = tk.Entry(
            input_frame,
            bg=BG_BAR,
            fg=FG,
            insertbackground=FG,
            insertwidth=8,
            insertontime=550,
            insertofftime=350,
            selectbackground=FG,
            selectforeground=BG,
            font=(FONT_FAMILY, 10),
            relief=tk.FLAT,
            borderwidth=0
        )
        self.entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 6), pady=4)
        self.entry.bind("<Return>", self._on_submit)
        self.entry.bind("<Up>", self._on_history_up)
        self.entry.bind("<Down>", self._on_history_down)

    def _print_boot_banner(self):
        self._append(
            f"{self.agent.name} NIKO ONLINE SASA\n"
            "Type 'help' for available commands\n\n"
        )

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

                if not self.stop_event.is_set():
                    self.root.after(0, self._update_monitor_ui, data, analysis, battery, network)
            except Exception as error:
                if not self.stop_event.is_set():
                    self.root.after(0, self._append, f"\nMonitor error: {error}\n", "warn")

            remaining = max(0.0, interval - (time.monotonic() - cycle_start))
            if remaining > 0 and self.stop_event.wait(remaining):
                break

    def _update_monitor_ui(self, data, analysis, battery, network):
        cpu = data["cpu"]
        ram = data["ram"]
        disk = data["disk"]
        procs = data["processes"]

        batt_txt = format_battery_readout(battery)
        down_txt = network.get("down", "0 B/s")
        up_txt = network.get("up", "0 B/s")
        total_down = network.get("total_down", "0 B")
        total_up = network.get("total_up", "0 B")

        self.stats_var.set(
            f"CPU  {ascii_bar(cpu)} {cpu:5.1f}%   RAM  {ascii_bar(ram)} {ram:5.1f}%"
        )
        self.stats_var2.set(
            f"DISK {ascii_bar(disk)} {disk:5.1f}%   PROC {procs:<4d}  BATT {batt_txt}"
        )
        self.net_var.set(
            f"NET  DN {down_txt} ({total_down})   UP {up_txt} ({total_up})"
        )

        status = analysis.get("status", "")
        is_warn = status == "WARNING"
        msg = analysis.get("message", "")
        self.status_var.set(f"{status} // {msg}" if status else msg)
        self.status_label.configure(fg=FG_WARN if is_warn else FG)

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


def launch_crt():
    root = tk.Tk()
    MukiriCRTTerminal(root)
    root.mainloop()


if __name__ == "__main__":
    launch_crt()
