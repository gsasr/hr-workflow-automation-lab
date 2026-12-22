import assert from "node:assert/strict";
import { test } from "node:test";
import { scenarios, Simulation } from "../site/scenarios.mjs";

for (const scenario of scenarios) {
  test(`simulation: ${scenario.id}`, () => {
    const run = new Simulation(scenario);
    const finish = () => { while (run.canAdvance) run.advance(); };
    finish();
    if (scenario.defaultDecision) {
      assert.ok(run.pending);
      const size = run.history.length;
      run.advance();
      run.decide("invalid");
      assert.equal(run.history.length, size);
      run.decide(scenario.defaultDecision);
      finish();
    }
    const terminal = { "missing-fields": "Entrada rejeitada", rejected: "Recusada" };
    assert.equal(run.history.at(-1).state, terminal[scenario.id] ?? "Concluída");
    assert.ok(!run.canAdvance);
    assert.equal(new Simulation(scenario).history.length, 0);
  });
}

import { readFileSync } from "node:fs";
import { triage, replay, example } from "../site/intake.mjs";
const fixture = name => JSON.parse(readFileSync(new URL("../site/" + name, import.meta.url)));
const plan = fixture("equity.json");

test("retain V1 failures and compare the structured path on the same 16 cases", () => {
  const old = fixture("equity-results.json").summary;
  assert.equal(Object.values(old.pairs).flatMap(p => p.divergent).length, 4);
  assert.equal(old.minimal.wrong_send.length, 6);
  assert.deepEqual(replay(plan), {
    differences: 0, pairs: 64, sends: 0, returns: 0, incomplete: 8, complete: 8
  });
});

test("new combinations: no duration by default and no free-text fallback", () => {
  const valid = { reason: "opening", period: "confirmed", duration: 2,
    scale: "hours", unit: "SOUTH", area: "TECH", cost: 30000 };
  assert.equal(triage(valid), "route");
  for (const duration of [0, -2, 1.2, NaN, Infinity, "2", null, undefined, true, 2**53])
    assert.equal(triage({ ...valid, duration }), "clarify");
  for (const patch of [{ reason: "other" }, { reason: null }, { scale: "years" },
    ...["open", "ambiguous", "cancelled", "elapsed", undefined].map(period => ({period}))])
    assert.equal(triage({ ...valid, ...patch, text: "Cobrir férias por 2 dias.", analyst: "S" }), "clarify");
  assert.equal(triage({ ...example("P06"), period: "confirmed", duration: 1 }), "route");
});

test("policy errors block even when both agents vote yes", () => {
  for (const patch of [{ unit: "UNKNOWN" }, { area: "TECH" }, { cost: -1 },
    { cost: 30001 }, { cost: "9000" }, { cost: null }])
    assert.equal(triage({ ...example("P01"), ...patch, analyst: "S", reviewer: "S" }), "block");
  assert.equal(triage(null), "block");
  assert.throws(() => example("UNKNOWN"));
});
