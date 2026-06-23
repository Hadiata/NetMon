import subprocess
import re
import platform
import time
import socket
import sys
from src.models.ping_result import PingResult
from loguru import logger
from PySide6.QtCore import QSettings

def icmp_ping(address: str, timeout: float = 2.0) -> PingResult:
    timestamp = time.time()
    if platform.system().lower() == 'windows':
        cmd = ['ping', '-n', '1', '-w', str(int(timeout * 1000)), address]
    else:
        cmd = ['ping', '-c', '1', '-W', str(int(timeout)), address]

    # Hide console window on Windows
    creationflags = subprocess.CREATE_NO_WINDOW if sys.platform == 'win32' else 0

    try:
        proc = subprocess.run(cmd, capture_output=True, text=True,
                              timeout=timeout + 3, creationflags=creationflags)
        if proc.returncode == 0:
            if platform.system().lower() == 'windows':
                match = re.search(r'Average = (\d+)ms', proc.stdout)
                rtt = float(match.group(1)) if match else 0.0
            else:
                match = re.search(r'time=(\d+\.?\d+) ms', proc.stdout)
                rtt = float(match.group(1)) if match else 0.0
            return PingResult(success=True, timestamp=timestamp, rtt=rtt, timeout=False)
        else:
            error = proc.stderr.strip() or proc.stdout.strip()
            if "timed out" not in error.lower():
                logger.warning(f"ICMP ping to {address} failed: {error}")
            return PingResult(success=False, timestamp=timestamp, timeout=False, error=error)
    except subprocess.TimeoutExpired:
        return PingResult(success=False, timestamp=timestamp, timeout=True, error="Timeout")
    except Exception as e:
        logger.error(f"ICMP ping error: {e}")
        return PingResult(success=False, timestamp=timestamp, error=str(e))

def tcp_ping(address: str, port: int = 80, timeout: float = 2.0) -> PingResult:
    timestamp = time.time()
    settings = QSettings("NetMon", "Proxy")
    use_proxy = settings.value("enabled", False, type=bool)

    if use_proxy:
        proxy_host = settings.value("host", "")
        proxy_port = int(settings.value("port", 8080))
        proxy_user = settings.value("username", "") or None
        proxy_pass = settings.value("password", "") or None
        if proxy_host:
            try:
                from src.services.proxy import create_proxy_tunnel
                sock = create_proxy_tunnel(proxy_host, proxy_port, address, port,
                                           timeout=timeout,
                                           username=proxy_user, password=proxy_pass)
                request = f"GET / HTTP/1.0\r\nHost: {address}\r\nConnection: close\r\n\r\n"
                sock.sendall(request.encode())
                sock.settimeout(timeout)
                sock.recv(1)
                rtt = (time.time() - timestamp) * 1000.0
                sock.close()
                return PingResult(success=True, timestamp=timestamp, rtt=rtt, timeout=False)
            except Exception as e:
                logger.debug(f"Proxy TCP ping to {address}:{port} failed: {e}")
                return PingResult(success=False, timestamp=timestamp, error=str(e))
        else:
            logger.warning("Proxy enabled but no host configured.")
            return PingResult(success=False, timestamp=timestamp, error="Proxy not configured")

    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(timeout)
        start = time.time()
        sock.connect((address, port))
        rtt = (time.time() - start) * 1000.0
        sock.close()
        return PingResult(success=True, timestamp=timestamp, rtt=rtt, timeout=False)
    except socket.timeout:
        return PingResult(success=False, timestamp=timestamp, timeout=True, error="Timeout")
    except OSError as e:
        logger.warning(f"TCP ping to {address}:{port} failed: {e}")
        return PingResult(success=False, timestamp=timestamp, error=str(e))