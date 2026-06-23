import socket

def create_proxy_tunnel(proxy_host: str, proxy_port: int,
                        target_host: str, target_port: int,
                        timeout: float = 5.0,
                        username: str = None, password: str = None) -> socket.socket:
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(timeout)
    sock.connect((proxy_host, proxy_port))

    connect_cmd = f"CONNECT {target_host}:{target_port} HTTP/1.0\r\n"
    connect_cmd += f"Host: {target_host}:{target_port}\r\n"
    if username and password:
        import base64
        credentials = base64.b64encode(f"{username}:{password}".encode()).decode()
        connect_cmd += f"Proxy-Authorization: Basic {credentials}\r\n"
    connect_cmd += "\r\n"

    sock.sendall(connect_cmd.encode())

    response = b""
    while b"\r\n\r\n" not in response:
        data = sock.recv(4096)
        if not data:
            raise Exception("Proxy connection closed unexpectedly")
        response += data

    status_line = response.split(b"\r\n")[0].decode()
    if "200" not in status_line:
        raise Exception(f"Proxy CONNECT failed: {status_line}")

    return sock