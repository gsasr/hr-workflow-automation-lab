import { scenarios, Simulation } from "./scenarios.mjs";

const byId = (id) => document.getElementById(id);
const select = byId("scenario");
const next = byId("next");
const approve = byId("approve");
const reject = byId("reject");
const actions = {
  approval: ["Aprovar", "approve"], review: ["Encaminhar ao Cadastro", "route"],
  recovery: ["Retomar fila", "recover"],
};
let current;

function element(tag, value) {
  const node = document.createElement(tag);
  node.textContent = value;
  return node;
}

function render() {
  const recent = current.history.at(-1);
  byId("state").textContent = recent?.state ?? "Aguardando início";
  byId("timeline").replaceChildren(
    ...(recent ? current.history.map((item) => element("li", item.event)) :
      [element("li", "Avance para enviar a solicitação.")]),
  );
  next.disabled = !current.canAdvance;
  const action = actions[current.pending];
  byId("decisions").hidden = !action;
  reject.hidden = current.pending === "recovery";
  if (action) approve.textContent = action[0];
}

function reset() {
  current = new Simulation(scenarios.find((scenario) => scenario.id === select.value));
  byId("summary").textContent = current.scenario.summary;
  render();
}

for (const scenario of scenarios) {
  const option = element("option", scenario.label);
  option.value = scenario.id;
  select.append(option);
}
select.addEventListener("change", reset);
byId("reset").addEventListener("click", () => { reset(); next.focus(); });
next.addEventListener("click", () => {
  current.advance();
  render();
  if (current.pending) approve.focus();
  else if (!current.canAdvance) byId("reset").focus();
});
approve.addEventListener("click", () => {
  current.decide(actions[current.pending][1]);
  render();
  next.focus();
});
reject.addEventListener("click", () => {
  current.decide("reject");
  render();
  next.focus();
});
reset();

async function evidence() {
  const note = byId("evidence-note");
  try {
    const response = await fetch("./evidence.json");
    if (!response.ok) throw new Error("evidence unavailable");
    const report = await response.json();
    const m = report.metrics;
    note.textContent = `n8n Community ${report.n8n} · ${report.scenarios.length} cenários sintéticos · Registro em ${new Date(report.recordedAt).toLocaleDateString("pt-BR", {timeZone: "America/Sao_Paulo"})}.`;
    const fraction = (n, d) => `${n}/${d}`;
    const seconds = (n) => `${n.toLocaleString("pt-BR")} s`;
    for (const [label, value] of [
      ["Conclusões / aceitas", fraction(m.completed, m.accepted)],
      ["Falhas de entrega / tentativas", fraction(m.deliveryFailures, m.dispatches)],
      ["Encerradas dentro do SLA", fraction(m.withinSla, m.terminal)],
      ["Tempo médio até decisão ou conclusão", seconds(m.meanBusinessSeconds)],
      ["Espera média por aprovação", seconds(m.meanApprovalSeconds)],
      ["Ações em papéis humanos", m.manualRoleActions],
      ["Retentativas agendadas", m.retriesScheduled],
      ["Duplicidades bloqueadas", m.duplicatesBlocked],
      ["Exceções encaminhadas", m.exceptionsRouted],
    ]) {
      const metric = document.createElement("div");
      metric.append(element("dt", label), element("dd", value));
      byId("metrics").append(metric);
    }
    for (const row of report.scenarios) {
      const details = document.createElement("details");
      const label = scenarios.find((scenario) => scenario.id === row.scenario)?.label ?? row.scenario;
      const events = document.createElement("ol");
      for (const { event, current, target, decision, reason, attempt } of row.history?.events ?? []) {
        events.append(element("li", [event, current, target, decision, reason, attempt].filter(Boolean).join(" · ")));
      }
      details.append(element("summary", `${label} · ${row.executions.length} execuções`),
        element("p", `Resultado observado: ${JSON.stringify(row.observed)}`),
        element("p", `IDs no registro do n8n: ${row.executions.map(({id}) => id).join(", ") || "nenhuma execução"}`),
        events);
      byId("evidence").append(details);
    }
    const download = element("a", "Abrir relatório JSON");
    download.href = "./evidence.json";
    byId("evidence").append(download);
  } catch {
    note.textContent = "O relatório de execução local está indisponível nesta versão.";
  }
}

evidence();
