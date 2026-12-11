# Avaliação do laboratório

O [relatório de execução](../site/evidence.json) contém a solicitação sintética, o resultado esperado, a observação, os eventos intermediários, as tarefas, os recibos de destino e o vínculo com o identificador de execução no SQLite do n8n. Os horários e IDs são gerados durante a execução. Ausência de eventos de n8n em entradas rejeitadas é esperada.

Em 10/12/2026, os oito testes integrados passaram em n8n Community 2.50.9 e Node.js 24.12.0 no Windows. Foram registradas 36 execuções nos três workflows. A coluna final conta também despachos que constataram fila vazia ou tarefa ainda em espera.

| Caso | Resultado observado | Execuções n8n |
| --- | --- | ---: |
| Admissão válida | Cinco equipes confirmaram tarefas na ordem correta e a notificação foi entregue | 6 |
| Campos ausentes | HTTP 422 antes da abertura da solicitação | 0 |
| Solicitação duplicada | Reenvio devolveu o mesmo ID. Alteração com a mesma chave retornou 409 | 2 |
| Aprovação | Decisão em papel autorizado liberou registro sintético e notificação | 3 |
| Recusa | Decisão encerrou o pedido. O destino recebeu apenas a notificação | 2 |
| Destino indisponível | TI foi para quarentena após três falhas. Facilities permaneceu confirmado. Alerta de SLA foi entregue e a retomada liberou Treinamento | 16 |
| Timeout depois do efeito | A segunda tentativa recuperou o recibo de Financeiro e preservou um único efeito | 5 |
| Triagem de exceção | O pedido aguardou revisão, seguiu para Cadastro e foi concluído | 2 |

Foram concluídas seis das sete solicitações aceitas. Uma foi recusada. Seis encerramentos respeitaram o SLA. O tempo médio até encerramento foi de 3,840 s e a espera média pela aprovação simulada foi de 0,129 s. Houve quatro falhas em 26 entregas tentadas, três retentativas agendadas, quatro ações em papéis humanos, uma duplicidade bloqueada, uma exceção roteada e uma quarentena.

O CLI do n8n reexportou os três workflows publicados. Nomes, nós, conexões e configurações corresponderam aos JSONs versionados. A comparação e a inspeção dos JSONs verificaram referências de credenciais por ID e URLs exclusivamente de loopback.

- [Captura desktop](../evidence/desktop.png) e [captura mobile](../evidence/mobile.png)
- [Painel com as evidências registradas do n8n](../evidence/recorded-n8n.png)
- [Vídeo demonstrativo](../evidence/demonstracao.webm)
- [Relatório de navegador](../evidence/browser-checks.json)

## Indicadores reproduzíveis

- **Conclusão** é a quantidade de solicitações em `completed` dividida pelas aceitas. Pedidos recusados aparecem no denominador. Entrada com erro não é aceita. Duplicata não cria solicitação.
- **Tempo de negócio** vai de aceite até conclusão ou recusa. **Espera por aprovação** vai de aceite até decisão do aprovador. Ambos usam os relógios sintéticos do livro de auditoria, em segundos.
- **Intervenções** incluem decisões e retomada em papel autorizado. A suíte automatizada representa esses papéis. Use `--manual` para observar confirmação interativa das decisões.
- **Falhas de entrega** são eventos `delivery_failed` sobre eventos `dispatch`. Um HTTP 503 tratado pode aparecer em uma execução técnica bem-sucedida do n8n.
- **Retentativas**, **duplicidades**, **exceções** e **quarentenas** são contagens dos eventos específicos.
- **SLA** é o número de solicitações encerradas até seu prazo dividido pelas encerradas. Os prazos da bancada são 20 s para admissão, 30 s para movimentação e 25 s para serviços.

O laboratório mede a amostra sintética. Para estimar esforço em outro contexto seria necessário observar volume, tempo de manipulação e a proporção que exige intervenção. Como exercício ilustrativo, 100 pedidos mensais com 2 minutos a menos de manipulação cada somariam 200 minutos mensais sob essas premissas. A suíte não mediu economia, custo empresarial ou produtividade em produção.

## IA aplicada

A classificação determinística usa categorias explícitas, campos fechados e uma fila de exceções. Um classificador local poderia interpretar texto livre, mas exigiria um conjunto rotulado de solicitações, avaliação de erros e recusas e validação da saída. Esta versão aceita entrada estruturada. As respostas do navegador são simuladas, e o relatório do n8n registra execuções técnicas reais. A camada de classificação usa regras com revisão humana de exceções.

## Escopo de validação

Os testes de Python exercitam contratos, autenticação por papel, IDs manipulados, tamanho e formato de entrada, exclusão de dados inesperados, concorrência de solicitação, concorrência de efeito, lease, rotação de tentativas, quarentena, recuperação limitada, alerta de SLA e integridade dos workflows. O teste simples de desempenho envia 100 solicitações em SQLite. O teste de navegador verifica a interação, foco, responsividade, erros de JavaScript e regras automáticas de acessibilidade. A varredura automática cobre parte dos critérios WCAG.

Resultado local: oito testes de Python, oito testes de cenários JavaScript e verificações Chromium em 1440 px e 390 px. O axe-core não detectou violações nas duas páginas nos tamanhos testados. Os testes não substituem avaliação humana de acessibilidade. A configuração de CI executa os testes e valida os workflows no runner padrão antes do deploy.
