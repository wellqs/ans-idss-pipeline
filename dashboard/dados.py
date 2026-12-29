"""Leitura da camada gold e cálculos usados na tela (sem nada de Streamlit)."""
import os

import pandas as pd
import psycopg

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://ans:ans@localhost:5433/ans")

MINIMO = 5  # menos operadoras que isso não sustenta uma comparação

CONSULTA = """
SELECT f.ano_avaliacao, f.nota_geral, d.registro_operadora, d.nome_exibicao,
       d.modalidade, d.uf, d.situacao
FROM gold.fato_idss f
JOIN gold.dim_operadora d USING (registro_operadora)
"""


def carregar(url: str = DATABASE_URL) -> pd.DataFrame:
    with psycopg.connect(url, connect_timeout=5) as conn:
        cur = conn.execute(CONSULTA)
        df = pd.DataFrame(cur.fetchall(), columns=[c.name for c in cur.description])
    df["nota_geral"] = df["nota_geral"].astype(float)
    return df


def filtrar(df: pd.DataFrame, ufs: list[str], modalidades: list[str]) -> pd.DataFrame:
    """Lista vazia significa sem filtro."""
    if ufs:
        df = df[df["uf"].isin(ufs)]
    if modalidades:
        df = df[df["modalidade"].isin(modalidades)]
    return df


def por_ano(df: pd.DataFrame) -> pd.DataFrame:
    return df.groupby("ano_avaliacao")["nota_geral"].agg(
        media="mean", mediana="median", operadoras="count").reset_index()


def por_grupo(df: pd.DataFrame, coluna: str) -> pd.DataFrame:
    return (df.groupby(coluna)["nota_geral"].agg(media="mean", operadoras="count")
              .reset_index().sort_values("media"))


def efeito_canceladas(df: pd.DataFrame) -> pd.DataFrame:
    """Média por modalidade com todas as operadoras e só com as que seguem ativas."""
    todas = por_grupo(df, "modalidade").set_index("modalidade")
    ativas = por_grupo(df[df["situacao"] == "ativa"], "modalidade").set_index("modalidade")
    junto = todas.join(ativas, rsuffix="_ativas", how="inner")
    junto["diferenca"] = junto["media_ativas"] - junto["media"]
    return junto.reset_index().sort_values("diferenca")


def ranking(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    # method="min" é o RANK() do SQL: empate divide a posição.
    df["posicao"] = df["nota_geral"].rank(method="min", ascending=False).astype(int)
    return df.sort_values(["posicao", "nome_exibicao"])


def manchete(por_modalidade: pd.DataFrame, ano: int) -> str:
    """A conclusão principal do recorte em uma frase."""
    grupos = por_modalidade[por_modalidade["operadoras"] >= MINIMO]
    if len(grupos) < 2:
        return f"O desempenho das operadoras em {ano}"
    menor, maior = grupos.iloc[0], grupos.iloc[-1]
    return f"{maior['modalidade']} lidera em {ano}, e {menor['modalidade']} fica por último"


def canceladas_por_ano(df: pd.DataFrame) -> pd.DataFrame:
    """Parcela das avaliadas em cada ano que hoje está cancelada."""
    fora = (df["situacao"] != "ativa").groupby(df["ano_avaliacao"])
    return fora.agg(parcela="mean", canceladas="sum").reset_index()
