from dataclasses import dataclass

@dataclass
class PingResult:
    id: int = 0
    target_id: int = 0
    timestamp: float = 0.0
    success: bool = False
    rtt: float = 0.0
    timeout: bool = False
    error: str = ""