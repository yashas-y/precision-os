"""Lab trend computation shared by the API, dashboard, and Lab Analysis Agent."""
from __future__ import annotations

from collections import defaultdict

from app.db.models import LabResult
from app.schemas import LabTrend, LabTrendPoint


def compute_trends(labs: list[LabResult]) -> list[LabTrend]:
    """Group lab results by analyte and derive direction + latest status.

    Direction uses relative change between the first and last of the most
    recent three draws (>7% move = rising/falling) — robust to single-draw
    noise without needing real statistics at MVP scale.
    """
    by_analyte: dict[str, list[LabResult]] = defaultdict(list)
    for lab in labs:
        by_analyte[lab.analyte].append(lab)

    trends: list[LabTrend] = []
    for analyte, series in by_analyte.items():
        series.sort(key=lambda r: r.collected_at)
        latest = series[-1]
        recent = series[-3:]
        direction = "stable"
        if len(recent) >= 2 and recent[0].value != 0:
            change = (recent[-1].value - recent[0].value) / abs(recent[0].value)
            if change > 0.07:
                direction = "rising"
            elif change < -0.07:
                direction = "falling"
        trends.append(LabTrend(
            analyte=analyte,
            display_name=latest.display_name or analyte,
            unit=latest.unit,
            ref_low=latest.ref_low,
            ref_high=latest.ref_high,
            latest_value=latest.value,
            latest_flag=latest.flag,
            direction=direction,
            points=[LabTrendPoint(collected_at=r.collected_at, value=r.value, flag=r.flag) for r in series],
        ))

    # Most clinically interesting first: abnormal, then moving, then the rest.
    def _priority(t: LabTrend) -> tuple[int, int, str]:
        return (0 if t.latest_flag != "normal" else 1,
                0 if t.direction != "stable" else 1,
                t.display_name)

    trends.sort(key=_priority)
    return trends
