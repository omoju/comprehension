// The Worker's request handling, with a stand-in for the model. No key, no network.
import assert from "node:assert/strict";
import { test } from "node:test";
import worker, { answer } from "../src/index.js";

const env = { PAGES_BASE: "https://pages.example.com/stories/", ALLOWED_ORIGIN: "https://pages.example.com", MODEL: "claude-opus-5-5" };
const facts = {
  system: "s", schema: {}, instruction: "i", page: { a: 1 },
  stops: { s1: { tests: ["test if match"], brief: { this_stop: "s1" } } },
  check: { specs: ["s1"], lengths: {}, told: [] },
};
const call = (method, path, body, origin = env.ALLOWED_ORIGIN) =>
  worker.fetch(new Request(`https://guide.example.com${path}`, { method, headers: { Origin: origin }, body }), env);

test("a claimed run that is not at the stop comes back as a guess", async () => {
  let sent;
  const client = { beta: { messages: { create: async req => { sent = req; return {
    stop_reason: "end_turn", model: "claude-opus-5-5", usage: {},
    content: [{ type: "thinking", thinking: "" }, { type: "text", text: JSON.stringify({ answer: [
      { text: "It ran.", ground: "run", cite: { test: "test if match", spec: null, file: null, lines: null, source: null } },
      { text: "It also ran here.", ground: "run", cite: { test: "test made up", spec: null, file: null, lines: null, source: null } },
    ] }) }] }; } } } };
  const got = await answer(client, "claude-opus-5-5", facts, "s1", "What ran?");
  assert.equal(got.downgraded, 1);
  assert.deepEqual(got.answer.map(s => s.ground), ["run", "guess"]);
  assert.equal(sent.model, "claude-opus-5-5");
  assert.ok(sent.messages[0].content.endsWith("What ran?"));
  assert.equal(sent.system[1].cache_control.type, "ephemeral");
});

test("a refusal is an error, never an answer", async () => {
  const client = { beta: { messages: { create: async () => ({ stop_reason: "refusal", content: [] }) } } };
  await assert.rejects(answer(client, "m", facts, "s1", "q"));
});

test("only the page's own site may ask, and only at /ask/<story>", async () => {
  assert.equal((await call("GET", "/ask/werkzeug-pr3308")).status, 200);
  assert.equal((await call("GET", "/")).status, 404);
  assert.equal((await call("POST", "/ask/..%2Fsecret", "{}")).status, 404);
  const other = await call("POST", "/ask/werkzeug-pr3308", "{}", "https://elsewhere.example.com");
  assert.equal(other.status, 403);
  assert.equal(other.headers.get("Access-Control-Allow-Origin"), null);
  assert.equal((await call("GET", "/ask/werkzeug-pr3308")).headers.get("Access-Control-Allow-Origin"), env.ALLOWED_ORIGIN);
});

test("a browser's permission request before a question is answered, with the page's site allowed", async () => {
  const res = await call("OPTIONS", "/ask/werkzeug-pr3308");
  assert.equal(res.status, 204);
  assert.equal(res.headers.get("Access-Control-Allow-Origin"), env.ALLOWED_ORIGIN);
  assert.match(res.headers.get("Access-Control-Allow-Methods"), /POST/);
  assert.equal((await call("OPTIONS", "/ask/werkzeug-pr3308", undefined, "https://elsewhere.example.com")).headers.get("Access-Control-Allow-Origin"), null);
});
