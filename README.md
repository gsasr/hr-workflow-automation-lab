# HR Workflow Automation Lab

**Gabriel Santa Rosa · Applied AI Portfolio**

[Português](#português) · [English](#english)

## Português

Laboratório pessoal de operações de RH. A aplicação acompanha solicitações de movimentação interna, preparação de admissão e serviços de RH. O n8n Community Edition orquestra dois serviços REST com bancos SQLite independentes. A página pública oferece simulação em JavaScript e apresenta o relatório das execuções locais.

- [Arquitetura e diagramas dos processos](docs/architecture.md)
- [Contratos, dados e segurança](docs/contracts.md)
- [Auditoria do portfólio e licenciamento do n8n](docs/differentiation.md)
- [Avaliação, cenários e evidências](docs/evaluation.md)
- [Workflows importáveis](workflows/)
- [Estudo de caso](site/case.html)

### Execução local no Windows

Pré-requisitos: Node.js **24.12.0**, npm e Python **3.14.0**. No PowerShell, na raiz do laboratório:

```powershell
New-Item -ItemType Directory -Force .runtime/n8n | Out-Null
Copy-Item dependency-locks/n8n/package*.json .runtime/n8n/
$env:npm_config_cache = Join-Path (Get-Location) '.runtime/npm-cache'
npm.cmd ci --prefix .runtime/n8n --no-audit --no-fund
python tools/run_lab.py --output .runtime/evidence-reproduction.json
python -m unittest discover -s tests -v
node --test tests/site.test.mjs
python -m http.server 8000 --bind 127.0.0.1 --directory site
```

Abra [a demo local](http://127.0.0.1:8000/). A suíte requer as portas locais 5678, 8765 e 8766 livres. Ela importa os três JSONs pelo CLI, cria credenciais temporárias, publica os workflows dentro do n8n local e os executa com webhooks autenticados. Guarde as evidências de nova execução em `.runtime/`. Os scripts encerram os serviços ao final. Para confirmar decisões pelo teclado durante a execução, acrescente `--manual`.

Para executar o teste de navegador, copie `dependency-locks/browser/package*.json` para `.runtime/browser/`, rode `npm.cmd ci --prefix .runtime/browser` e instale Chromium com `node .runtime/browser/node_modules/playwright-core/cli.js install chromium`. Execute `node tools/browser.mjs`. Use `--capture` para gravar telas e vídeo com o FFmpeg distribuído pelo Playwright.

### Importação em outra instância local

Importe os arquivos de `workflows/` individualmente pela opção **Import from File**, ou em lote por `n8n import:workflow --separate --input=workflows`. Reassocie os nós Webhook à credencial **HR Lab dispatcher** e os nós HTTP Request à credencial **HR Lab worker**. Cada credencial é do tipo Header Auth e usa o cabeçalho Authorization com a chave do respectivo papel. Para reproduzir os contratos e a sequência sem configurar credenciais manualmente, use a suíte acima.

### Uso e licenças

O código autoral e os fixtures são licenciados sob [MIT](LICENSE). n8n Community 2.50.9 usa [Sustainable Use License](https://github.com/n8n-io/n8n/blob/n8n%402.50.9/LICENSE.md). Python usa [PSF License](https://docs.python.org/3/license.html), SQLite está em [domínio público](https://sqlite.org/copyright.html), Node.js e axe-core usam MIT e Playwright usa Apache 2.0. Dependências são instaladas localmente de acordo com as respectivas licenças. [Node.js](https://github.com/nodejs/node/blob/main/LICENSE) · [axe-core](https://github.com/dequelabs/axe-core/blob/develop/LICENSE) · [Playwright](https://github.com/microsoft/playwright/blob/main/LICENSE)

## English

A personal HR operations lab covering organizational movements, admission readiness and HR service requests. Three n8n Community workflows coordinate two independent REST/SQLite services. Local runs capture technical executions, confirmed destination effects and business outcomes. The static browser demo runs its own deterministic simulation and displays the recorded results.

Use Node.js **24.12.0** and Python **3.14.0**. The PowerShell commands above install the locked dependencies, import and run the workflows in an isolated n8n instance, execute contract tests and serve the demo locally. Add `--manual` to confirm approval and review decisions at the keyboard. The automated suite exercises the same authorization and decision paths with test inputs.

Read the [architecture](docs/architecture.md), [API contracts and data dictionary](docs/contracts.md), [evaluation and evidence](docs/evaluation.md), and [portfolio differentiation](docs/differentiation.md). Data and effects in the lab are synthetic. No LLM is used. The project uses MIT for original code and fixtures, with n8n available separately under its Sustainable Use License.
