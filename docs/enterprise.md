# Arquitetura corporativa de IA aplicada ao RH

[Mapa interativo](https://gsasr.github.io/hr-workflow-automation-lab/architecture.html) · [Topologia local](architecture.md) · [Contratos REST](contracts.md) · [Verificador](../architecture.py)

**Decisão de arquitetura.** Preservar a autoridade de execução no controle transacional. A IA permanece no laboratório. O desenho de destino contempla uma avaliação em paralelo, condicionada a novas verificações e autorização corporativa. Nenhum dado de pessoal, integração empresarial ou orçamento adicional foi utilizado.

## 1. Limites do que foi demonstrado

| Componente | Situação | Evidência |
|---|---|---|
| Automação por processo | Workflows locais, APIs REST, destinos simulados e dois bancos SQLite | [Execuções n8n registradas](../site/evidence.json) |
| Movimentação, admissão e serviços | Nove cenários novos, com funções de controle e destino chamadas diretamente, em bancos temporários e com papéis simulados | [Registros reproduzíveis](../site/architecture.json) |
| Agentes de triagem | Inferência local com Qwen, LangGraph e consulta MCP no experimento de movimentação | [Orquestração](../orchestration.py) |
| Controles da IA | Testes de falhas, desempenho, versões, equidade e contestação em ambiente isolado | [Governança](../governance.py), [monitor](../monitor.py), [versões](../lifecycle.py), [equidade](../equity.py), [contestação](../appeal.py) |
| Painel público | Reprodução de registros sintéticos, sem acesso aos bancos | [Página](../site/architecture.html) |
| SSO, gestão corporativa de acessos, HRIS, ITSM, retenção e alertas permanentes | Proposta futura sujeita à homologação | Sem implantação ou contratos externos |

## 2. Desenho de destino proposto

As setas representam fluxos de informação. O caminho de avaliação recebe apenas uma projeção autorizada em um eventual piloto. Hoje, ele recebe exclusivamente exemplos sintéticos.

```mermaid
flowchart TB
 subgraph O["Operação sob autoridade do RH"]
  P[Portal autenticado] --> C[Controle de solicitações]
  C --> H[Decisão ou revisão humana]
  H --> C
  C --> F[Fila de tarefas autorizadas]
  F --> W[Orquestração n8n]
  W --> A[Adaptadores de destino]
  A --> R[Recibos e reconciliação]
  R --> C
 end
 subgraph E["Avaliação segregada"]
  M[Projeção mínima] --> L[Agentes locais]
  L --> T[Comparação com referência]
  T --> G[Qualidade, versões e equidade]
 end
 C -. dados aprovados .-> M
 G --> K[Comitê de acompanhamento]
 R --> K
```

A recomendação não concede permissão de escrita nem dispara uma tarefa. A proposta mantém a operação disponível quando o modelo falha. A equipe revisa a falha e preserva o caminho manual. O comitê recebe indicadores agregados e decide se vale continuar o experimento.

## 3. Autoridade, dados e recuperação

| Fronteira | Dados mínimos no laboratório | Quem decide | Conduta diante de falha |
|---|---|---|---|
| Entrada | Chave, processo, tipo, sujeito sintético, unidade e área quando aplicável | Operações valida o pedido | Repetição idêntica recupera o estado. Conteúdo diferente com a mesma chave é recusado |
| Movimentação | Identificador, papel, decisão e motivo | HRBP | Sem decisão, aguardar. Recusa permite só a notificação |
| Admissão | Tarefa, dependência e recibo por equipe | RH coordena, gestor libera a próxima etapa | Após três falhas, isolar a tarefa. Retomada manual limitada. Treinamento aguarda TI e Facilities |
| Serviços | Tipo e destino permitido | Central de RH revisa exceções | Sem categoria, reter para revisão. Recibo perdido exige reconciliação com o mesmo identificador |
| Integração | Tarefa, pedido, destino e confirmação | Trabalhador executa tarefas já autorizadas | Recibo inválido ou reserva vencida não encerra a tarefa. Investigar divergência entre controle e destino |
| Avaliação | Casos fictícios, votos, versões, resultado esperado e pausa | Equipe de IA mede. RH valida | Suspender ensaio se faltar pausa ou houver tarefa indevida. Falha técnica vai ao suporte |
| Contestação | Código, justificativa e motivo | Revisor independente proposto | Suspender o fluxo e escalar se houver dúvida. Papéis e suspensão são simulados no laboratório |

**Requisitos futuros.** Separar contas de operador, aprovador, revisor, integração e auditor. Limitar cada adaptador aos destinos autorizados. Aprovar campos e retenção por finalidade. Registrar quem consultou, decidiu ou reabriu um caso. Testar restauração e reconciliação antes da retomada. Excluir justificativas, identificadores pessoais e credenciais de painéis públicos. Esses requisitos ainda precisam de responsáveis nomeados e evidências no ambiente de destino.

## 4. Modelo de decisão e valor

| Decisão | Responsável final proposto | Execução | Evidência necessária |
|---|---|---|---|
| Autorizar processo e exceções | Direção de RH | Operações e HRBP | Regra vigente e amostra revisada |
| Autorizar dados e acesso | Responsável pelos dados | Privacidade e TI | Campos, finalidade, perfis, retenção e teste de exclusão |
| Liberar integração de teste | Liderança de TI | Integrações e suporte | Recuperação, recibo, duplicidade e continuidade manual |
| Alterar prompt | Responsável pelo produto de IA | Equipe de IA e revisores de RH | Teste pareado, regressões e plano de volta |
| Autorizar ou interromper piloto | Patrocinador executivo | RH e TI | Parecer de risco, valor e condições de parada |

**Indicadores propostos.** Usar o mesmo período e volume para comparar a referência e o candidato. Medir mediana e P95 entre entrada e conclusão, taxa de pendências, duplicidades por tarefa, tarefas sem recibo e contestações resolvidas. Separar os tempos de correção do gestor e do RH. A capacidade mensal recuperada equivale à diferença das horas de correção entre versões. Para estimar valor, multiplicar as horas de cada grupo pelo respectivo custo/hora e descontar integração, infraestrutura, operação e revisão. Registrar economia financeira apenas quando houver redução de despesa comprovada.

## 5. Condições para avançar

1. **Agora — continuar com dados fictícios.** V2 e V3 foram bloqueadas. A V1 apresentou quatro divergências em 64 pares e encaminhou seis dos oito pedidos incompletos sem marcadores. Revisar com dados inéditos, controles neutros e gabarito independente.
2. **Homologação proposta.** Validar identidade e segregação de funções, contestação, continuidade sem IA, isolamento dos dados, duplicidade e restauração. Exigir zero gravações não autorizadas e reconciliação de cada efeito no teste.
3. **Somente após nova autorização.** Comparar em paralelo sem escrita no sistema corporativo. Definir limites de qualidade antes de iniciar. Interromper se houver exposição de dados, perda de controle humano, acesso indevido ou regressão fora dos limites. A referência manual continua ativa.
4. **Decisão executiva.** Revisar risco residual, tempo das duas equipes, qualidade e custo total. Um teste favorável permite discutir o próximo passo. Não há promoção automática.

## 6. Reprodução sem serviços externos

Na raiz do repositório, Python 3.12, biblioteca padrão e nenhum download de modelo para este ensaio.

```powershell
py -3.12 architecture.py --verify
py -3.12 architecture.py --case lost_receipt
py -3.12 architecture.py --case recovered
py -3.12 -m unittest discover -s tests
```

Os passos do JSON seguem a ordem evento, destino ou papel, estado do processo e efeitos acumulados. Uma notificação conta como efeito. Em lost_receipt, a primeira entrega financeira é gravada antes da perda do recibo. A repetição recupera a mesma confirmação. O total final de dois efeitos inclui a notificação. Cada cenário começa com bancos novos e não grava alterações no repositório.
