# Contratos, dicionário de dados e segurança

APIs JSON via HTTP em loopback. A porta 8765 atende controle. A porta 8766 atende efeitos. O n8n expõe webhooks locais na porta 5678. `Authorization: Bearer` usa segredos aleatórios por papel. `GET /health` devolve apenas disponibilidade. Toda entrada operacional usa JSON e limite de 2 KiB.

| API | Papel | Corpo / resposta de sucesso |
| --- | --- | --- |
| Controle `POST /requests` | Operador | `key, process, kind, subject, unit, area?` → 201 com `id, state, duplicate`; repetição idêntica → 200 |
| Controle `GET /requests/{id}` | Operador | Estado, prazos, tarefas e eventos ordenados |
| Controle `POST /requests/{id}/approver` | Aprovador | `decision: approve/reject, reason` → novo estado |
| Controle `POST /requests/{id}/reviewer` | Revisor | `decision: route-records/reject, reason` → novo estado |
| Controle `POST /requests/{id}/recover` | Operador | `target` → tarefa reaberta |
| Controle `POST /claim/{process}` | Worker | `{}` → `claimed` e, se disponível, `jobId, requestId, target, lease` |
| Controle `POST /finish` | Worker | `jobId, lease, outcome, receipt?` → estado da tarefa |
| Destino `POST /effects` | Worker | `jobId, requestId, target` → `receipt, duplicate` |
| Destino `GET /effects/{id}` | Operador | Efeitos persistidos para o identificador da solicitação |
| Destino `POST /faults` | Operador | `target, mode` → modo de falha aplicado ao destino lógico |
| n8n `POST /webhook/hrlab-{process}` | Despachante | `{}` → resultado do último nó, se houver tarefa |

`process` e `kind`: `movement/transfer`, `admission/hire`, `service/profile|certificate|cost-center|policy|other`. `area` é obrigatória em movimentação e admissão. `unit/area` seguem NORTH (OPS, SALES) ou SOUTH (OPS, TECH). `subject` segue o padrão `SYN-0000`; o controle não persiste o valor em claro. `key` tem até 64 caracteres alfanuméricos, hífen ou sublinhado.

O controle gera identificadores de solicitação, de tarefa e de lease como UUIDs hexadecimais. `receipt` é o ID da tarefa prefixado por `rcpt-`. `outcome` aceita `ok`, `timeout`, `unavailable` e `destination-rejected`. `reason` aceita `policy-met`, `policy-denied`, `reviewed` ou `out-of-scope`. O destino simula `clear`, `unavailable` e `timeout-after-commit`.

Estados da solicitação: `awaiting_approval`, `in_review`, `in_progress`, `blocked`, `completed`, `rejected`. Estados de tarefa: `queued`, `leased`, `applied`, `quarantined`. Eventos incluem `state`, `validated`, `approval_routed`, `review_routed`, `decision`, `queued`, `dispatch`, `applied`, `delivery_failed`, `retry_scheduled`, `quarantined`, `manual_recovery`, `duplicate_blocked` e `sla_breached`. Eventos carregam sequência e tempo Unix em segundos, e conforme o tipo, o destino, a transição, a decisão, o motivo ou o recibo.

Erros retornam `{"error":"código"}`: 400 JSON inválido, 401 papel ou chave inválidos, 404 rota/solicitação desconhecida, 409 conflito de idempotência, decisão repetida, confirmação expirada ou recuperação indisponível, 413 excesso de tamanho, 415 tipo incorreto, 422 campos fora do contrato e 503 indisponibilidade do armazenamento ou destino.

## Proteções verificáveis

O servidor rejeita campos e identificadores fora da lista permitida, usa SQL parametrizado, não registra cabeçalhos e desabilita logs automáticos do servidor HTTP. O site renderiza eventos com `textContent`. A suíte lê do banco do n8n somente IDs, workflows, modo, estado e horários. Evidências não incluem dumps, leases, cabeçalhos ou arquivos de credenciais. O arquivo temporário de importação é apagado após uso e os dados de runtime ficam em pasta ignorada.

Os JSONs versionados referenciam apenas nomes e IDs simbólicos de credenciais e endereços de loopback. O teste estrutural compara os arquivos com a saída determinística do gerador. Os arquivos exportados da instância para inspeção devem permanecer no runtime.

As chaves por papel simulam separação de funções, sem identidade individual, TLS ou segregação por unidade. SQLite local e os logs sintéticos servem para análise de testes. O laboratório não inclui requisitos de auditoria inviolável, segregação de rede corporativa ou revisão de dependências para produção.
