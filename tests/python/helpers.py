from scheduler import Process


def P(*rows):
    """P(("P1",0,5,1), ...) -> list of Process."""
    return [Process(*r) for r in rows]


def gantt(result):
    """Compact Gantt: list of (pid, start, end)."""
    return [(s.pid, s.start, s.end) for s in result.segments]
