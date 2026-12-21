# Requisitos não funcionais (alvos mensuráveis)

> Complementa `requirements.md`. Valores são alvos de engenharia a partir dos
> defaults atuais do código; desvios devem ser registrados aqui com a
> justificativa.

## Performance

| Indicador | Alvo | Base atual |
|---|---|---|
| API local (leitura) | p95 < 200 ms em máquina de referência | `api_rate_limit_per_minute=120` |
| Dashboard | refresh visível sem bloqueio de UI; polling 30 s | `POLL_MS = 30000` no dashboard |
| Medição | timeout de parede configurável (`measurement_timeout_seconds`, default 60 s) | `shared/settings.py` |
| Gráfico PNG | regenerado sob demanda; alvo de cache de 30 s (ver `api_chart`) | `api/server.py` |

## Disponibilidade e cobertura

| Indicador | Alvo |
|---|---|
| Slots esperados executados | >= 95% dos slots planejados por dia (mínimo 8/dia) |
| Retomada após reinício | nenhum slot planejado perdido; slots preservados conforme `requirements.md` |
| Dashboard | disponível quando a API responde `/health` |

## Recuperação (RPO/RTO)

| Cenário | RPO | RTO |
|---|---|---|
| Perda do SQLite local | até o último backup (default 24 h, `BACKUP_INTERVAL_SECONDS=86400`) | restaurar via `scripts/restore.py` + reinício dos serviços |
| Falha do collector | slots preservados no SQLite; próxima execução retoma | reinício do serviço (sem perda de slots planejados) |
| Falha do servidor comunitário | dados de observações já aceitas persistidos no Postgres | reinício do container (healthcheck + `restart: unless-stopped`) |

## Retenção

- Artefatos locais (relatórios/outbox): **30 dias** por padrão (`scripts/retention.py`, limites 7–3650 dias).
- Amostras: sem poda automática no agente; retenção definida pela política de backup do operador.
- Servidor: retenção e atendimento de direitos definidos em `docs/data-inventory.md` (servidor).

## Segurança (NFR)

- Nenhuma credencial ou segredo em amostras (requisito já vigente).
- Rate limit da API local e do catálogo público; rate limit do servidor em Postgres (compartilhado entre réplicas).
- Sem lockfile, o `pip-audit` cobre só pins listados — desde a adição de `uv.lock`/`*.lock`, a auditoria cobre a árvore transitiva completa.

## Lacunas conhecidas

- **Energia/UPS:** a arquitetura-alvo prevê sensores de energia, mas a implementação atual é manual (usuário marca quadrantes após o retorno). Ver `requirements.md` § "Falta de energia — modo atual manual". Não classificar queda de energia sem evidência externa.
