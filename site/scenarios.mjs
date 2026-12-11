const step = (state, event, decision) => ({ state, event, decision });
const queued = (event) => step("Em processamento", event);
const done = (event = "Notificação confirmada.") => step("Concluída", event);
const refused = step("Recusada", "Decisão registrada. Notificação adicionada à fila.");
const rejection = [refused, step("Recusada", "Notificação de recusa confirmada.")];
const rejectedInput = step("Entrada rejeitada", "HTTP 422: falta o campo área. Nenhuma tarefa foi criada.");
const admission = [
  queued("Campos e política sintética conferidos. RH entrou na fila."),
  queued("RH confirmou os dados. Gestor liberado."),
  queued("Gestor confirmou. TI e Facilities entraram em filas independentes."),
];
const movement = step("Aguardando aprovação", "Unidade e área validadas. Encaminhada à fila do HRBP.", "approval");
const approved = [
  queued("Aprovação registrada. Movimentação sintética liberada."),
  done("Registro da movimentação confirmado. Notificação adicionada à fila."),
  done(),
];
const scenario = (id, label, summary, steps, defaultDecision, afterDecision) =>
  ({ id, label, summary, steps, defaultDecision, afterDecision });

export const scenarios = [
  scenario("valid-admission", "Admissão válida", "Prepare uma admissão entre cinco equipes.", [
    ...admission, queued("TI e Facilities confirmaram a preparação. Treinamento liberado."),
    done("Treinamento confirmado. Todas as cinco equipes concluíram."), done(),
  ]),
  scenario("missing-fields", "Campos ausentes", "Envie uma admissão sem a área obrigatória.", [rejectedInput]),
  scenario("duplicate", "Solicitação duplicada", "Reenvie o mesmo pedido de comprovante.", [
    queued("Solicitação aceita. Serviço de documentos acionado."),
    queued("A mesma chave retorna o identificador existente. Uma alteração do conteúdo retorna HTTP 409."),
    done("Comprovante sintético confirmado uma vez."), done(),
  ]),
  scenario("approved", "Movimentação aprovada", "Autorize uma transferência interna fictícia.",
    [movement], "approve", approved),
  scenario("rejected", "Movimentação recusada", "Registre uma recusa na fila de aprovação.",
    [movement], "reject", approved),
  scenario("destination-unavailable", "Destino indisponível", "Recupere uma admissão com falha parcial.", [
    ...admission, queued("Facilities confirmou. TI retornou HTTP 503. Retentativas em 1 s e 2 s."),
    step("Bloqueada", "TI esgotou três tentativas e foi para quarentena. Treinamento permanece pendente.", "recovery"),
  ], "recover", [
    queued("O prazo expirou e o alerta foi entregue. O operador liberou outra rodada. TI confirmou e habilitou Treinamento."),
    done("As cinco equipes têm efeito confirmado."), done(),
  ]),
  scenario("timeout-recovery", "Timeout com recuperação", "A resposta do serviço financeiro se perde após o registro.", [
    queued("Ajuste de centro de custo encaminhado à fila Financeiro."),
    queued("Destino gravou o efeito. A resposta excedeu o timeout. Retentativa agendada."),
    done("Mesmo identificador recuperou o recibo anterior sem duplicar o efeito."), done(),
  ]),
  scenario("exception-review", "Exceção revisada", "Encaminhe uma categoria desconhecida à revisão humana.", [
    step("Em revisão", "A regra classificou a solicitação como exceção. A fila humana recebeu o caso.", "review"),
  ], "route", [queued("Revisão registrada. Caso roteado para Cadastro."), done("Cadastro confirmou o efeito."), done()]),
];

export class Simulation {
  constructor(scenario) {
    this.scenario = scenario;
    this.steps = [...scenario.steps];
    this.history = [];
    this.pending = null;
  }

  get canAdvance() { return !this.pending && this.history.length < this.steps.length; }

  advance() {
    if (!this.canAdvance) return;
    const current = this.steps[this.history.length];
    this.history.push(current);
    this.pending = current.decision;
  }

  decide(action) {
    const choices = { approval: ["approve", "reject"], review: ["route", "reject"], recovery: ["recover"] };
    if (!choices[this.pending]?.includes(action)) return;
    this.pending = null;
    this.steps.push(...(action === "reject" ? rejection : this.scenario.afterDecision));
    this.advance();
  }
}
