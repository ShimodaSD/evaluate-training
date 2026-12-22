import datetime as dt

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.models import Activity
from app.schemas.progress import HrMax, RaceEffort
from app.services.activity_parser import parse_fit
from app.services.race import find_limiter, marathon_time, predict, riegel
from app.services.zones import build_zones, estimate_bike
from tests.factories import Sport, build_fit

START = dt.datetime(2026, 11, 17, 9, tzinfo=dt.UTC)
TODAY = dt.date(2026, 12, 22)
HR_MAX = HrMax(run_bpm=186, bike_bpm=180, observed_on=None)


def _ride(*watts: int) -> list[tuple[float, float]]:
    """FC = 80 + 0,5 x potência."""
    return [(w, 80 + 0.5 * w) for w in watts]


def _activity(db: Session, day: dt.date, sport: str = "run", **fields) -> Activity:
    start = dt.datetime.combine(day, dt.time(9), tzinfo=dt.UTC)
    values = {"distance_m": 10000, "duration_s": 3000, "laps": [], **fields}
    activity = Activity(source="upload", start_time=start, activity_date=day, sport=sport, **values)
    db.add(activity)
    db.commit()
    return activity


# ------------------------------------------------------------------ leitura do FIT


def test_blocos_so_contam_potencia_estavel() -> None:
    watts = [100] * 240 + [120] * 60 + [170] * 60 + [140] * 300
    hrs = [120] * 180 + [130] * 60 + [150] * 420
    fit = build_fit(START, [(1, 660, 130)], sport=Sport.CYCLING, records=watts, hrs=hrs)

    # A FC é a do último dos 4 minutos; os minutos em que a potência muda ficam fora.
    assert parse_fit(fit).hr_power_blocks == [(0, 100, 130), (6, 140, 150)]


def test_melhor_trecho_com_fc() -> None:
    fit = build_fit(START, [(4000, 1000, 170)], hrs=[170] * 1001, speed_ms=4)

    assert parse_fit(fit).best_efforts == {3000: (750, 170)}


def test_ignora_trecho_impossivel_do_gps() -> None:
    fit = build_fit(START, [(4000, 400, 170)], hrs=[170] * 401, speed_ms=10)

    assert parse_fit(fit).best_efforts == {}


# ------------------------------------------------------------------ Z2 da bike


def test_estima_a_z2_pela_reta_de_fc_e_potencia() -> None:
    result = estimate_bike([_ride(80, 100, 120), _ride(90, 110, 130), _ride(100, 140)], HR_MAX)

    # 72,3% e 81,4% de 180 bpm na reta; margem de 3,9% de 180 / 0,5.
    assert (result.status, result.min_w, result.max_w, result.margin_w) == ("ready", 100, 133, 14)


def test_nao_extrapola_quando_a_fc_nao_chegou_ao_teto() -> None:
    result = estimate_bike([_ride(80, 90, 100), _ride(85, 95, 105), _ride(80, 110)], HR_MAX)

    assert result.status == "needs_harder"
    assert (result.top_bpm, result.highest_bpm, result.max_w) == (147, 135, None)


@pytest.mark.parametrize(
    "rides",
    [
        [],
        [_ride(80, 90, 100, 110, 120, 130, 140, 150)],  # um pedal só
        [_ride(*[120] * 4)] * 3,  # sempre a mesma potência
        [[(w, 200 - w / 2) for w in (100, 120, 140)]] * 3,  # FC cai com a potência
    ],
)
def test_sem_dados_suficientes_nao_sugere(rides: list) -> None:
    assert estimate_bike(rides, HR_MAX).status == "needs_data"


def test_reta_ruidosa_nao_vira_sugestao() -> None:
    ride = [(100, 120), (100, 160), (130, 125), (130, 163)]

    assert estimate_bike([ride] * 3, HR_MAX).status == "noisy"


def test_evolucao_compara_watts_na_mesma_fc(db: Session) -> None:
    def blocks(gain: int) -> list:
        return [[4 * i, w + gain, 80 + 0.5 * w] for i, w in enumerate((90, 110, 130))]

    for day in (1, 8, 15):
        _activity(db, dt.date(2026, 12, day), "bike", hr_power_blocks=blocks(0))
    # Em setembro fazia 10 W a menos na mesma FC; o trecho depois dos 30 min não conta.
    _activity(db, dt.date(2026, 9, 1), "bike", hr_power_blocks=[*blocks(-10), [40, 100, 190]])

    report = build_zones(db, TODAY, None)

    assert report.reference_bpm == 135
    assert [(p.month.month, p.watts) for p in report.progress] == [(9, 100), (12, 110)]


def test_confirmar_a_faixa_vale_mais_que_o_env(client: TestClient, settings: Settings) -> None:
    settings.bike_z2_min_w, settings.bike_z2_max_w = 90, 100
    assert client.get("/api/zones").json()["bike_z2"] == [90, 100]
    ride = build_fit(START, [(1, 900, 130)], sport=Sport.CYCLING, records=[120] * 900)
    client.post("/api/activities/upload", files=[("files", ("a.fit", ride))])

    assert client.put("/api/zones/bike-z2", json={"min_w": 130, "max_w": 110}).status_code == 422
    assert client.put("/api/zones/bike-z2", json={"min_w": 110, "max_w": 130}).status_code == 204

    assert client.get("/api/zones").json()["bike_z2"] == [110, 130]
    bike = client.get("/api/weeks/2026-11-17").json()["goals"]["bike"]
    assert (bike["z2_min_w"], bike["in_s"]) == (110, 899)
    assert client.get("/api/stats").json()["weeks"][-1]["goals"]["bike"]["z2_max_w"] == 130


def test_fc_maxima_observada_ou_informada(client: TestClient, db: Session) -> None:
    assert client.get("/api/zones").json()["hr_max"] is None
    today = dt.date.today()
    _activity(db, today - dt.timedelta(days=2), max_hr=184)
    _activity(db, today - dt.timedelta(days=1), "bike", max_hr=180)  # 186 na escala da corrida

    report = client.get("/api/zones").json()
    assert (report["hr_max"]["run_bpm"], report["hr_max"]["bike_bpm"]) == (186, 180)
    assert report["run"] == {"easy_max_bpm": 146, "hard_min_bpm": 174, "margin_bpm": 10}

    client.put("/api/zones/hr-max", json={"hr_max": 190})
    assert client.get("/api/zones").json()["hr_max"]["run_bpm"] == 190
    client.put("/api/zones/hr-max", json={"hr_max": None})
    assert client.get("/api/zones").json()["hr_max"]["run_bpm"] == 186


# ------------------------------------------------------------------ previsão de prova


def _effort(distance: int, seconds: float, hard: bool = True, day: int = 1) -> RaceEffort:
    return RaceEffort(
        date=dt.date(2026, 12, day), distance_m=distance, duration_s=seconds, hr_pct=92, hard=hard
    )


def test_formulas_publicadas() -> None:
    # 10 km em 50 min: meia em 1:51 por Riegel.
    assert riegel(3000, 10000, 21097) == pytest.approx(6669, abs=2)
    # Meia em 1:45 e 25 milhas por semana: 3:56:42 no modelo 1 (Riegel puro daria 3:40).
    assert marathon_time(riegel(6300, 21097.5, 42195), 25 * 1609.344) == pytest.approx(14202, abs=5)


def test_usa_o_trecho_forte_mais_parecido_com_a_prova() -> None:
    efforts = [_effort(3000, 720), _effort(10000, 2800), _effort(21097, 7500, hard=False)]

    prediction = predict(efforts, 21097, 40000)

    assert prediction.effort.distance_m == 10000
    assert prediction.time_s == round(riegel(2800, 10000, 21097))


def test_sem_trecho_forte_usa_o_mais_rapido_como_piso() -> None:
    prediction = predict([_effort(3000, 900, False), _effort(10000, 3600, False)], 10000, 0)

    assert (prediction.effort.distance_m, prediction.effort.hard) == (3000, False)


def test_maratona_nao_parte_de_3_km() -> None:
    assert predict([_effort(3000, 720)], 42195, 40000) is None


def test_limitador() -> None:
    every_3 = [TODAY - dt.timedelta(days=d) for d in range(84, -1, -3)]

    def kind(efforts: list[RaceEffort], days: list[dt.date] = every_3) -> str | None:
        limiter = find_limiter(efforts, days, TODAY)
        return limiter and limiter.kind

    def pair(k: float) -> list[RaceEffort]:
        return [_effort(5000, 1300, day=1), _effort(10000, 1300 * 2**k, day=8)]

    assert kind(pair(1.12)) == "base"
    assert kind(pair(1.03)) == "speed"
    assert kind(pair(1.07)) == "balanced"
    assert kind([_effort(5000, 1300), _effort(10000, 2600)]) is None  # mesma corrida
    assert kind([]) is None
    paused = find_limiter(pair(1.12), every_3[:-3], TODAY)
    assert (paused.kind, paused.gap_days) == ("consistency", 9)


def test_previsao_pela_api(client: TestClient, db: Session) -> None:
    assert client.get("/api/race").json() == {"race": None, "prediction": None, "limiter": None}
    race = {"distance_m": 10000, "date": "2027-03-14", "goal_s": 3000}
    assert client.put("/api/race", json={**race, "goal_s": 300}).status_code == 422
    assert client.put("/api/race", json={**race, "distance_m": 7000}).status_code == 422
    assert client.put("/api/race", json=race).status_code == 204
    assert client.get("/api/race").json()["prediction"] is None

    day = dt.date.today() - dt.timedelta(days=6)
    _activity(db, day, max_hr=190, best_efforts={"3000": [800, 160], "5000": [1450, 175]})

    report = client.get("/api/race").json()
    assert report["race"] == race
    assert report["prediction"]["effort"] == {
        "date": day.isoformat(),
        "distance_m": 5000,
        "duration_s": 1450,
        "hr_pct": 92,
        "hard": True,
    }
    assert report["prediction"]["time_s"] == round(1450 * 2**1.07)
    assert report["prediction"]["margin_s"] == 299
    assert report["prediction"]["weekly_km"] == 10
