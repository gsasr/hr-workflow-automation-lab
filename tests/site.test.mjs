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
