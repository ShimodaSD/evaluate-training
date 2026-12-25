"""Cliente mínimo da Garmin Connect Personal API.

Referência: https://github.com/garmin/connect-personal-api-python
A chave pessoal é trocada por um token Bearer (JWT válido por 24 h). A troca
leva ~2 s, então o token fica em memória por 23 h e é renovado se a Garmin o recusar.
"""

from __future__ import annotations

import datetime as dt
import io
import logging
import time
import zipfile
from typing import Any

import httpx

TOKEN_PATH = "/personalapitoken-service/personal-api/personal-api-key/token"
SEARCH_PATH = "/activitylist-service/activities/search/activities"
DOWNLOAD_PATH = "/download-service/files/activity/{activity_id}"
PAGE_SIZE = 100
TOKEN_TTL_S = 23 * 3600
# Mesmo teto do upload manual: um ZIP pequeno pode descompactar em gigabytes.
MAX_FIT_BYTES = 25 * 1024 * 1024

# shortcut: cache por processo; com vários workers cada um troca a chave uma vez por dia.
_tokens: dict[tuple[str, str], tuple[str, float]] = {}

log = logging.getLogger("app.garmin")


class GarminError(RuntimeError):
    pass


class GarminAuthError(GarminError):
    pass


class GarminClient:
    def __init__(self, api_key: str, base_url: str, transport: httpx.BaseTransport | None = None):
        self._api_key = api_key
        self._cache_key = (base_url, api_key)
        self._http = httpx.Client(base_url=base_url, timeout=30, transport=transport)

    def __enter__(self) -> GarminClient:
        cached = _tokens.get(self._cache_key)
        if cached and cached[1] > time.monotonic():
            self._http.headers["Authorization"] = f"Bearer {cached[0]}"
        else:
            self._authenticate()
        return self

    def _authenticate(self) -> None:
        self._http.headers.pop("Authorization", None)
        token = self._send(
            "POST",
            TOKEN_PATH,
            headers={"Accept": "*/*", "Authorization": f"ApiKey {self._api_key}"},
        ).text.strip()
        if not token:
            raise GarminError("a Garmin não devolveu um token de acesso")
        _tokens[self._cache_key] = (token, time.monotonic() + TOKEN_TTL_S)
        self._http.headers["Authorization"] = f"Bearer {token}"

    def __exit__(self, *exc_info: object) -> None:
        self._http.close()

    def search_activities(self, start: dt.date, end: dt.date) -> list[dict]:
        activities: list[dict] = []
        while True:
            params = {
                "start": len(activities),
                "limit": PAGE_SIZE,
                "startDate": start.isoformat(),
                "endDate": end.isoformat(),
            }
            page = self._request("GET", SEARCH_PATH, params=params).json() or []
            activities.extend(page)
            if len(page) < PAGE_SIZE:
                return activities

    def download_fit(self, activity_id: int | str) -> bytes:
        """Baixa o arquivo original (ZIP) e devolve o FIT de dentro dele."""
        content = self._request(
            "GET",
            DOWNLOAD_PATH.format(activity_id=int(activity_id)),
            headers={"Accept": "*/*"},  # a Garmin responde 406 a tipos específicos
        ).content
        try:
            with zipfile.ZipFile(io.BytesIO(content)) as archive:
                name = next(n for n in archive.namelist() if n.lower().endswith(".fit"))
                # Lê até o teto + 1 em vez de confiar no tamanho declarado no ZIP.
                with archive.open(name) as member:
                    fit = member.read(MAX_FIT_BYTES + 1)
        except (zipfile.BadZipFile, StopIteration) as exc:
            raise GarminError(f"arquivo da atividade {activity_id} sem FIT") from exc
        if len(fit) > MAX_FIT_BYTES:
            raise GarminError(f"FIT da atividade {activity_id} maior que 25 MB")
        return fit

    def get_json(self, path: str, params: dict[str, str] | None = None) -> Any:
        """GET genérico; corpo vazio vira None (a Garmin responde assim sem dados)."""
        response = self._request("GET", path, params=params, headers={"Accept": "application/json"})
        return response.json() if response.content else None

    def _request(self, method: str, path: str, **kwargs) -> httpx.Response:
        try:
            return self._send(method, path, **kwargs)
        except GarminAuthError:
            # Token em cache revogado ou expirado antes da hora: troca a chave de novo, uma vez.
            if _tokens.pop(self._cache_key, None) is None:
                raise
        self._authenticate()
        return self._send(method, path, **kwargs)

    def _send(self, method: str, path: str, **kwargs) -> httpx.Response:
        try:
            response = self._http.request(method, path, **kwargs)
        except httpx.HTTPError as exc:
            raise GarminError(f"falha de conexão com a Garmin: {exc}") from exc
        if response.is_error:
            log.warning(
                "Garmin %s %s respondeu %s: %s",
                method,
                path,
                response.status_code,
                # Curto: o bastante para a mensagem de erro, sem guardar dados de saúde no log.
                response.text[:300],
            )
        if response.status_code in (401, 403):
            raise GarminAuthError("chave da Garmin inválida ou expirada (GARMIN_PERSONAL_API_KEY)")
        if response.is_error:
            raise GarminError(f"a Garmin respondeu {response.status_code} em {path}")
        return response
