"""Extração: baixa os CSVs da ANS para data/raw."""
import logging
from pathlib import Path

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from .config import FONTES, Fonte

log = logging.getLogger(__name__)


def baixar(fonte: Fonte, destino: Path, sessao: requests.Session) -> Path:
    destino.mkdir(parents=True, exist_ok=True)
    final = destino / fonte.arquivo
    parcial = final.with_name(final.name + ".part")
    with sessao.get(fonte.url, stream=True, timeout=60) as resp:
        resp.raise_for_status()
        with parcial.open("wb") as f:
            for bloco in resp.iter_content(1 << 16):
                f.write(bloco)
    # Só troca o arquivo antigo depois que o download terminou.
    parcial.replace(final)
    log.info("baixado %s (%d KB)", final.name, final.stat().st_size // 1024)
    return final


def baixar_tudo(destino: Path) -> None:
    sessao = requests.Session()
    tentativas = Retry(total=4, backoff_factor=1, status_forcelist=[429, 500, 502, 503, 504])
    sessao.mount("https://", HTTPAdapter(max_retries=tentativas))
    for fonte in FONTES:
        baixar(fonte, destino, sessao)
