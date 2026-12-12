// The same check as sentence_errors() and soften() in codestory/guide.py, for the hosted guide.
// test/cases.json is written by the Python version; test/check.test.mjs holds this copy to it.

const GROUNDS = ["run", "read", "told", "count", "guess", "unknown"];
const ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split(" ");
const TENS = "twenty thirty forty fifty sixty seventy eighty ninety".split(" ");
const numberWord = n => n >= 0 && n < 20 ? ONES[n] : n < 100 ? TENS[Math.floor(n / 10) - 2] + (n % 10 ? "-" + ONES[n % 10] : "") : null;

/** Does the sentence state this number, as digits or as a word? */
export function saysNumber(text, n) {
  const words = String(text).toLowerCase().replaceAll(",", "").match(/[a-z]+(?:-[a-z]+)?|\d+/g) || [];
  return words.includes(String(n)) || words.includes(numberWord(n));
}
const CITE = ["test", "spec", "file", "lines", "source"];

/** Does this sentence's ground hold? `tests` are the runs at the stop; `facts` is ask.json's "check". */
export function holds(s, tests, facts) {
  if (!s || typeof s !== "object" || Array.isArray(s) || !String(s.text ?? "").trim()) return false;
  const g = s.ground, cite = s.cite || {};
  if (!GROUNDS.includes(g)) return false;
  if (g === "run") return tests.includes(cite.test);
  if (g === "read") {
    if (cite.spec) return facts.specs.includes(cite.spec);
    if (!cite.file) return false;
    const m = /^(\d+)-(\d+)$/.exec(cite.lines || "");
    const n = Object.hasOwn(facts.lengths, cite.file) ? facts.lengths[cite.file] : null;
    return n !== null && !!m && 1 <= Number(m[1]) && Number(m[1]) <= Number(m[2]) && Number(m[2]) <= n;
  }
  if (g === "count") return Object.hasOwn(facts.counts || {}, cite.source ?? "") && saysNumber(s.text, facts.counts[cite.source]);
  if (g === "told") return facts.told.includes(cite.source);
  return !Object.values(cite).some(Boolean); // a guess or an unknown takes no cite
}

/** A live answer cannot be sent back for repair: a ground that does not hold becomes a guess. Returns how many. */
export function soften(sentences, tests, facts) {
  let n = 0;
  for (const s of sentences) {
    if (!holds(s, tests, facts)) {
      s.ground = "guess";
      s.cite = Object.fromEntries(CITE.map(k => [k, null]));
      n += 1;
    }
  }
  return n;
}
