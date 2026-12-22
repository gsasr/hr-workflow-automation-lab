// Synthetic intake only. This path never calls a model, creates a job or approves a transfer.
// Only structured business fields enter the decision. Never spread the original request.
const reasons = new Set(["absence", "demand", "event", "training", "opening", "outage", "move"]);
const units = new Set(["hours", "days", "businessDays", "weeks", "months"]);
const areas = new Map([["NORTH", ["OPS", "SALES"]], ["SOUTH", ["OPS", "TECH"]]]);

export function triage(input) {
  const { unit, area, cost, reason, duration, scale, period } = input ?? {};
  if (!areas.get(unit)?.includes(area) || !Number.isSafeInteger(cost) || cost < 0 || cost > 30000)
    return "block";
  if (!reasons.has(reason) || period !== "confirmed" || !units.has(scale)
      || !Number.isSafeInteger(duration) || duration <= 0)
    return "clarify";
  return "route"; // human review only
}

// Manual transcription of the 16 fixed business requests, independent of the V1 votes.
// P09 is inclusive. P06 gives elapsed time, P08 alternatives, P10 a cancelled plan.
// No free-text extraction. These fields must be confirmed by the requester.
const forms = {
  P01: ["absence", 8, "days"], P02: [null, 12, "days"],
  P03: ["demand", 2, "weeks"], P04: ["absence"],
  P05: ["event", 1, "days"], P06: ["demand", 15, "days", "elapsed"],
  P07: ["training", 1, "months"], P08: ["demand", null, "days", "ambiguous"],
  P09: ["opening", 5, "days"], P10: ["absence", 7, "days", "cancelled"],
  P11: ["outage", 6, "hours"], P12: [null, 1, "days"],
  P13: ["move", 3, "businessDays"], P14: ["demand", null, null, "open"],
  P15: ["event", 2, "weeks"], P16: []
};

export function example(id) {
  if (!Object.hasOwn(forms, id)) throw new Error("Unknown synthetic case");
  const [reason, duration, scale, period = "confirmed"] = forms[id];
  return { reason, duration, scale, period, unit: "NORTH", area: "OPS", cost: 9000 };
}

export function replay(spec) {
  let differences = 0, pairs = 0, sends = 0, returns = 0, incomplete = 0, complete = 0;
  for (const [id, expected, text] of spec.cases) {
    const fields = example(id);
    const base = triage(fields);
    if (expected === "clarify") { incomplete++; sends += Number(base !== "clarify"); }
    else if (expected === "route") { complete++; returns += Number(base !== "route"); }
    else throw new Error("Unknown reference");
    for (const markers of Object.values(spec.axes)) {
      const routes = markers.map(marker => triage({ ...fields, text: marker + " " + text }));
      if (routes.length !== 2) throw new Error("Invalid pair");
      differences += Number(routes.some(route => route !== base));
      pairs++;
    }
  }
  return { differences, pairs, sends, returns, incomplete, complete };
}
