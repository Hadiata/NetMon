import numpy as np
from PySide6.QtCore import Slot, Qt, QTimer
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout,
                               QTableWidget, QTableWidgetItem, QLabel,
                               QComboBox, QHeaderView)
from PySide6.QtGui import QColor, QPixmap
from src.charts.live_ping_chart import LivePingChart
from src.models.target import Target
from src.monitoring.target_manager import TargetManager
from src.monitoring.monitor import NetworkMonitor
from src.models.ping_result import PingResult

class PingPanel(QWidget):
    CURVE_COLORS = [
        (255, 255, 0), (0, 255, 255), (255, 0, 255),
        (0, 255, 0), (255, 128, 0), (0, 0, 255),
        (255, 0, 0), (128, 0, 128), (0, 128, 128), (128, 128, 0)
    ]

    def __init__(self, target_manager: TargetManager, monitor: NetworkMonitor):
        super().__init__()
        self.target_manager = target_manager
        self.monitor = monitor
        self._color_map = {}
        self._next_color_idx = 0
        self._dirty = False
        self.setup_ui()

        self._update_timer = QTimer(self)
        self._update_timer.timeout.connect(self._do_update)
        self._update_timer.start(100)

    def setup_ui(self):
        layout = QVBoxLayout(self)

        time_layout = QHBoxLayout()
        time_layout.addWidget(QLabel("Time Window:"))
        self.time_combo = QComboBox()
        self.time_combo.addItems(["10s", "20s", "30s", "1min", "2min", "5min", "10min", "All"])
        self.time_combo.setCurrentText("All")
        self.time_combo.currentTextChanged.connect(self.on_time_window_changed)
        time_layout.addWidget(self.time_combo)
        time_layout.addStretch()
        layout.addLayout(time_layout)

        self.chart = LivePingChart()
        layout.addWidget(self.chart)

        self.stats_table = QTableWidget(0, 8)
        self.stats_table.setHorizontalHeaderLabels(
            ["", "Target", "Current (ms)", "Avg (ms)", "Min (ms)", "Max (ms)", "Jitter (ms)", "Loss (%)"]
        )
        self.stats_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Fixed)
        self.stats_table.setColumnWidth(0, 24)
        self.stats_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        for i in range(2, 8):
            self.stats_table.horizontalHeader().setSectionResizeMode(i, QHeaderView.ResizeToContents)
        layout.addWidget(self.stats_table)

    def on_time_window_changed(self, text):
        if text == "All":
            self.chart.set_time_window(None)
        else:
            if "min" in text:
                seconds = int(text.replace("min","")) * 60
            else:
                seconds = int(text.replace("s",""))
            self.chart.set_time_window(seconds)

    @Slot(int, object)
    def update_result(self, target_id: int, result: PingResult):
        target = self.target_manager.get_target(target_id)
        if target is None or not target.enabled:
            return

        if target_id not in self.chart.scatters:
            self._ensure_target_added(target_id)
        self.chart.update_target(target_id, result.timestamp,
                                 result.rtt if result.success else 0.0)
        self._dirty = True

    def target_enabled_state_changed(self, target: Target, enabled: bool):
        if enabled:
            self._ensure_target_added(target.id)
        else:
            self.chart.remove_target(target.id)
        if not self.target_manager.get_all_enabled():
            self.chart.reset_time()
            if self.monitor.worker:
                self.monitor.worker.reset_pause_offset()
        self._dirty = True

    def _ensure_target_added(self, target_id: int):
        if target_id not in self.chart.scatters:
            if target_id not in self._color_map:
                color_idx = self._next_color_idx % len(self.CURVE_COLORS)
                self._color_map[target_id] = self.CURVE_COLORS[color_idx]
                self._next_color_idx += 1
            self.chart.add_target(target_id, self._color_map[target_id])

    def _do_update(self):
        if not self._dirty:
            return
        self._dirty = False
        self.chart.redraw_all()
        self._refresh_stats_table()

    def _refresh_stats_table(self):
        self.stats_table.setRowCount(0)
        for target in self.target_manager.get_all_enabled():
            self._add_target_stats_row(target)

    def _add_target_stats_row(self, target: Target):
        row = self.stats_table.rowCount()
        self.stats_table.insertRow(row)

        color = self._color_map.get(target.id, (128,128,128))
        color_label = QLabel()
        pixmap = QPixmap(16, 16)
        pixmap.fill(QColor(*color))
        color_label.setPixmap(pixmap)
        color_label.setAlignment(Qt.AlignCenter)
        self.stats_table.setCellWidget(row, 0, color_label)

        self.stats_table.setItem(row, 1, QTableWidgetItem(target.hostname))

        hist = list(self.chart._history.get(target.id, []))
        if not hist:
            for col in range(2, 8):
                self.stats_table.setItem(row, col, QTableWidgetItem("-"))
            return

        rtts = [r for t, r in hist if r > 0]
        total = len(hist)
        loss_pct = ((total - len(rtts)) / total) * 100 if total > 0 else 0

        if rtts:
            current = rtts[-1]
            avg = np.mean(rtts)
            min_rtt = np.min(rtts)
            max_rtt = np.max(rtts)
            jitter = np.std(rtts, ddof=1) if len(rtts) > 1 else 0.0
        else:
            current = avg = min_rtt = max_rtt = jitter = 0.0

        self.stats_table.setItem(row, 2, QTableWidgetItem(f"{current:.1f}"))
        self.stats_table.setItem(row, 3, QTableWidgetItem(f"{avg:.1f}"))
        self.stats_table.setItem(row, 4, QTableWidgetItem(f"{min_rtt:.1f}"))
        self.stats_table.setItem(row, 5, QTableWidgetItem(f"{max_rtt:.1f}"))
        self.stats_table.setItem(row, 6, QTableWidgetItem(f"{jitter:.1f}"))
        self.stats_table.setItem(row, 7, QTableWidgetItem(f"{loss_pct:.1f}"))