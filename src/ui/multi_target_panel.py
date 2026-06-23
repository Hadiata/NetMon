import numpy as np
from collections import defaultdict, deque
from PySide6.QtCore import Signal, Slot
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout,
                               QPushButton, QTableWidget, QTableWidgetItem,
                               QHeaderView, QCheckBox, QLabel, QFrame, QMessageBox)
from src.monitoring.target_manager import TargetManager
from src.monitoring.monitor import NetworkMonitor
from src.ui.add_target_dialog import AddTargetDialog
from src.models.target import Target, TargetGroup, PingProtocol

class MultiTargetPanel(QWidget):
    target_enabled_toggled = Signal(Target, bool)
    trace_requested = Signal(str)

    def __init__(self, target_manager: TargetManager, monitor: NetworkMonitor):
        super().__init__()
        self.target_manager = target_manager
        self.monitor = monitor
        self._last_results = defaultdict(lambda: deque(maxlen=1))
        self._ping_history = defaultdict(lambda: deque(maxlen=10))
        self.setup_ui()
        self.refresh_table()

    def setup_ui(self):
        layout = QVBoxLayout(self)

        btn_layout = QHBoxLayout()
        self.add_btn = QPushButton("Add Target")
        self.add_btn.clicked.connect(self.add_target)
        self.edit_btn = QPushButton("Edit Selected")
        self.edit_btn.clicked.connect(self.edit_target)
        self.remove_btn = QPushButton("Remove Selected")
        self.remove_btn.clicked.connect(self.remove_target)
        self.trace_btn = QPushButton("Traceroute Selected")
        self.trace_btn.clicked.connect(self.trace_selected)
        btn_layout.addWidget(self.add_btn)
        btn_layout.addWidget(self.edit_btn)
        btn_layout.addWidget(self.remove_btn)
        btn_layout.addWidget(self.trace_btn)
        layout.addLayout(btn_layout)

        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(
            ["Enabled", "Hostname", "Address", "Port", "Protocol"]
        )
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        layout.addWidget(self.table)

        dash_frame = QFrame()
        dash_frame.setFrameShape(QFrame.StyledPanel)
        dash_layout = QHBoxLayout(dash_frame)
        self.health_label = QLabel("Health: --")
        self.avg_latency_label = QLabel("Avg Latency: --")
        self.worst_label = QLabel("Worst: --")
        self.top_loss_label = QLabel("Top Loss: --")
        dash_layout.addWidget(self.health_label)
        dash_layout.addWidget(self.avg_latency_label)
        dash_layout.addWidget(self.worst_label)
        dash_layout.addWidget(self.top_loss_label)
        dash_layout.addStretch()
        layout.addWidget(dash_frame)

    def refresh_table(self):
        self.table.setRowCount(0)
        for tid, t in self.target_manager.targets.items():
            self._add_row(t)

    def _add_row(self, target):
        row = self.table.rowCount()
        self.table.insertRow(row)

        chk = QCheckBox()
        chk.setChecked(target.enabled)
        chk.stateChanged.connect(lambda state, t=target: self.toggle_enabled(t, state))
        self.table.setCellWidget(row, 0, chk)

        self.table.setItem(row, 1, QTableWidgetItem(target.hostname))
        self.table.setItem(row, 2, QTableWidgetItem(target.address))
        port_str = str(target.port) if target.protocol == PingProtocol.TCP else "-"
        self.table.setItem(row, 3, QTableWidgetItem(port_str))
        self.table.setItem(row, 4, QTableWidgetItem(target.protocol.value))

        self.table.item(row, 1).setData(1, target.id)

    def add_target(self):
        dlg = AddTargetDialog(self)
        if dlg.exec():
            hostname, address, protocol, port = dlg.get_values()
            if not hostname or not address:
                return
            target = self.target_manager.add_target(hostname, address, TargetGroup.CUSTOM,
                                                    port, 1000, protocol)
            self._add_row(target)
            self.target_enabled_toggled.emit(target, True)

    def edit_target(self):
        row = self.table.currentRow()
        if row < 0:
            return
        item = self.table.item(row, 1)
        if not item:
            return
        tid = item.data(1)
        target = self.target_manager.get_target(tid)
        if not target:
            return
        dlg = AddTargetDialog(self, edit_mode=True)
        dlg.set_values(target.hostname, target.address,
                       target.protocol.value, target.port)
        if dlg.exec():
            hostname, address, protocol, port = dlg.get_values()
            self.target_manager.update_target(tid, hostname, address, protocol, port)
            self.table.item(row, 1).setText(hostname)
            self.table.item(row, 2).setText(address)
            port_str = str(port) if protocol == "TCP" else "-"
            self.table.item(row, 3).setText(port_str)
            self.table.item(row, 4).setText(protocol)

    def remove_target(self):
        row = self.table.currentRow()
        if row < 0:
            return
        item = self.table.item(row, 1)
        if item:
            tid = item.data(1)
            target = self.target_manager.get_target(tid)
            self.target_manager.delete_target(tid)
            self.table.removeRow(row)
            if target:
                self.target_enabled_toggled.emit(target, False)
                self._ping_history.pop(tid, None)

    def toggle_enabled(self, target, state):
        target.enabled = bool(state)
        c = self.target_manager.db.conn
        c.execute("UPDATE targets SET enabled=? WHERE id=?", (int(target.enabled), target.id))
        c.commit()
        self.target_enabled_toggled.emit(target, target.enabled)
        if not target.enabled:
            self._ping_history.pop(target.id, None)

    def trace_selected(self):
        row = self.table.currentRow()
        if row < 0:
            QMessageBox.information(self, "No Selection", "Please select a target first.")
            return
        item = self.table.item(row, 2)
        if item:
            address = item.text()
            self.trace_requested.emit(address)

    def update_mini_dashboard(self, target_id: int, result):
        self._ping_history[target_id].append(result)
        enabled = self.target_manager.get_all_enabled()
        total = len(enabled)
        online = 0
        latencies = []
        worst_target = None
        worst_rtt = -1
        max_loss = 0
        max_loss_target = None

        for t in enabled:
            history = list(self._ping_history.get(t.id, []))
            if not history:
                continue
            latest = history[-1]
            if latest.success:
                online += 1
                rtt = latest.rtt
                latencies.append(rtt)
                if rtt > worst_rtt:
                    worst_rtt = rtt
                    worst_target = t.hostname
            total_pings = len(history)
            lost = sum(1 for r in history if not r.success)
            loss_pct = (lost / total_pings) * 100
            if loss_pct > max_loss:
                max_loss = loss_pct
                max_loss_target = t.hostname

        health_pct = (online / total * 100) if total else 0
        avg_lat = np.mean(latencies) if latencies else 0

        self.health_label.setText(f"Health: {health_pct:.0f}% ({online}/{total})")
        self.avg_latency_label.setText(f"Avg Latency: {avg_lat:.1f} ms")
        if worst_target:
            self.worst_label.setText(f"Worst: {worst_target} ({worst_rtt:.1f} ms)")
        else:
            self.worst_label.setText("Worst: --")
        if max_loss_target:
            self.top_loss_label.setText(f"Top Loss: {max_loss_target} ({max_loss:.1f}%)")
        else:
            self.top_loss_label.setText("Top Loss: --")