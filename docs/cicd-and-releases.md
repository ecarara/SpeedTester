# CI/CD e releases

Este documento descreve o fluxo automatizado deste repositório. Deploy de
staging e produção deve seguir os workflows aqui descritos; não há deploy
manual de artefato fora do CI.

## CI (pull requests e `main`)

| Workflow | Gatilho | Papel |
|---|---|---|
| `ci.yml` | PR e push em `main` | Testes Python 3.11–3.14, `pip-audit` dos locks, dashboard e pacotes Linux |
| `desktop.yml` | PR e push em `main` | Testes desktop (Ubuntu, Windows, macOS) |
| `images.yml` | PR, push em `main`, tags `v*` | Build e varredura das imagens `api`, `collector` e `backup` |
| `security.yml` / `sonarqube.yml` | PR/push | ZAP e análise estática |

O CI instala dependências **a partir dos arquivos de lock versionados**
(`requirements-dev.lock`, `app/requirements.lock`,
`app/requirements-community.lock`), regenerados com
`uv pip compile --python-version 3.11` a partir dos `requirements*.txt`.
Mudança de dependência sem regenerar o lock correspondente falha no CI.

## Release pública

A release é disparada **somente por tag** `v<major>.<minor>.<patch>`:

1. Merge na `main` com CI verde.
2. Criar tag anotada com o próximo incremental (ver abaixo) e enviá-la.
3. `release.yml` valida a tag, roda `make check`, constrói todos os artefatos
   (Linux, macOS, Windows, Flatpak, pacotes) e publica a GitHub Release.

A versão da release vem **da tag**, não do `pyproject.toml` (que carrega a
versão de desenvolvimento do protocolo). Imagens são publicadas em GHCR como
`main`, `sha-<commit>` e tags de release.

## Regra de versionamento incremental

- Releases são contínuas e incrementais: a próxima versão é sempre o
  **patch seguinte** da última tag publicada. Ex.: após `v0.4.56`, a próxima
  é `v0.4.57`.
- Nunca reutilizar, mover ou apagar uma tag já publicada. Se uma release
  falhar, corrija na `main` e publique o próximo patch.
- Se o conteúdo exigir mudança de contrato do protocolo, o bump do cliente
  deve ser mergeado **antes** de atualizar o pin do servidor
  (`client-protocol.sha` no repositório do servidor); o CI do servidor fixa
  o cliente exatamente nessa revisão.

## Staging e produção

- **Cliente (standalone):** staging/produção do coletor/API seguem
  `docs/operations.md` — deploy no host a partir de um checkout validado,
  usando `scripts/deploy.py` e os artefatos/imagens do CI.
- **Servidor central:** o deploy de staging/produção do servidor é governado
  pelo repositório privado do servidor (`docs/cicd-and-deployment.md`): o CI
  da `main` produz um bundle assinado em draft release; não há deploy
  automático do servidor a partir deste repositório.
