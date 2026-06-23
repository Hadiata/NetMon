import subprocess
import re
import platform
import sys
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout,
                               QPushButton, QTableWidget, QTableWidgetItem,
                               QTextEdit, QHeaderView)
from PySide6.QtCore import Qt, QThread, Signal, Slot
from src.monitoring.target_manager import TargetManager

class TracerouteWorker(QThread):
    result_text = Signal(str)
    hops_ready = Signal(list)

    def __init__(self, address):
        super().__init__()
        self.address = address
        self._running = True

    def stop(self):
        self._running = False

    def run(self):
        if not self._running:
            return
        if platform.system().lower() == 'windows':
            cmd = ['tracert', '-d', '-h', '30', '-w', '2000', self.address]
        else:
            cmd = ['traceroute', '-m', '30', '-w', '2', self.address]

        creationflags = subprocess.CREATE_NO_WINDOW if sys.platform == 'win32' else 0

        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=60,
                                  creationflags=creationflags)
            output = proc.stdout
            self.result_text.emit(output)
            hops = self._parse_tracert(output)
            self.hops_ready.emit(hops)
        except subprocess.TimeoutExpired:
            self.result_text.emit("Traceroute timed out after 60 seconds.")
            self.hops_ready.emit([])
        except Exception as e:
            self.result_text.emit(f"Error: {e}")
            self.hops_ready.emit([])

    def _parse_tracert(self, text: str) -> list:
        hops = []
        lines = text.splitlines()
        for line in lines:
            if not line.strip() or "over a maximum" in line or "Tracing route" in line:
                continue
            match = re.match(r'\s*(\d+)\s+(.*)', line)
            if not match:
                continue
            hop_num = int(match.group(1))
            rest = match.group(2).strip()
            time_matches = re.findall(r'(\*|<1\s*ms|\d+\s*ms)', rest)
            ip_match = re.search(r'(\d+\.\d+\.\d+\.\d+|[a-zA-Z0-9.-]+)\s*$', rest)
            ip = ip_match.group(1) if ip_match else '*'
            rtts = []
            for t in time_matches:
                if t == '*':
                    continue
                if '<1' in t:
                    rtts.append(0.5)
                else:
                    rtts.append(float(t.replace('ms', '').strip()))
            if rtts:
                avg = sum(rtts) / len(rtts)
                min_rtt = min(rtts)
                max_rtt = max(rtts)
            else:
                avg = min_rtt = max_rtt = 0.0
            loss = ((3 - len(rtts)) / 3) * 100
            hops.append({
                'hop': hop_num,
                'ip': ip,
                'rtt_avg': avg,
                'rtt_min': min_rtt,
                'rtt_max': max_rtt,
                'loss': loss
            })
        return hops


class TraceroutePanel(QWidget):
    def __init__(self, monitor=None, target_manager: TargetManager = None):
        super().__init__()
        self.monitor = monitor
        self.target_manager = target_manager
        self.worker = None
        self.setup_ui()

    def setup_ui(self):
        layout = QVBoxLayout(self)

        btn_layout = QHBoxLayout()
        self.stop_btn = QPushButton("Stop")
        self.stop_btn.setEnabled(False)
        self.stop_btn.clicked.connect(self.stop_trace)
        btn_layout.addWidget(self.stop_btn)
        btn_layout.addStretch()
        layout.addLayout(btn_layout)

        self.result_text = QTextEdit()
        self.result_text.setReadOnly(True)
        layout.addWidget(self.result_text)

        self.hop_table = QTableWidget(0, 6)
        self.hop_table.setHorizontalHeaderLabels(
            ["Hop", "IP", "Avg RTT (ms)", "Min", "Max", "Loss %"]
        )
        self.hop_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        layout.addWidget(self.hop_table)

    def trace_target(self, address: str):
        if self.worker:
            self.worker.stop()
            self.worker.wait()
            self.worker = None

        self.stop_btn.setEnabled(True)
        self.result_text.clear()
        self.result_text.append(f"Tracing route to {address}...\n")

        self.worker = TracerouteWorker(address)
        self.worker.result_text.connect(self.on_result_text)
        self.worker.hops_ready.connect(self.on_hops_ready)
        self.worker.finished.connect(self.on_worker_finished)
        self.worker.start()

    def stop_trace(self):
        if self.worker:
            self.worker.stop()
            self.worker.wait()
            self.worker = None
        self.stop_btn.setEnabled(False)

    @Slot(str)
    def on_result_text(self, text):
        self.result_text.append(text)

    @Slot(list)
    def on_hops_ready(self, hops):
        self.hop_table.setRowCount(len(hops))
        for i, hop in enumerate(hops):
            self.hop_table.setItem(i, 0, QTableWidgetItem(str(hop['hop'])))
            self.hop_table.setItem(i, 1, QTableWidgetItem(hop['ip']))
            self.hop_table.setItem(i, 2, QTableWidgetItem(f"{hop['rtt_avg']:.1f}"))
            self.hop_table.setItem(i, 3, QTableWidgetItem(f"{hop['rtt_min']:.1f}"))
            self.hop_table.setItem(i, 4, QTableWidgetItem(f"{hop['rtt_max']:.1f}"))
            self.hop_table.setItem(i, 5, QTableWidgetItem(f"{hop['loss']:.0f}%"))

    @Slot()
    def on_worker_finished(self):
        self.stop_btn.setEnabled(False)
        self.worker = None