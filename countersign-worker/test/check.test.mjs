import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { holds, soften } from "../src/check.js";

const { tests, facts, cases } = JSON.parse(readFileSync(new URL("./cases.json", import.meta.url)));

test("the JavaScript check agrees with the Python check on every case", () => {
  for (const c of cases) assert.equal(holds(c.sentence, tests, facts), c.holds, JSON.stringify(c.sentence));
});

test("a sentence whose ground does not hold becomes a guess with no cite", () => {
  const sentences = cases.filter(c => c.sentence && typeof c.sentence === "object").map(c => structuredClone(c.sentence));
  const failing = cases.filter(c => c.sentence && typeof c.sentence === "object" && !c.holds).length;
  assert.equal(soften(sentences, tests, facts), failing);
  for (const s of sentences) assert.ok(holds(s, tests, facts) || !String(s.text ?? "").trim());
});
