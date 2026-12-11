# Arquitetura / Architecture

```mermaid
flowchart LR
    O[Operador sintético] --> L[REST controle :8765]
    H[Aprovador ou revisor] --> L
    D[Despachante local] --> N[n8n Community :5678]
    N -->|POST claim / finish| L
    N -->|POST effects| S[REST destinos :8766]
    L --> A[(SQLite do controle)]
    S --> B[(SQLite de efeitos)]
    J[Exportação sanitizada] --> P[GitHub Pages]
    A --> J
    B --> J
    N --> J
```

O despachante chama um webhook autenticado por processo. Cada execução busca até uma tarefa, entrega via HTTP e reconcilia o recibo no controle. Os dois serviços são independentes, com processos e bancos separados. RH, gestor, TI, Facilities, Treinamento, cadastro, documentos, financeiro, conhecimento, registro e notificações são destinos lógicos atrás de uma API simulada. O despacho da suíte tem cadência explícita e pode ser retomado. O pacote usa webhooks sob demanda, sem agendamento de instância persistente.

## Movimentação

```mermaid
flowchart LR
    I[Entrada] --> V[Unidade, área e política]
    V --> H[Fila HRBP]
    H -->|Aprovação| R[Registro sintético] --> C[Concluída] --> N[Notificação]
    H -->|Recusa| X[Recusada] --> N
```

Unidades NORTH e SOUTH aceitam áreas definidas em uma política versionada em código. Uma decisão autenticada registra o papel, a opção e o motivo em uma única transação. O registro no destino só entra na fila após aprovação.

## Preparação de admissão

```mermaid
flowchart LR
    R[RH] --> G[Gestor]
    G --> T[TI]
    G --> F[Facilities]
    T --> A[Treinamento]
    F --> A
    A --> C[Conclusão e notificação]
    T -. falha .-> Q[Quarentena e retomada]
```

O controle libera tarefas apenas após receber os recibos das dependências. A fila registra a tarefa quando ela é criada e quando entra em processamento. Um alerta único é enfileirado no primeiro despacho após o SLA de 20 segundos quando o processo estiver atrasado. As equipes simuladas devolvem confirmação operacional automaticamente.

## Serviços de RH

```mermaid
flowchart LR
    E[Entrada estruturada] --> K[Classificação determinística]
    K --> F[Cadastro / Documentos / Financeiro / Conhecimento]
    K -->|Outro| H[Fila de revisão]
    H -->|Roteamento autorizado| F
    H -->|Recusa| R[Recusada]
    F --> C[Concluída]
    C --> N[Notificação]
    R --> N
```

## Consistência e recuperação

- Uma transação SQLite associa chave de idempotência ao hash canônico do conteúdo. Repetição idêntica devolve o estado atual e registra a tentativa. Alteração com a mesma chave retorna 409.
- A fila durável usa lease de 15 segundos, atômico e exclusivo por tarefa. Um processo que cai pode perder o lease. A confirmação atrasada é rejeitada. O próximo despacho pode agendar nova tentativa.
- O destino usa o ID estável da tarefa e uma restrição única de solicitação e destino. Se o recibo se perder após a confirmação remota, o reenvio recupera o mesmo recibo. Entrega pode ocorrer mais de uma vez. As restrições do destino tornam a gravação do efeito idempotente.
- São três tentativas por rodada com esperas de 1 e 2 segundos. Timeout HTTP do destino de 1 segundo. Respostas 4xx vão direto à quarentena. O operador pode iniciar uma rodada adicional por tarefa. O controle conserva os eventos das duas rodadas.
- O status `success` do n8n confirma a execução técnica do workflow. Um recibo confirma efeito remoto. O estado de negócio só muda após os recibos necessários. Notificações e alertas são assíncronos e têm seus próprios estados de entrega.
- A recuperação segue adiante com provas já registradas. O laboratório não cria contas, acessos ou outros efeitos irreversíveis. Cancelamento empresarial com estorno de efeitos remotos exigiria contratos explícitos de cada sistema e está fora deste protótipo.
- O SQLite do controle serializa escritores e o destino valida sua própria unicidade. Não há transação distribuída envolvendo os dois bancos. Durante falhas, o destino pode estar à frente do controle até a reconciliação.
