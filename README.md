# Pipeline IDSS: desempenho das operadoras de planos de saúde

Pipeline ELT que baixa os dados abertos da ANS, carrega no PostgreSQL e modela o
IDSS (Índice de Desempenho da Saúde Suplementar) em camadas bronze, silver e gold.

![Visão geral do painel Radar IDSS em 2012](docs/visao-geral.png)

## Arquitetura

```mermaid
flowchart LR
    A[CSVs da ANS] -->|Python| B[(bronze<br/>JSONB)]
    B -->|SQL| C[(silver<br/>limpo e tipado)]
    C -->|SQL| D[(gold<br/>fato, dimensão e views)]
    D --> E{testes de<br/>qualidade}
    E -->|ok| F[commit]
    E -->|falha| G[rollback]
    F --> H[painel Streamlit]
```

## Como executar

Requisito: Docker.

```bash
docker compose run --build --rm pipeline
docker compose exec db psql -U ans -d ans -c "SELECT * FROM gold.idss_por_ano ORDER BY 1"
```

Para abrir o painel em <http://localhost:8501>, depois da primeira carga:

```bash
docker compose up -d --build dashboard
```

O painel, **Radar IDSS**, tem visão geral, mapa por estado, ficha de cada operadora e uma
página sobre o efeito de ignorar as operadoras canceladas.

Para usar arquivos já baixados em `data/raw`, acrescente `--sem-download`.

## Resultado: o viés de sobrevivência no histórico

A primeira versão desta análise usava só o cadastro das operadoras **ativas**. Quem saiu do
mercado ficava sem modalidade e sumia das médias. Ao incluir as canceladas, todas as médias
de 2012 que pude comparar caíram:

| Modalidade (2012) | Só ativas | n | Ativas + canceladas | n | Diferença |
|---|---|---|---|---|---|
| Autogestão | 0,6826 | 107 | 0,6469 | 171 | -0,0357 |
| Cooperativa Médica | 0,7339 | 257 | 0,7256 | 300 | -0,0083 |
| Cooperativa Odontológica | 0,7413 | 86 | 0,7174 | 113 | -0,0239 |
| Filantropia | 0,6944 | 26 | 0,6399 | 69 | -0,0545 |
| Medicina de Grupo | 0,6185 | 116 | 0,5632 | 269 | -0,0553 |

- Em Medicina de Grupo, 153 das 269 operadoras avaliadas (57%) estavam fora da conta.
- A ordem também mudou: Cooperativa Médica passou à frente de Cooperativa Odontológica.
- Das 1.129 operadoras avaliadas em 2012, 470 (42%) estão canceladas hoje.
- Em todo o histórico, 2.855 das 13.073 notas (22%) são de operadoras hoje canceladas.

Carga de 29/12/2026. A coluna "só ativas" vem da versão anterior, feita com o cadastro de
operadoras ativas disponível no início de 2026.

O painel refaz a comparação com o cadastro atual, para todas as modalidades. Sem as canceladas,
a média de 2012 subiria de 0,634 para 0,692. O efeito aparece em seis das sete modalidades. A
exceção é Seguradora Especializada em Saúde, que tem só 12 operadoras e vai no sentido contrário.

![Efeito das operadoras canceladas por modalidade em 2012](docs/quem-saiu.png)

## Decisões técnicas

| Decisão | Motivo |
|---|---|
| Bronze em JSONB | Os nomes e a divisão dos arquivos da ANS mudam; colunas novas não quebram a carga |
| Operadoras ativas e canceladas | Só com as ativas, o histórico perderia modalidade e UF de quem saiu do mercado |
| 2009 a 2011 fora das médias | Nesses anos a ANS publica faixas ("0,40 a 0,59"), não notas |
| `RANK()` no ranking | Notas iguais ocupam a mesma posição |
| Uma transação por execução | Se um teste falhar, a versão anterior continua no ar |
| Contatos descartados na carga | Telefone, e-mail e representante não servem à análise |

## Limitações

- Cancelamento não significa mau desempenho: inclui, por exemplo, incorporações.
- Modalidade e UF são as do cadastro atual, não as de cada ano avaliado.
- A metodologia do IDSS mudou ao longo do tempo (as dimensões são outras a partir de 2016),
  então comparações entre períodos pedem cautela.

## Testes

```bash
pip install -e ".[dev]" -r dashboard/requirements.txt
docker compose up -d db
docker compose exec db createdb -U ans ans_test
TEST_DATABASE_URL=postgresql://ans:ans@localhost:5433/ans_test pytest -v
```

Os testes apagam os schemas do banco indicado: use sempre um banco separado.
No PowerShell, defina a variável antes: `$env:TEST_DATABASE_URL="..."`.

Fonte: [Dados Abertos da ANS](https://dadosabertos.ans.gov.br/FTP/PDA/).
Contorno dos estados simplificado a partir do CodeGeo, via click_that_hood.
