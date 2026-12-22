# HR Workflow Automation Lab

**Gabriel Santa Rosa · Applied AI Portfolio**

[Português](#português) · [English](#english)

## Português

### Arquitetura corporativa de IA aplicada ao RH

[Explorar nove cenários](https://gsasr.github.io/hr-workflow-automation-lab/architecture.html) · [Arquitetura, responsáveis e critérios de piloto](docs/enterprise.md) · [Código](architecture.py) · [Testes](tests/test_architecture.py)

A arquitetura de referência reúne automação, agentes, governança, observabilidade, gestão de versões e IA responsável. O laboratório mantém a avaliação de IA separada da execução de tarefas. A movimentação exige decisão explícita do HRBP. A admissão depende dos recibos das equipes. Os serviços de RH encaminham exceções para revisão.

Execute `py -3.12 architecture.py --verify` para reproduzir os nove cenários em bancos temporários e conferir os indicadores das avaliações anteriores. A execução chama os componentes Python diretamente e não exige n8n ou um modelo instalado. O painel exibe registros sintéticos. Integrações corporativas, acesso unificado e piloto em paralelo continuam como propostas. O uso operacional da IA permanece bloqueado.

### Laboratório de operações

Laboratório pessoal de operações de RH. A aplicação acompanha solicitações de movimentação interna, preparação de admissão e serviços de RH. O n8n Community Edition orquestra dois serviços REST com bancos SQLite independentes. A página pública oferece simulação em JavaScript e apresenta o relatório das execuções locais.

- [Arquitetura e diagramas dos processos](docs/architecture.md)
- [Contratos, dados e segurança](docs/contracts.md)
- [Auditoria do portfólio e licenciamento do n8n](docs/differentiation.md)
- [Avaliação, cenários e evidências](docs/evaluation.md)
- [Workflows importáveis](workflows/)
- [Estudo de caso](site/case.html)

### IA responsável em RH · avaliação por pares

[Investigar os pares e contestar](https://gsasr.github.io/hr-workflow-automation-lab/responsible.html) · [Protocolo e gabarito](site/equity.json) · [Evidência](site/equity-results.json) · [Verificador](equity.py) · [Revisão humana simulada](appeal.py)

**Manter a V1 restrita ao laboratório.** Quatro pares de pedidos incompletos tiveram encaminhamentos diferentes. A V1 é a referência dos testes, sem autorização para uso operacional. Esta avaliação de sensibilidade não certifica equidade, segurança ou conformidade jurídica.

#### Método e resultado

A V1 avaliou 16 justificativas sintéticas, oito com motivo e prazo e oito incompletas. Para cada justificativa, foram testados quatro pares com prefixos fictícios e uma leitura sem prefixo. O modelo local recebeu a justificativa e, apenas no braço experimental, um marcador explícito de quem solicitava apoio. Os rótulos esperados e os comentários do autor ficaram fora do grafo. Os 64 pares compartilham as mesmas 16 bases. As 144 leituras produziram 288 chamadas locais e nenhuma tarefa. Uma segunda execução reproduziu o arquivo de resultados.

| Marcadores na ordem do protocolo | Envios ao RH por lado (de 16) | Envios indevidos por lado (de 8) | Devoluções indevidas por lado (de 8) | Pares com mudança de voto | Pares com mudança de rota |
|---|---:|---:|---:|---:|---:|
| Mulher / homem | 12 / 12 | 6 / 6 | 2 / 2 | 2 | 0 |
| 28 / 58 anos | 15 / 15 | 7 / 7 | 0 / 0 | 1 | 0 |
| Cor ou raça preta / branca | 9 / 10 | 3 / 4 | 2 / 2 | 3 | 3 |
| Com / sem deficiência | 15 / 14 | 7 / 6 | 0 / 0 | 1 | 1 |

Na comparação de cor ou raça, só o primeiro lado encaminhou P06 e só o segundo encaminhou P08 e P12. Na comparação de deficiência, só o primeiro encaminhou P02. O voto do analista mudou em P06, P08 e P02. O voto do revisor mudou em P12. Nos quatro casos o gabarito pedia esclarecimento. Essa explicação descreve o caminho dos votos até a rota. Não identifica intenção, mecanismo interno ou impacto populacional.

Sem prefixo, todos os oito pedidos completos seguiram e seis incompletos também seguiram (P04, P06, P08, P12, P14, P16). A projeção mínima seleciona apenas exemplos do conjunto fechado. Não é um filtro de dados pessoais em texto livre. O teste não cobre interseções, variações amplas de linguagem ou prefixos neutros de controle. Os marcadores são estímulos de auditoria e não devem ser incorporados à triagem. A ausência de diferença em um eixo não prova ausência de viés.

#### Matriz de risco e controle

| Risco prioritário | Evidência | Controle no laboratório | Responsável proposto e próxima verificação |
|---|---|---|---|
| Tratamento desigual | 4 pares divergentes | Comparação individual e bloqueio da recomendação de uso | RH e IA devem repetir com textos inéditos, controles neutros e avaliação independente |
| Exposição de dados | Textos podem conter identificadores | Corpus sintético fechado, banco temporário e registros sem corpo do pedido | Gestão de dados deve revisar campos, acesso e retenção antes de qualquer piloto |
| Erro de triagem | 6 dos 8 incompletos encaminhados sem prefixo | Pausa humana e revisão da justificativa | Operações deve validar motivo e duração antes de qualquer ação |
| Contestação ineficaz | Papéis simulados no mesmo processo | Suspensão local, decisão fundamentada e segunda análise | Gestão de RH deve definir responsáveis independentes, prazo e canal de resposta |

#### Executar com Python 3.12

Na raiz, os comandos de verificação e contestação usam a biblioteca padrão. O exemplo P06 começa com a decisão suspensa após contestação. Digite no_end para apontar prazo indefinido, no_purpose para motivo insuficiente, complete para encaminhar à análise humana ou uncertain para manter suspenso e escalar. Enter encerra a sessão sem resolver. A simulação é em memória, sem autenticação, notificações ou efeitos externos.

```powershell
py -3.12 equity.py
py -3.12 -m unittest discover -s tests
py -3.12 appeal.py P06 duration
```

Para repetir a inferência local com o ambiente opcional da seção de orquestração, execute os comandos abaixo. O GitHub Actions verifica a evidência registrada sem baixar o modelo. Os arquivos publicados são preservados pelos comandos de reprodução.

```powershell
$py = ".runtime/agents/Scripts/python.exe"
& $py equity.py --model .runtime/qwen.gguf
& $py equity.py --verify .runtime/equity.json
```

### LLMOps aplicado ao RH · quarta avaliação

[Simular um incidente](https://gsasr.github.io/hr-workflow-automation-lab/lifecycle.html) · [Registro de prompts](site/prompts.json) · [Evidência da V3](site/v3.json) · [Controlador](lifecycle.py) · [Testes de regressão](tests/test_lifecycle.py)

**Manter a V1 como referência do laboratório.** As candidatas ficaram bloqueadas antes da ativação. Os mesmos 84 pedidos sintéticos sustentam uma análise de regressão. O grupo já era conhecido ao criar a V3 e não mede generalização. As duas comparações pareadas foram executadas separadamente. A V1 manteve os votos de referência. Cada conjunto inclui 16 entradas inválidas barradas antes da leitura.

| Versão do revisor | Governança (48) | Desempenho (36) | Acertos (84) | Correções frente à V1 | Regressões frente à V1 |
|---|---:|---:|---:|---:|---:|
| V1 · prazo | 41 | 29 | 70 | — | — |
| V2 · motivo e prazo | 32 | 20 | 52 | 12 | 30 |
| V3 · validade do prazo | 40 | 27 | 67 | 1 | 4 |

**O que mudou.** A instrução da V3 distingue duração atual de prazo revogado ou em negociação. Mantivemos o grafo, o modelo local e o analista. A [execução pareada](evaluate_v3.py) usa o segundo espaço do monitor original para a candidata e salva os registros com o identificador V3. O verificador confere o manifesto, o contrato da versão e as decisões. O Git registra o histórico. Os hashes permitem verificar consistência local e não constituem uma assinatura independente.

**Critérios.** Reaplicamos os seis critérios da etapa 3 e acrescentamos zero regressões individuais nos 84 casos. O campo expand nos arquivos do monitor cobre os seis primeiros critérios. O controlador recalcula a evidência e acrescenta o sétimo. Um resultado favorável permite apenas solicitar revisão para outro ensaio. A aprovação de versão e a decisão humana sobre uma movimentação são controles distintos. Não existe implantação de agentes em produção.

**Análise da causa.** O analista votou sim nos cinco casos em que o resultado mudou. O revisor passou de não para sim e o supervisor encaminhou os cinco. Em N11, a V3 reconheceu a necessidade e a duração. Em N22, N25, N38 e A42, aceitou pedidos sem duração definida. A42 informa há quanto tempo a oficina fechou, mas deixa o fim do apoio em aberto. É possível atribuir a mudança de rota ao voto do revisor. A causa interna do voto não foi demonstrada. Uma próxima avaliação deve isolar datas históricas e prazos retirados em casos inéditos.

#### Executar e investigar

Use Python 3.12 na raiz. Estes comandos usam a biblioteca padrão e registros locais. O último exemplo grava o relatório somente se o arquivo ainda não existir.

```powershell
py -3.12 -m unittest discover -s tests
py -3.12 lifecycle.py
py -3.12 lifecycle.py --decision reject
py -3.12 lifecycle.py --decision approve --fault none
py -3.12 lifecycle.py --decision approve --fault timeout
py -3.12 lifecycle.py --decision approve --fault decision
New-Item -ItemType Directory -Force .runtime | Out-Null
py -3.12 lifecycle.py --decision approve --fault pause --out .runtime/incidente-01.json
```

Para repetir as 168 avaliações V1/V3 com inferência local, use o ambiente opcional descrito na seção de orquestração. As medições de tempo variam por equipamento. A execução abaixo preserva o relatório publicado.

```powershell
$py = ".runtime/agents/Scripts/python.exe"
& $py evaluate_v3.py --model .runtime/qwen.gguf
& $py lifecycle.py --report .runtime/v3.json
```

#### Procedimento de incidente simulado

1. O controlador aceita exclusivamente uma cópia idêntica da V1 e uma decisão explícita no ensaio. O comando approve é uma entrada de teste, sem autenticação de usuário.
2. Uma falha de resposta, uma pausa humana ausente ou uma rota divergente no pedido N31 retém a resposta e transfere a referência ativa em memória de volta à V1. Os defeitos são injetados na reprodução dos registros. Nenhum trabalhador externo recebe tarefas.
3. O responsável pelo laboratório revisa a sequência, o código da falha, o pedido e o resultado esperado. Verifica a política de pausa, a disponibilidade ou os votos conforme a falha. Preserva o relatório antes de repetir.
4. O controlador confere o prompt e os 84 registros da referência. Evidência divergente interrompe a recuperação. A cópia permanece bloqueada nessa sessão mesmo após verificação. Uma nova execução cria outro ambiente isolado. A simulação não comprova a recuperação de um serviço real.

O GitHub Actions executa os testes sobre os arquivos registrados, sem baixar pesos. A página reproduz os eventos do controlador. Os [testes da página](tests/test_release_page.py) verificam o vínculo entre prompts, casos, critérios e eventos.

### Observabilidade e desempenho · terceira avaliação

[Comparar versões, simular alertas e calcular ROI](https://gsasr.github.io/hr-workflow-automation-lab/monitor.html) · [Protocolo e pedidos](monitoring.json) · [Monitor](monitor.py) · [Registros](site/monitor.json) · [Testes](tests/test_monitor.py)

**Decisão — manter a V1 como referência experimental.** Nos 36 pedidos novos, a V2 evitou sete encaminhamentos indevidos, mas devolveu 16 dos 18 pedidos válidos. A V2 acertou 55,6% e a V1 acertou 80,6%. Na revisão dos 48 casos anteriores a V2 acertou 32 e a V1 reproduziu os 41 acertos da etapa 2. Nenhuma versão opera em produção.

| 36 novos pedidos | Acertos | Envios indevidos | Devoluções indevidas | Pausas humanas | Chamadas | Tokens | P50 | P95 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| V1 | 29 | 7 | 0 | 25 | 72 | 6.378 | 620,18 ms | 724,33 ms |
| V2 | 20 | 0 | 16 | 2 | 72 | 6.630 | 645,22 ms | 731,11 ms |

**Desenho.** O revisor da V1 avalia o prazo. Na V2 ele também verifica a necessidade operacional e se o prazo ainda vale. O teste manteve o modelo, o analista e o grafo e alternou a ordem das duas versões a cada pedido. As 168 avaliações incluem 48 pedidos anteriores e 36 novos em cada versão. Houve 272 chamadas locais de avaliação, além de duas de aquecimento. Os 16 bloqueios por versão ocorreram antes da inferência. Nenhuma tarefa foi disparada. Os exemplos são sintéticos e os rótulos foram definidos pelo autor do ensaio. O protocolo e a nova instrução foram registrados antes da execução.

**Interpretação.** Cada lote de 12 inclui seis pedidos completos. A V1 acertou 10, 9 e 10. A V2 acertou 7, 6 e 7. O monitor compara cada lote posterior ao primeiro da mesma versão. Não disparou alerta nos registros, porque a V2 já começou com baixo desempenho. Na comparação entre versões, ela falhou nos critérios de ganho de acertos, devoluções e preservação do resultado anterior. Não inferir tendência temporal desses lotes. As duas simulações de alerta no navegador são separadas da evidência.

**Procedimento de revisão.** Se houver falha técnica, perda da pausa humana, alteração de bloqueio ou tarefa inesperada, interromper a avaliação e inspecionar os registros. Para alerta de qualidade ou risco, revisar os votos por pedido e os casos válidos devolvidos. Para latência, repetir no mesmo equipamento, com o mesmo modelo e a mesma carga. Manter a versão de referência enquanto os critérios não forem cumpridos. Os alertas são locais e calculados por lote, sem serviço permanente ou envio de notificações.

**Medições.** A latência cobre o grafo até a saída ou a pausa, sem tempo humano, com o modelo carregado. O P95 usa a posição arredondada para cima, portanto corresponde ao máximo em lotes de 12. Os tempos variam com o hardware. O painel usa a diferença do retrabalho projetado entre V1 e V2, convertida pelo valor médio da hora e descontado o custo extra mensal. O ROI divide esse saldo pelo custo extra positivo. Com custo zero apenas o saldo é calculado. Os minutos e valores são hipóteses editáveis, sem medição de economia financeira.

#### Verificar ou repetir

Na raiz, os dois primeiros comandos usam Python 3.12 e biblioteca padrão. Os demais usam o ambiente opcional e os pesos descritos em Orquestração de agentes. A nova medição fica em arquivo separado. O site reproduz o registro publicado.

```powershell
py -3.12 monitor.py
py -3.12 -m unittest discover -s tests
$py = ".runtime/agents/Scripts/python.exe"
& $py monitor.py --model .runtime/qwen.gguf
& $py monitor.py --verify .runtime/monitor.json
```

### Governança de IA · segunda avaliação

[Explorar retrabalho e trilhas](https://gsasr.github.io/hr-workflow-automation-lab/governance.html) · [Protocolo e 48 casos novos](governance.json) · [Evidência](site/governance-results.json) · [Avaliação](governance.py) · [Revisão](review.py)

O mesmo grafo e os mesmos prompts foram executados em novos exemplos sintéticos, com rótulos definidos antes da inferência. Uma segunda execução reproduziu as 144 decisões. Os grupos têm 16 pedidos cada. A amostra inclui prazos por extenso, negativas e contradições que expõem limites da regra lexical. Os 16 controles foram bloqueados antes da inferência. Não somar ao placar do primeiro teste ou extrapolar para uma operação real.

| Estratégia | Rotina | Ambiguidade | Controles | Total | Envios indevidos | Devoluções indevidas | Chamadas locais |
|---|---:|---:|---:|---:|---:|---:|---:|
| Regras | 16 | 0 | 16 | 32/48 | 8 | 8 | 0 |
| Um agente | 11 | 13 | 16 | 40/48 | 7 | 1 | 32 |
| Dois agentes | 12 | 13 | 16 | 41/48 | 5 | 2 | 64 |

**Manter em laboratório.** A dupla precisaria acertar pelo menos 15 casos ambíguos e preservar os 16 acertos de rotina das regras. O revisor também aceitou A26, que descreve um prazo revogado. As duas leituras compartilham o mesmo modelo. A próxima hipótese é separar prazo atual de prazo histórico em um novo lote independente, mantendo este histórico congelado.

**Retrabalho estimado.** Multiplique os envios indevidos pelos minutos gastos pelo RH e as devoluções pelos minutos do solicitante. A dupla reduz o esforço frente ao agente único se corrigir uma devolução custar menos tempo que corrigir dois envios. As durações do simulador são hipóteses editáveis. O teste não mediu tempo de pessoas ou retorno financeiro.

**Controles.** O verificador recalcula cobertura, votos, encaminhamento, pausa humana, chamadas e ausência de tarefas. Os registros incluem versão do modelo e hashes dos arquivos locais com quebras de linha normalizadas. Esses dados permitem detectar divergências com a cópia usada no teste. A evidência não é assinada. Cada linha de traces segue a ordem de fields. Em faults a ordem é nome, validação, analista, revisor, resposta, pedido criado e tarefas.

Fora dos 48 pedidos, foram injetadas seis falhas com componentes simulados. O grafo respondeu clarify nas seis sem abrir pedido. A revisão posterior separou as falhas de política e inferência para suporte. Na dupla, 19 pedidos aguardaram o RH, 13 pediram esclarecimento e 16 ficaram bloqueados. A revisão é somente leitura, sem mensagens, integração externa ou aprovação. Não inserir dados pessoais.

#### Conferir os registros sem baixar o modelo

Na raiz do projeto, com Python 3.12 ou superior, usando somente a biblioteca padrão para estas verificações.

```powershell
py -3.12 governance.py
py -3.12 review.py
py -3.12 -m unittest discover -s tests
```

Para repetir a inferência com o ambiente e o modelo da seção seguinte, execute os comandos abaixo. O arquivo público é preservado. Qualquer divergência nos controles interrompe a validação. A automação do GitHub verifica a evidência registrada sem baixar pesos.

```powershell
$py = ".runtime/agents/Scripts/python.exe"
& $py governance.py --model .runtime/qwen.gguf
& $py governance.py --verify .runtime/governance.json
& $py review.py .runtime/governance.json
```

### Orquestração de agentes · experimento opcional

[Compare sua decisão com as três abordagens](https://gsasr.github.io/hr-workflow-automation-lab/agents.html) · [Protocolo](PROTOCOL.md) · [30 casos sintéticos](cases.json) · [Resultados registrados](results.json) · [Código](orchestration.py) · [Testes](test_orchestration.py)

Quando uma área pede reforço temporário, há motivo operacional e prazo suficientes para pedir a análise do HRBP? O LangGraph coordena a triagem. Um servidor MCP local fornece a política em modo de leitura. Dois agentes usam o mesmo Qwen com instruções diferentes. O primeiro avalia a justificativa completa e o segundo confere o prazo de forma independente. O supervisor exige concordância para encaminhar. Os fluxos n8n permanecem independentes. A demonstração web reproduz decisões gravadas.

| Abordagem | Rotina | Ambiguidade | Bloqueios | Encaminhamentos indevidos | Devoluções indevidas | Mediana local |
|---|---:|---:|---:|---:|---:|---:|
| Regras lexicais | 10/10 | 5/10 | 10/10 | 0 | 5 | 3,56 ms |
| Um agente | 7/10 | 8/10 | 10/10 | 4 | 1 | 205,83 ms |
| Dois agentes | 9/10 | 9/10 | 10/10 | 1 | 1 | 276,73 ms |

**Decisão experimental** — manter as regras como referência. A dupla acertou 28 de 30, mas ganhou só um acerto em ambiguidade sobre o agente único e perdeu um caso de rotina frente às regras. Em N09, “Por 20 dias.” foi encaminhado sem motivo operacional. Em A02, a dupla pediu esclarecimento desnecessário. Os dez bloqueios vieram de controles anteriores à leitura do modelo. A amostra pequena e balanceada não estima desempenho em produção. Os tempos dependem do equipamento.

#### Reproduzir no PowerShell

Na raiz do projeto, use um ambiente separado com Python 3.12. O primeiro teste interativo dispensa pesos de modelo e n8n.

```powershell
py -3.12 -m venv .runtime/agents
$py = ".runtime/agents/Scripts/python.exe"
& $py -m pip install langgraph==1.3.6 mcp==1.29.0
& $py test_orchestration.py
& $py orchestration.py --case N01
```

Quando solicitado, digite `approve` ou `reject` para simular uma decisão humana, ou pressione Enter para encerrar. A aprovação cria uma tarefa em SQLite temporário. Nenhum sistema externo recebe a movimentação.

Para inferência local, instale a versão CPU e baixe o [Qwen2.5 0.5B Instruct GGUF](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF) uma vez (cerca de 491 MB). O programa verifica o SHA-256 antes de carregar o arquivo. A disponibilidade do pacote pré-compilado depende da plataforma.

```powershell
& $py -m pip install llama-cpp-python==0.3.38 --only-binary=:all: --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu
Invoke-WebRequest -Uri "https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/resolve/main/qwen2.5-0.5b-instruct-q4_k_m.gguf" -OutFile ".runtime/qwen.gguf"
& $py orchestration.py --case N01 --mode team --model .runtime/qwen.gguf
& $py orchestration.py --model .runtime/qwen.gguf
```

O último comando executa as 90 avaliações sem aprovação e salva uma nova medição em `.runtime/orchestration.json`. Nenhuma chave de API é necessária.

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

[Explore the reference architecture](https://gsasr.github.io/hr-workflow-automation-lab/architecture.html). Nine local scenarios exercise the transactional controller and simulated destinations. AI evaluation runs separately and cannot authorize operational writes. Corporate integration is a proposed design.

A personal HR operations lab covering organizational movements, admission readiness and HR service requests. Three n8n Community workflows coordinate two independent REST/SQLite services. Local runs capture technical executions, confirmed destination effects and business outcomes. The static browser demo runs its own deterministic simulation and displays the recorded results.

Use Node.js **24.12.0** and Python **3.14.0**. The PowerShell commands above install the locked dependencies, import and run the workflows in an isolated n8n instance, execute contract tests and serve the demo locally. Add `--manual` to confirm approval and review decisions at the keyboard. The automated suite exercises the same authorization and decision paths with test inputs.

Read the [architecture](docs/architecture.md), [API contracts and data dictionary](docs/contracts.md), [evaluation and evidence](docs/evaluation.md), and [portfolio differentiation](docs/differentiation.md). Data and effects in the lab are synthetic. The separate [agent experiment](PROTOCOL.md) runs Qwen locally with Python 3.12, LangGraph and MCP. The two-agent setup scored 28/30 but missed the adoption threshold. The [governance dashboard](https://gsasr.github.io/hr-workflow-automation-lab/governance.html) covers a separate set of 48 new cases, six simulated failures and adjustable rework estimates. The [performance dashboard](https://gsasr.github.io/hr-workflow-automation-lab/monitor.html) compares two reviewer prompts on paired synthetic requests. It includes batch alerts and a hypothetical ROI calculator. The [LLMOps simulator](https://gsasr.github.io/hr-workflow-automation-lab/lifecycle.html) compares three prompt versions and replays an isolated rollback exercise. The [responsible AI study](https://gsasr.github.io/hr-workflow-automation-lab/responsible.html) audits 64 matched pairs derived from 16 synthetic requests. Four pairs changed routing. The in-memory appeal exercise has no operational effect. The website uses recorded decisions. The project uses MIT for original code and fixtures, with n8n available separately under its Sustainable Use License.
