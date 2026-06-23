import time
from PySide6.QtCore import QObject, Signal
from src.models.target import Target, PingProtocol
from src.services.pinger import icmp_ping, tcp_ping

class NetworkMonitor(QObject):
    ping_ready = Signal(Target, object)

    def __init__(self, target_manager):
        super().__init__()
        self.target_manager = target_manager
        self._running = False
        self.worker = None

    def start(self):
        self._running = True

    def stop(self):
        self._running = False

    def tick(self) -> bool:
        if not self._running:
            return False
        any_pinged = False
        for target in self.target_manager.get_all_enabled():
            if target.protocol == PingProtocol.TCP:
                result = tcp_ping(target.address, port=target.port, timeout=2.0)
            else:
                result = icmp_ping(target.address, timeout=2.0)
            result.target_id = target.id
            self.ping_ready.emit(target, result)
            any_pinged = True
        return any_pinged