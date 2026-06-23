from dataclasses import dataclass, field
from typing import List

@dataclass
class HopResult:
    hop_number: int
    ip: str
    hostname: str = ""
    rtt: float = 0.0
    packet_loss: float = 0.0

@dataclass
class TracerouteResult:
    id: int = 0
    target_id: int = 0
    timestamp: float = 0.0
    total_hops: int = 0
    hops: List[HopResult] = field(default_factory=list)