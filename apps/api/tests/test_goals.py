import datetime as dt

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.models import Activity
from app.services.activity_parser import _power_seconds, parse_fit
from app.services.goals import is_hard_run
from app.services.plan_parser import parse_workout, parse_workouts
from tests.factories import Sport, build_fit

START = dt.datetime(2026, 11, 17, 9, tzinfo=dt.UTC)
VO2 = (
    "1. Aquecimento\n2.00 km @ 05:44-06:23 min/km\n"
    "2. Repeat 2 times\n"
    "   1. Tiro\n1.00 km @ 04:08-04:15 min/km\n"
    "   2. Pausa — Passiva\n2:30 @ 00:00 min/km"
)
EASY = "1. Rodagem\n8.00 km @ 05:19-05:35 min/km"


def _samples(*blocks: tuple[int, float]) -> list[tuple[dt.datetime, float]]:
    watts = [w for seconds, w in blocks for _ in range(seconds)]
    return [(START + dt.timedelta(seconds=i), w) for i, w in enumerate([*watts, 0])]


def test_potencia_constante_conta_todos_os_segundos() -> None:
    assert _power_seconds(_samples((600, 120))) == {120: 600}


def test_pico_curto_nao_vira_tempo_acima_da_zona() -> None:
    seconds = _power_seconds(_samples((300, 120), (2, 250), (300, 120)))

    assert sum(seconds.values()) == 602
    assert max(seconds) <= 129


def test_pausa_nao_conta() -> None:
    first = _samples((60, 120))
    second = [(t + dt.timedelta(minutes=5), w) for t, w in _samples((60, 120))]

    assert sum(_power_seconds(first[:-1] + second).values()) == 59 + 60


def test_separa_rodagem_de_treino_de_qualidade(week_text: str) -> None:
    assert not is_hard_run(parse_workouts(week_text)[0])  # 8 km contínuos
    assert is_hard_run(parse_workout(VO2))
    assert is_hard_run(parse_workout("1. Tempo\n5.00 km @ 04:30 min/km\nZona 4"))


def _post(client: TestClient, day: str, text: str, sport: str = "run") -> None:
    body = {"scheduled_date": day, "text": text, "sport": sport}
    assert client.post("/api/planned-workouts", json=body).status_code == 201


def _upload(client: TestClient, fit: bytes) -> dict:
    return client.post("/api/activities/upload", files=[("files", ("a.fit", fit))]).json()


def test_objetivos_da_semana(client: TestClient, settings: Settings) -> None:
    settings.bike_z2_min_w, settings.bike_z2_max_w = 110, 130
    _post(client, "2026-11-17", VO2)
    _post(client, "2026-11-18", EASY)
    day = dt.timedelta(days=1)
    _upload(
        client,
        build_fit(
            START,
            [(2000, 720, 140), (1000, 250, 170), (90, 150, 140), (1000, 270, 172), (90, 150, 140)],
        ),
    )
    _upload(client, build_fit(START + day, [(8000, 2600, 145)]))
    _upload(
        client,
        build_fit(
            START + 2 * day,
            [(10000, 1200, 130)],
            sport=Sport.CYCLING,
            records=[100] * 300 + [120] * 600 + [160] * 300,
        ),
    )
    _upload(client, build_fit(START + 3 * day, [(10000, 900, 130)], sport=Sport.CYCLING))

    goals = client.get("/api/weeks/2026-11-17").json()["goals"]

    bike = goals["bike"]
    assert bike["below_s"] + bike["in_s"] + bike["above_s"] == 1199
    assert bike["in_s"] == pytest.approx(600, abs=30)
    assert bike["above_s"] == pytest.approx(300, abs=30)
    assert bike["unmeasured_s"] == 900
    assert goals["easy_runs"]["count"] == 1
    assert goals["easy_runs"]["pace_s_per_km"] == 325
    assert goals["easy_runs"]["avg_hr"] == 145
    hard = goals["hard_runs"]
    # O aquecimento não conta como tiro.
    assert (hard["count"], hard["reps"], hard["reps_in_range"], hard["reps_slow"]) == (1, 2, 1, 1)
    assert hard["rep_pace_s_per_km"] == 260
    assert hard["unmeasured"] == 0
    assert "power_seconds" not in client.get("/api/activities").text


def test_sem_faixa_de_z2_nao_calcula(client: TestClient) -> None:
    _upload(client, build_fit(START, [(10000, 900, 130)], sport=Sport.CYCLING, records=[120] * 900))

    assert client.get("/api/weeks/2026-11-17").json()["goals"]["bike"] is None


def test_estatisticas_incluem_semanas_sem_plano(client: TestClient) -> None:
    _upload(client, build_fit(START, [(10000, 900, 130)], sport=Sport.CYCLING))

    assert client.get("/api/stats").json()["weeks"][-1]["actual_duration_s"] == 900


def test_reenviar_completa_a_potencia_de_pedal_antigo(client: TestClient, db: Session) -> None:
    ride = build_fit(START, [(10000, 900, 130)], sport=Sport.CYCLING, records=[120] * 900)
    _upload(client, ride)
    activity = db.query(Activity).one()
    activity.power_seconds = None  # como foi importado antes desta versão
    db.commit()

    assert _upload(client, ride)["skipped"] == ["a.fit"]

    db.expire_all()
    assert db.query(Activity).one().power_seconds == {"120": 899}


def test_fit_sem_potencia_fica_marcado_como_lido() -> None:
    assert parse_fit(build_fit(START, [(1000, 300, 150)])).power_seconds == {}


def test_faixa_de_z2_exige_os_dois_valores() -> None:
    assert Settings(_env_file=None, bike_z2_min_w="", bike_z2_max_w="").bike_z2 is None
    for low, high in ((110, None), (130, 110)):
        with pytest.raises(ValidationError, match="BIKE_Z2"):
            Settings(_env_file=None, bike_z2_min_w=low, bike_z2_max_w=high)
