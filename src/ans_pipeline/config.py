"""Fontes de dados e parâmetros do pipeline."""
import os
from dataclasses import dataclass
from pathlib import Path

BASE_URL = "https://dadosabertos.ans.gov.br/FTP/PDA"
RAW_DIR = Path(os.getenv("RAW_DIR", "data/raw"))
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://ans:ans@localhost:5433/ans")


@dataclass(frozen=True)
class Fonte:
    nome: str      # identifica a origem na camada bronze
    caminho: str   # caminho relativo a BASE_URL

    @property
    def url(self) -> str:
        return f"{BASE_URL}/{self.caminho}"

    @property
    def arquivo(self) -> str:
        return self.caminho.rsplit("/", 1)[-1]


FONTES = [
    Fonte("idss", "historico_idss-020/pda-020-historico-idss-2009_2011.csv"),
    Fonte("idss", "historico_idss-020/pda-020-historico-idss-2012_2015.csv"),
    Fonte("idss", "historico_idss-020/pda-020-historico-idss-2016_2025.csv"),
    Fonte("cadop_ativas", "operadoras_de_plano_de_saude_ativas/Relatorio_cadop.csv"),
    Fonte("cadop_canceladas",
          "operadoras_de_plano_de_saude_canceladas/Relatorio_cadop_canceladas.csv"),
]

# Contatos e nomes de representantes não servem à análise, então não vão ao banco.
COLUNAS_DESCARTADAS = {
    "LOGRADOURO", "NUMERO", "COMPLEMENTO", "BAIRRO", "CEP", "DDD", "TELEFONE",
    "FAX", "ENDERECO_ELETRONICO", "REPRESENTANTE", "CARGO_REPRESENTANTE",
}
