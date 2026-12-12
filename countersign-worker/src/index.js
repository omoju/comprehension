// Countersign's live guide, hosted. One job: answer a question about one stop of one published page.
//
//   GET  /ask/<story>   -> {"live": true, "model": "..."}
//   POST /ask/<story>   {"question": "...", "stop": "<stop id>"}
//                       -> {"answer": [{text, ground, cite}, ...], "downgraded": n, "model": "..."}
//
// Everything the model is given comes from <PAGES_BASE><story>/ask.json, a public file written by
// codestory/approve_host.py from the same data the page shows. Every sentence of the answer is checked
// (src/check.js); a claimed source that does not resolve is shown as a guess. Nothing is stored.

import Anthropic from "@anthropic-ai/sdk";
import { soften } from "./check.js";

const STORY = /^[a-z0-9][a-z0-9-]{0,80}$/;

function reply(env, origin, status, body) {
  const allowed = origin && origin === env.ALLOWED_ORIGIN;
  // A 204 (the answer to a browser's permission request before a POST) must carry no body: a Response built
  // with one throws, and the browser then refuses every question.
  return new Response(status === 204 ? null : JSON.stringify(body), {
    status,
    headers: {
      "Content-Type": "application/json; charset=utf-8",
      "Cache-Control": "no-store",
      "Vary": "Origin",
      ...(allowed ? { "Access-Control-Allow-Origin": origin, "Access-Control-Allow-Headers": "Content-Type",
                      "Access-Control-Allow-Methods": "GET, POST, OPTIONS" } : {}),
    },
  });
}

async function pageFacts(env, story) {
  const res = await fetch(new URL(`${story}/ask.json`, env.PAGES_BASE), { cf: { cacheTtl: 300, cacheEverything: true } });
  return res.ok ? res.json() : null;
}

export async function answer(client, model, facts, stop, question) {
  const here = facts.stops[stop];
  const res = await client.beta.messages.create({
    model,
    max_tokens: 3000,
    betas: ["server-side-fallback-2026-07-01"],
    fallbacks: "default",
    output_config: { effort: "low", format: { type: "json_schema", schema: facts.schema } },
    system: [
      { type: "text", text: facts.system },
      // the same for every question about this page, so it is read from the cache after the first
      { type: "text", text: `<page>\n${JSON.stringify(facts.page)}\n</page>`, cache_control: { type: "ephemeral" } },
    ],
    messages: [{ role: "user", content: `${JSON.stringify(here.brief, null, 1)}\n\n${facts.instruction}\n\n` +
      `The person is at stop ${JSON.stringify(stop)} and asks:\n\n${question}` }],
  });
  if (res.stop_reason === "refusal") throw new Error("the model declined");
  if (res.stop_reason === "max_tokens") throw new Error("the answer was cut off");
  const text = res.content.find(b => b.type === "text")?.text;
  const sentences = JSON.parse(text).answer;
  return { answer: sentences, downgraded: soften(sentences, here.tests, facts.check), model: res.model, usage: res.usage };
}

export default {
  async fetch(request, env) {
    const origin = request.headers.get("Origin");
    const m = /^\/ask\/([^/]+)\/?$/.exec(new URL(request.url).pathname);
    if (request.method === "OPTIONS") return reply(env, origin, 204, {});
    if (!m || !STORY.test(m[1])) return reply(env, origin, 404, { error: "There is nothing here." });
    if (request.method === "GET") return reply(env, origin, 200, { live: true, model: env.MODEL });
    if (request.method !== "POST") return reply(env, origin, 405, { error: "Send a question and the stop it is about." });
    if (origin !== env.ALLOWED_ORIGIN) return reply(env, origin, 403, { error: "The guide answers only from its own page." });

    const who = request.headers.get("CF-Connecting-IP") || "unknown";
    if (env.ASK_LIMIT && !(await env.ASK_LIMIT.limit({ key: who })).success)
      return reply(env, origin, 429, { error: "The guide is taking a breath. Ask again in a minute." });

    let question, stop;
    try {
      const asked = JSON.parse((await request.text()).slice(0, 20000));
      question = String(asked.question).trim().slice(0, 2000);
      stop = String(asked.stop);
    } catch { return reply(env, origin, 400, { error: "Send a question and the stop it is about." }); }

    const facts = await pageFacts(env, m[1]);
    if (!facts) return reply(env, origin, 404, { error: "The guide does not know this page." });
    if (!question || !Object.hasOwn(facts.stops, stop))
      return reply(env, origin, 400, { error: "Send a question and the stop it is about." });

    try {
      const client = new Anthropic({ apiKey: env.ANTHROPIC_API_KEY, maxRetries: 1 });
      const { answer: sentences, downgraded, model } = await answer(client, env.MODEL, facts, stop, question);
      return reply(env, origin, 200, { answer: sentences, downgraded, model });
    } catch (e) { // the page says the guide could not answer; it never makes an answer up
      const kind = e instanceof Anthropic.RateLimitError ? "it is busy"
        : e instanceof Anthropic.AuthenticationError || e instanceof Anthropic.PermissionDeniedError ? "its key was refused"
        : e instanceof Anthropic.APIError ? `the model call failed (${e.status ?? "no status"})`
        : "its answer could not be read";
      console.error("ask failed:", e?.name, String(e?.message).slice(0, 300));
      return reply(env, origin, 502, { error: `The guide could not answer: ${kind}.` });
    }
  },
};
