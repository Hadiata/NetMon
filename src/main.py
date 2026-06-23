import sys
import signal
from PySide6.QtWidgets import QApplication
from src.database.db_manager import DatabaseManager
from src.monitoring.target_manager import TargetManager
from src.monitoring.monitor import NetworkMonitor
from src.ui.main_window import MainWindow, MonitorWorker
from src.logging_sys.logger import setup_logger

def main():
    app = QApplication(sys.argv)
    app.setApplicationName("NetMon")
    setup_logger()

    db = DatabaseManager("netmon.db")
    db.initialize_sync()
    target_mgr = TargetManager(db)
    target_mgr.load_targets_sync()

    monitor = NetworkMonitor(target_mgr)
    window = MainWindow(monitor, target_mgr)
    worker = MonitorWorker(monitor)
    monitor.worker = worker
    window.connect_worker()

    def cleanup():
        worker.stop()
    app.aboutToQuit.connect(cleanup)

    worker.start()
    window.show()

    def sigint_handler(*args):
        print("\nShutting down...")
        app.quit()
    signal.signal(signal.SIGINT, sigint_handler)

    sys.exit(app.exec())

if __name__ == "__main__":
    main()