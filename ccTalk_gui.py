# python
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import threading
import time
import csv
import os
import importlib
import config
from ccTalk_frame_descriptor import CCTalkBusDescriptor


class CCTalkGUI:
    """Simple GUI for interacting with a ccTalk bus."""

    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("ccTalk Bus GUI")

        self.descriptor: CCTalkBusDescriptor | None = None
        self.connected = False

        self.captures = []  # list of (timestamp, frame)
        self.monitoring = False
        self.monitor_thread: threading.Thread | None = None
        self.monitor_stop = threading.Event()

        self._build_ui()

    def _build_ui(self):
        frm = ttk.Frame(self.root, padding=10)
        frm.pack(fill=tk.BOTH, expand=True)

        top = ttk.Frame(frm)
        top.pack(fill=tk.X)

        ttk.Label(top, text="Serial Port:").pack(side=tk.LEFT)
        self.port_var = tk.StringVar(value=getattr(config, "SERIAL_PORT", "COM4"))
        ttk.Entry(top, textvariable=self.port_var, width=12).pack(side=tk.LEFT, padx=4)

        ttk.Label(top, text="Baud:").pack(side=tk.LEFT, padx=(8, 0))
        self.baud_var = tk.IntVar(value=getattr(config, "BAUDRATE", 9600))
        ttk.Entry(top, textvariable=self.baud_var, width=8).pack(side=tk.LEFT, padx=4)

        btn_frame = ttk.Frame(frm)
        btn_frame.pack(fill=tk.X, pady=(8, 0))

        self.connect_btn = ttk.Button(btn_frame, text="Connect", command=self.connect)
        self.connect_btn.pack(side=tk.LEFT)

        self.disconnect_btn = ttk.Button(btn_frame, text="Disconnect", command=self.disconnect, state=tk.DISABLED)
        self.disconnect_btn.pack(side=tk.LEFT, padx=4)

        self.start_btn = ttk.Button(btn_frame, text="Start Monitor", command=self.start_monitor, state=tk.DISABLED)
        self.start_btn.pack(side=tk.LEFT, padx=4)

        self.stop_btn = ttk.Button(btn_frame, text="Stop Monitor", command=self.stop_monitor, state=tk.DISABLED)
        self.stop_btn.pack(side=tk.LEFT, padx=4)

        self.poll_btn = ttk.Button(btn_frame, text="Poll Device", command=self.poll_device, state=tk.DISABLED)
        self.poll_btn.pack(side=tk.LEFT, padx=4)

        self.stats_btn = ttk.Button(btn_frame, text="Show Stats", command=self.show_stats, state=tk.DISABLED)
        self.stats_btn.pack(side=tk.LEFT, padx=4)

        self.export_btn = ttk.Button(btn_frame, text="Export CSV", command=self.export_csv, state=tk.DISABLED)
        self.export_btn.pack(side=tk.LEFT, padx=4)

        # Log / capture display
        self.log_box = tk.Text(frm, height=20, wrap=tk.NONE)
        self.log_box.pack(fill=tk.BOTH, expand=True, pady=(8, 0))

        # Simple status bar
        self.status_var = tk.StringVar(value="Disconnected")
        status = ttk.Label(self.root, textvariable=self.status_var, relief=tk.SUNKEN, anchor=tk.W)
        status.pack(fill=tk.X, side=tk.BOTTOM)

    def _set_connected_state(self, connected: bool):
        self.connected = connected
        self.connect_btn.config(state=tk.DISABLED if connected else tk.NORMAL)
        self.disconnect_btn.config(state=tk.NORMAL if connected else tk.DISABLED)
        self.start_btn.config(state=tk.NORMAL if connected else tk.DISABLED)
        self.poll_btn.config(state=tk.NORMAL if connected else tk.DISABLED)
        self.stats_btn.config(state=tk.NORMAL if connected else tk.DISABLED)
        self.export_btn.config(state=tk.NORMAL if connected else tk.DISABLED)
        self.status_var.set(f"Connected to {self.descriptor.port}" if connected else "Disconnected")

    def connect(self):
        if self.connected:
            return
        port = self.port_var.get()
        baud = int(self.baud_var.get())
        timeout = getattr(config, "TIMEOUT", 1.0)
        self.descriptor = CCTalkBusDescriptor(port=port, baudrate=baud, timeout=timeout)
        ok = self.descriptor.connect()
        if not ok:
            messagebox.showerror("Connection failed", f"Could not open {port}")
            return
        self._set_connected_state(True)
        self._log(f"Connected to {port} @ {baud}")

    def disconnect(self):
        if not self.connected or not self.descriptor:
            return
        self.stop_monitor()
        try:
            self.descriptor.disconnect()
        except Exception:
            pass
        self.descriptor = None
        self._set_connected_state(False)
        self._log("Disconnected")

    def start_monitor(self):
        if not self.connected or not self.descriptor or self.monitoring:
            return
        self.monitor_stop.clear()
        self.monitoring = True
        self.monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self.monitor_thread.start()
        self.start_btn.config(state=tk.DISABLED)
        self.stop_btn.config(state=tk.NORMAL)
        self._log("Monitoring started")

    def stop_monitor(self):
        if not self.monitoring:
            return
        self.monitor_stop.set()
        if self.monitor_thread:
            self.monitor_thread.join(timeout=2.0)
        self.monitoring = False
        self.monitor_thread = None
        self.start_btn.config(state=tk.NORMAL)
        self.stop_btn.config(state=tk.DISABLED)
        self._log("Monitoring stopped")

    def _monitor_loop(self):
        # capture frames from descriptor.receive_frame()
        while not self.monitor_stop.is_set():
            try:
                frame = None
                if self.descriptor:
                    frame = self.descriptor.receive_frame()
                if frame:
                    ts = time.time()
                    self.captures.append((ts, frame))
                    self._log_frame(ts, frame)
                else:
                    # small sleep to avoid busy loop when no data
                    time.sleep(0.05)
            except Exception as e:
                self._log(f"Monitor error: {e}")
                time.sleep(0.2)

    def poll_device(self):
        if not self.connected or not self.descriptor:
            return
        # Ask user for destination and poll once
        dest = self._ask_int("Poll Destination", "Enter destination address (0-255):", default=1)
        if dest is None:
            return
        try:
            resp = self.descriptor.poll_device(dest)
            if resp:
                ts = time.time()
                self.captures.append((ts, resp))
                self._log_frame(ts, resp)
                messagebox.showinfo("Poll", "Poll replied and captured.")
            else:
                messagebox.showinfo("Poll", "No reply received.")
        except Exception as e:
            messagebox.showerror("Poll failed", str(e))

    def show_stats(self):
        if not self.captures:
            messagebox.showinfo("Statistics", "No frames captured")
            return
        total = len(self.captures)
        by_dest = {}
        for _, f in self.captures:
            by_dest[f.destination] = by_dest.get(f.destination, 0) + 1
        lines = [f"Total frames: {total}", ""]
        lines.append("By destination:")
        for d, c in sorted(by_dest.items()):
            lines.append(f"  {d}: {c}")
        messagebox.showinfo("Statistics", "\n".join(lines))

    def export_csv(self):
        if not self.captures:
            messagebox.showinfo("Export", "No captured frames to export")
            return
        path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV files", "*.csv")], initialfile="captures.csv")
        if not path:
            return
        try:
            with open(path, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(["timestamp", "destination", "length", "header", "data", "checksum"])
                for ts, fr in self.captures:
                    writer.writerow([ts, fr.destination, fr.length, fr.header, " ".join(map(str, fr.data)), fr.checksum])
            messagebox.showinfo("Success", f"Exported to {path}")
        except Exception as e:
            messagebox.showerror("Export failed", str(e))

    def _log(self, text: str):
        now = time.strftime("%H:%M:%S")
        self.log_box.insert("end", f"[{now}] {text}\n")
        self.log_box.see("end")

    def _log_frame(self, ts: float, f):
        timestr = time.strftime("%H:%M:%S", time.localtime(ts))
        data_str = " ".join(f"{b:02X}" for b in f.data) if getattr(f, "data", None) else ""
        self.log_box.insert("end", f"[{timestr}] Frame Dst={f.destination} Len={f.length} Hdr={f.header} Data={data_str} Chk={f.checksum}\n")
        self.log_box.see("end")

    def _ask_int(self, title: str, prompt: str, default: int = 0):
        # simple prompt window for integer input
        dlg = tk.Toplevel(self.root)
        dlg.title(title)
        dlg.transient(self.root)
        dlg.grab_set()
        ttk.Label(dlg, text=prompt).pack(padx=10, pady=(10, 0))
        v = tk.StringVar(value=str(default))
        ent = ttk.Entry(dlg, textvariable=v)
        ent.pack(padx=10, pady=6)
        result = {"value": None}

        def on_ok():
            try:
                result["value"] = int(v.get())
            except Exception:
                result["value"] = None
            dlg.destroy()

        def on_cancel():
            dlg.destroy()

        btns = ttk.Frame(dlg)
        btns.pack(pady=(0, 10))
        ttk.Button(btns, text="OK", command=on_ok).pack(side=tk.LEFT, padx=5)
        ttk.Button(btns, text="Cancel", command=on_cancel).pack(side=tk.LEFT, padx=5)
        ent.focus_set()
        self.root.wait_window(dlg)
