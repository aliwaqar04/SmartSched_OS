"""Plain data classes shared by the visualizer. No scheduling logic lives here."""
from dataclasses import dataclass, field
from typing import Dict, List

IDLE = "IDLE"
CONTEXT_SWITCH = "CS"


@dataclass
class Process:
    pid: str
    arrival: int
    burst: int
    priority: int = 0


@dataclass
class Segment:
    pid: str
    start: int
    end: int

    @property
    def duration(self) -> int:
        return self.end - self.start


@dataclass
class ScheduleResult:
    """One simulation result, exactly as reported by the C engine."""
    algorithm: str
    processes: List[Process]
    segments: List[Segment]
    completion: Dict[str, int]
    first_start: Dict[str, int]
    context_switches: int
    table: List[dict] = field(default_factory=list)      # per-process metrics from C
    metrics: dict = field(default_factory=dict)          # summary metrics from C
    notes: List[str] = field(default_factory=list)
