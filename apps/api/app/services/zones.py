"""Estima a Zona 2 da bike e as faixas de FC da corrida a partir das atividades.

De onde vêm os números:
- Z2 é logo abaixo do primeiro limiar (Sitko et al. 2025, consenso de especialistas,
  https://pubmed.ncbi.nlm.nih.gov/40010355/).
- Na bike, o primeiro limiar ventilatório ficou em 81,4 ± 3,9% da FC máxima e o FatMax em 72,3%
  (Meixner et al. 2025, 50 ciclistas, https://pmc.ncbi.nlm.nih.gov/articles/PMC11986187/).
- Na corrida, 78,6 ± 5,4% e 93,5 ± 3,4% nos dois limiares (homens de nível médio, de um
  estudo com 1.272 pessoas, https://pmc.ncbi.nlm.nih.gov/articles/PMC11829848/).
- FC máxima 6 bpm menor na bike que na corrida (143 triatletas,
  https://pmc.ncbi.nlm.nih.gov/articles/PMC8955092/).
- FC x potência em estágios de 4 min, com a FC do último minuto: protocolo do teste submáximo
  Ekblom-Bak (https://pmc.ncbi.nlm.nih.gov/articles/PMC8670613/).
- A FC sobe com o tempo mesmo abaixo do limiar (https://pmc.ncbi.nlm.nih.gov/articles/PMC8920010/):
  por isso só valem os primeiros 30 min, e a subida da FC não é usada para achar o limiar.

Os limiares variam muito entre pessoas (60 a 90% da FC máxima,
https://pubmed.ncbi.nlm.nih.gov/31479001/): o resultado é uma sugestão a confirmar.
"""

from __future__ import annotations

import datetime as dt
import math
import statistics
from collections import defaultdict

from sqlalchemy import select
from sqlalchemy.orm import Session, undefer

from app.models import Activity
from app.schemas.progress import BikeZ2Estimate, HrMax, MonthPower, RunZones, ZonesReport
from app.services.activities import list_activities
from app.services.profile import get_profile

BIKE_VT1 = 0.814
BIKE_VT1_SD = 0.039
BIKE_FATMAX = 0.723
RUN_VT1 = 0.786
RUN_VT1_SD = 0.054
RUN_VT2 = 0.935
BIKE_HR_MAX_DIFF = 6

# Escolhas nossas, não dos estudos: quanto dado é preciso para confiar na reta.
WINDOW_DAYS = 56
PROGRESS_DAYS = 183
FRESH_MIN = 30
MIN_RIDES = 3
MIN_BLOCKS = 8
MIN_SPREAD_W = 25
MIN_MONTH_BLOCKS = 3
MAX_MARGIN = 0.3

Block = tuple[float, float]  # (watts, bpm)


def find_hr_max(db: Session, today: dt.date) -> HrMax | None:
    """A informada pelo atleta ou a maior do último ano, na escala da corrida."""
    informed = get_profile(db).hr_max
    if informed:
        return HrMax(run_bpm=informed, bike_bpm=informed - BIKE_HR_MAX_DIFF, observed_on=None)
    rows = db.execute(
        select(Activity.sport, Activity.max_hr, Activity.activity_date).where(
            Activity.activity_date > today - dt.timedelta(days=365),
            Activity.max_hr.is_not(None),
            Activity.sport.in_(("run", "bike")),
        )
    ).all()
    if not rows:
        return None
    bpm, day = max((hr + (BIKE_HR_MAX_DIFF if sport == "bike" else 0), d) for sport, hr, d in rows)
    return HrMax(run_bpm=round(bpm), bike_bpm=round(bpm) - BIKE_HR_MAX_DIFF, observed_on=day)


def run_zones(hr_max: HrMax) -> RunZones:
    return RunZones(
        easy_max_bpm=round(RUN_VT1 * hr_max.run_bpm),
        hard_min_bpm=round(RUN_VT2 * hr_max.run_bpm),
        margin_bpm=round(RUN_VT1_SD * hr_max.run_bpm),
    )


def _fit(blocks: list[Block]) -> tuple[float, float] | None:
    """Reta FC = a + b x potência, ou None se os trechos são parecidos demais ou não fazem reta."""
    watts, bpm = zip(*blocks, strict=True) if blocks else ((), ())
    if len(blocks) < MIN_BLOCKS or max(watts) - min(watts) < MIN_SPREAD_W:
        return None
    slope, intercept = statistics.linear_regression(watts, bpm)
    return (slope, intercept) if slope > 0 else None


def estimate_bike(rides: list[list[Block]], hr_max: HrMax) -> BikeZ2Estimate:
    blocks = [b for ride in rides for b in ride]
    counts = {"rides": len(rides), "blocks": len(blocks)}
    fit = _fit(blocks)
    if len(rides) < MIN_RIDES or fit is None:
        return BikeZ2Estimate(status="needs_data", **counts)
    slope, intercept = fit
    top_bpm = BIKE_VT1 * hr_max.bike_bpm
    highest = max(bpm for _, bpm in blocks)
    seen = {**counts, "top_bpm": round(top_bpm), "highest_bpm": round(highest)}
    if highest < top_bpm:
        return BikeZ2Estimate(status="needs_harder", **seen)
    low, high = ((pct * hr_max.bike_bpm - intercept) / slope for pct in (BIKE_FATMAX, BIKE_VT1))
    # Soma a variação do limiar entre pessoas com o erro da reta.
    residual = statistics.pstdev([bpm - (intercept + slope * w) for w, bpm in blocks])
    margin = math.hypot(BIKE_VT1_SD * hr_max.bike_bpm, residual) / slope
    if low <= 0 or margin > MAX_MARGIN * high:
        return BikeZ2Estimate(status="noisy", **seen)
    return BikeZ2Estimate(
        status="ready", min_w=round(low), max_w=round(high), margin_w=round(margin), **seen
    )


def _progress(
    rides: list[tuple[dt.date, list[Block]]], recent: list[Block]
) -> tuple[int | None, list[MonthPower]]:
    """Potência de cada mês na mesma FC, corrigida pela inclinação da reta recente."""
    fit = _fit(recent)
    if fit is None:
        return None, []
    reference = round(statistics.fmean(bpm for _, bpm in recent))
    months: dict[dt.date, list[Block]] = defaultdict(list)
    for day, blocks in rides:
        months[day.replace(day=1)] += blocks
    return reference, [
        MonthPower(
            month=month,
            watts=round(statistics.fmean(w + (reference - bpm) / fit[0] for w, bpm in blocks)),
            blocks=len(blocks),
        )
        for month, blocks in sorted(months.items())
        if len(blocks) >= MIN_MONTH_BLOCKS
    ]


def build_zones(db: Session, today: dt.date, bike_z2: tuple[int, int] | None) -> ZonesReport:
    hr_max = find_hr_max(db, today)
    rides = [
        (a.activity_date, blocks)
        for a in list_activities(
            db,
            today - dt.timedelta(days=PROGRESS_DAYS),
            today,
            [undefer(Activity.hr_power_blocks)],
        )
        if a.sport == "bike"
        and (
            blocks := [(w, bpm) for minute, w, bpm in a.hr_power_blocks or [] if minute < FRESH_MIN]
        )
    ]
    recent = [blocks for day, blocks in rides if day > today - dt.timedelta(days=WINDOW_DAYS)]
    reference, progress = _progress(rides, [b for blocks in recent for b in blocks])
    return ZonesReport(
        hr_max=hr_max,
        bike=estimate_bike(recent, hr_max) if hr_max else None,
        bike_z2=bike_z2,
        run=run_zones(hr_max) if hr_max else None,
        reference_bpm=reference,
        progress=progress,
    )
