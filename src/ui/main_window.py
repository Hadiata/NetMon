import sys
import time
import threading
from PySide6.QtCore import Qt, Signal, Slot, QThread, QSettings
from PySide6.QtWidgets import (QMainWindow, QDockWidget, QTabWidget,
                               QMenuBar, QStatusBar)
from PySide6.QtGui import QAction
from src.monitoring.monitor import NetworkMonitor
from src.monitoring.target_manager import TargetManager
from src.ui.ping_panel import PingPanel
from src.ui.multi_target_panel import MultiTargetPanel
from src.ui.traceroute_panel import TraceroutePanel
from src.ui.settings_dialog import SettingsDialog
from src.ui.styles import apply_theme
from src.models.ping_result import PingResult
from src.models.target import Target
from src.version import __version__


class MonitorWorker(QThread):
    ping_result_signal = Signal(int, object)

    def __init__(self, monitor: NetworkMonitor):
        super().__init__()
        self.monitor = monitor
        self._running = False
        self._pause_event = threading.Event()
        self._pause_event.set()
        self._pause_start_time = None
        self._total_pause_offset = 0.0

    def pause(self):
        if self._pause_start_time is None:
            self._pause_start_time = time.time()
        self._pause_event.clear()

    def resume(self):
        if self._pause_start_time is not None:
            duration = time.time() - self._pause_start_time
            self._total_pause_offset += duration
            self._pause_start_time = None
        self._pause_event.set()

    def reset_pause_offset(self):
        self._total_pause_offset = 0.0

    def run(self):
        print("[WORKER] Thread started")
        self._running = True
        self.monitor.start()
        while self._running:
            self._pause_event.wait()
            start = time.time()
            pinged = self.monitor.tick()
            elapsed = time.time() - start
            sleep_time = max(0.0, 0.05 - elapsed)
            if not pinged:
                sleep_time = max(sleep_time, 0.1)
            time.sleep(sleep_time)

    def stop(self):
        print("[WORKER] Stopping...")
        self._running = False
        self._pause_event.set()
        self.monitor.stop()
        self.quit()
        if not self.wait(3000):
            self.terminate()
            self.wait()

    def connect_monitor_signal(self, slot):
        def _adjusted(target: Target, result: PingResult):
            adjusted = PingResult(
                target_id=result.target_id,
                timestamp=result.timestamp - self._total_pause_offset,
                success=result.success,
                rtt=result.rtt,
                timeout=result.timeout,
                error=result.error
            )
            self.ping_result_signal.emit(target.id, adjusted)
        self.monitor.ping_ready.connect(_adjusted)


class MainWindow(QMainWindow):
    def __init__(self, monitor: NetworkMonitor, target_manager: TargetManager,
                 threshold_mgr=None, settings=None):
        super().__init__()
        self.monitor = monitor
        self.target_manager = target_manager
        self.settings = QSettings("NetMon", "MainWindow")

        self.setWindowTitle(f"NetMon v{__version__}")   # <-- correct place
        apply_theme(self, dark=True)

        self.ping_panel = PingPanel(target_manager, monitor)
        self.multi_panel = MultiTargetPanel(target_manager, monitor)
        self.traceroute_panel = TraceroutePanel(monitor, target_manager)
        self.settings_dialog = SettingsDialog(settings) if settings else None

        self.multi_panel.target_enabled_toggled.connect(self.ping_panel.target_enabled_state_changed)
        self.multi_panel.trace_requested.connect(self.on_trace_requested)

        self.create_dock_widgets()
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.create_menu_bar()

        if self.settings.value("geometry"):
            self.restoreGeometry(self.settings.value("geometry"))
        else:
            self.showMaximized()
        if self.settings.value("windowState"):
            self.restoreState(self.settings.value("windowState"))

    def closeEvent(self, event):
        self.settings.setValue("geometry", self.saveGeometry())
        self.settings.setValue("windowState", self.saveState())
        super().closeEvent(event)

    def connect_worker(self):
        if self.monitor.worker:
            self.monitor.worker.ping_result_signal.connect(self.on_ping_result)
            self.monitor.worker.connect_monitor_signal(self.on_ping_result)

    def create_dock_widgets(self):
        central_tabs = QTabWidget()
        central_tabs.addTab(self.multi_panel, "Targets")
        central_tabs.addTab(self.traceroute_panel, "Traceroute")
        self.setCentralWidget(central_tabs)

        ping_dock = QDockWidget("Live Ping", self)
        ping_dock.setObjectName("PingDock")
        ping_dock.setWidget(self.ping_panel)
        self.addDockWidget(Qt.LeftDockWidgetArea, ping_dock)
        self.resizeDocks([ping_dock], [600], Qt.Horizontal)

    def create_menu_bar(self):
        menubar = self.menuBar()
        file_menu = menubar.addMenu("&File")

        self.pause_action = QAction("Pause", self)
        self.pause_action.setCheckable(True)
        self.pause_action.toggled.connect(self.on_pause_toggled)
        file_menu.addAction(self.pause_action)

        file_menu.addSeparator()

        self.proxy_action = QAction("&Proxy Settings", self)
        self.proxy_action.triggered.connect(self.open_proxy_settings)
        file_menu.addAction(self.proxy_action)

        file_menu.addSeparator()

        if self.settings_dialog:
            file_menu.addAction(QAction("&Settings", self, triggered=self.open_settings))
        file_menu.addAction("Exit", self.close)

    def on_pause_toggled(self, checked):
        worker = self.monitor.worker
        if not worker:
            return
        if checked:
            worker.pause()
            self.pause_action.setText("Resume")
            self.status_bar.showMessage("Monitoring paused")
        else:
            worker.resume()
            self.pause_action.setText("Pause")
            self.status_bar.showMessage("Monitoring resumed")

    def open_proxy_settings(self):
        from src.ui.proxy_dialog import ProxyDialog
        dlg = ProxyDialog(self)
        dlg.exec()

    def open_settings(self):
        if self.settings_dialog:
            self.settings_dialog.exec()

    def on_trace_requested(self, address: str):
        central_tabs = self.centralWidget()
        for i in range(central_tabs.count()):
            if central_tabs.tabText(i) == "Traceroute":
                central_tabs.setCurrentIndex(i)
                break
        self.traceroute_panel.trace_target(address)

    @Slot(int, object)
    def on_ping_result(self, target_id, result):
        self.ping_panel.update_result(target_id, result)
        self.multi_panel.update_mini_dashboard(target_id, result)