# Avaliação do laboratório

O [relatório de execução](../site/evidence.json) contém a solicitação sintética, o resultado esperado, a observação, os eventos intermediários, as tarefas, os recibos de destino e o vínculo com o identificador de execução no SQLite do n8n. Os horários e IDs são gerados durante a execução. Ausência de eventos de n8n em entradas rejeitadas é esperada.

| Caso | Resultado que o teste exige |
| --- | --- |
| Admissão válida | Cinco equipes confirmam tarefas na ordem de dependências e a notificação é entregue |
| Campos ausentes | HTTP 422 antes da abertura da solicitação |
| Solicitação duplicada | Reenvio devolve o mesmo ID; alteração com a mesma chave retorna 409 |
| Aprovação | Decisão autorizada libera registro sintético e notificação |
| Recusa | Decisão encerra o pedido; apenas a notificação é enviada |
| Destino indisponível | TI esgota retentativas; Facilities permanece confirmado; retomada libera Treinamento |
| Timeout depois do efeito | O segundo envio recupera o recibo de Financeiro e preserva um único efeito |
| Triagem de exceção | O pedido aguarda revisão, segue para Cadastro e é concluído |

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
