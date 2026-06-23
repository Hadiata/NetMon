from dataclasses import dataclass
from enum import Enum
from typing import Optional

class TargetGroup(Enum):
    SERVERS = "Servers"
    ROUTERS = "Routers"
    WEBSITES = "Websites"
    CUSTOM = "Custom"

class PingProtocol(Enum):
    ICMP = "ICMP"
    TCP = "TCP"

@dataclass
class Target:
    id: int = 0
    hostname: str = ""
    address: str = ""
    group: TargetGroup = TargetGroup.CUSTOM
    enabled: bool = True
    ping_rate_ms: int = 1000
    port: int = 80
    protocol: PingProtocol = PingProtocol.ICMP
    notes: str = ""
    resolved_ipv4: Optional[str] = None
    resolved_ipv6: Optional[str] = None