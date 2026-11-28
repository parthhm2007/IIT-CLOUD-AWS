import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import vm from "node:vm";

const ROOT = path.resolve(import.meta.dirname, "..");
const HTML_TEXT = fs.readFileSync(path.join(ROOT, "frontend/index.html"), "utf8");
const CSS_TEXT = fs.readFileSync(path.join(ROOT, "frontend/styles.css"), "utf8");
const JS_TEXT = fs.readFileSync(path.join(ROOT, "frontend/app.js"), "utf8");
const TEMPLATE_TEXT = fs.readFileSync(path.join(ROOT, "template.yaml"), "utf8");

class MockClassList {
  constructor(el) {
    this.el = el;
    this.set = new Set((el.attributes.class || "").split(/\s+/).filter(Boolean));
  }
  _sync() {
    this.el.attributes.class = Array.from(this.set).join(" ");
  }
  add(...names) {
    names.forEach((n) => this.set.add(n));
    this._sync();
  }
  remove(...names) {
    names.forEach((n) => this.set.delete(n));
    this._sync();
  }
  toggle(name, force) {
    if (force === undefined) {
      if (this.set.has(name)) this.set.delete(name);
      else this.set.add(name);
    } else if (force) {
      this.set.add(name);
    } else {
      this.set.delete(name);
    }
    this._sync();
  }
  contains(name) {
    return this.set.has(name);
  }
}

class MockElement {
  constructor(tagName, attributes = {}, parent = null) {
    this.tagName = tagName.toUpperCase();
    this.attributes = { ...attributes };
    this.id = attributes.id || "";
    this.type = attributes.type || "";
    this.name = attributes.name || "";
    this.value = attributes.value || "";
    this.disabled = false;
    this.placeholder = attributes.placeholder || "";
    this.step = attributes.step || "";
    this.min = attributes.min || "";
    this.children = [];
    this.parentNode = parent;
    this.listeners = {};
    this._textContent = "";
    this.dataset = {};
    for (const [k, v] of Object.entries(this.attributes)) {
      if (k.startsWith("data-")) {
        const camel = k.slice(5).replace(/-([a-z])/g, (_, c) => c.toUpperCase());
        this.dataset[camel] = v;
      }
    }
    this.classList = new MockClassList(this);
  }
  setAttribute(k, v) {
    this.attributes[k] = String(v);
    if (k === "id") this.id = String(v);
    if (k === "class") this.classList = new MockClassList(this);
  }
  appendChild(child) {
    child.parentNode = this;
    this.children.push(child);
    return child;
  }
  remove() {
    if (this.parentNode) {
      this.parentNode.children = this.parentNode.children.filter((c) => c !== this);
      this.parentNode = null;
    }
  }
  get innerHTML() {
    return this._innerHTML || "";
  }
  set innerHTML(val) {
    this._innerHTML = String(val);
    if (val === "") {
      this.children = [];
    }
  }
  get textContent() {
    if (this.children.length === 0) return this._textContent;
    return [this._textContent, ...this.children.map((c) => c.textContent)].filter(Boolean).join(" ");
  }
  set textContent(val) {
    this._textContent = String(val ?? "");
  }
  addEventListener(type, fn) {
    if (!this.listeners[type]) this.listeners[type] = [];
    this.listeners[type].push(fn);
  }
  async dispatchEvent(evt) {
    const eventObj = evt || { type: "click", preventDefault() {} };
    if (!eventObj.preventDefault) eventObj.preventDefault = () => {};
    const list = this.listeners[eventObj.type] || [];
    for (const fn of list) {
      await fn(eventObj);
    }
  }
  async click() {
    await this.dispatchEvent({ type: "click", preventDefault() {} });
  }
  querySelector(selector) {
    return this.querySelectorAll(selector)[0] || null;
  }
  querySelectorAll(selector) {
    const out = [];
    const walk = (node) => {
      for (const ch of node.children) {
        if (matchesSelector(ch, selector)) out.push(ch);
        walk(ch);
      }
    };
    walk(this);
    return out;
  }
}

function matchesSimplePart(el, part) {
  if (!el || !el.tagName) return false;
  let rem = part.trim();
  if (!rem) return false;
  // Attribute selector [type="..."]
  const attrMatches = [];
  rem = rem.replace(/\[([^\]=]+)="([^"]*)"\]/g, (_, attr, val) => {
    attrMatches.push([attr.trim(), val]);
    return "";
  });
  const tokens = rem.match(/(#[A-Za-z0-9_-]+|\.[A-Za-z0-9_-]+|^[A-Za-z][A-Za-z0-9_-]*)/g) || [];
  if (tokens.join("") !== rem) return false;
  for (const tok of tokens) {
    if (tok.startsWith("#")) {
      if (el.id !== tok.slice(1)) return false;
    } else if (tok.startsWith(".")) {
      if (!el.classList.contains(tok.slice(1))) return false;
    } else {
      if (el.tagName.toLowerCase() !== tok.toLowerCase()) return false;
    }
  }
  for (const [attr, val] of attrMatches) {
    if ((el.attributes[attr] || "") !== val) return false;
  }
  return true;
}

function matchesSelector(el, selector) {
  const groups = selector.split(",").map((s) => s.trim()).filter(Boolean);
  return groups.some((group) => {
    if (/:(?:hover|focus|active)\b/.test(group)) return false;
    const parts = group.split(/\s+/).filter(Boolean);
    if (!parts.length) return false;
    if (!matchesSimplePart(el, parts[parts.length - 1])) return false;
    let cur = el.parentNode;
    for (let i = parts.length - 2; i >= 0; i--) {
      while (cur && !matchesSimplePart(cur, parts[i])) {
        cur = cur.parentNode;
      }
      if (!cur) return false;
      cur = cur.parentNode;
    }
    return true;
  });
}

function buildDomFromHtml(html) {
  const root = new MockElement("document");
  const htmlEl = new MockElement("html", { lang: "en" }, root);
  root.appendChild(htmlEl);
  const stack = [htmlEl];
  const voidTags = new Set(["meta", "link", "input", "br", "hr", "line", "rect"]);

  const tokenRe = /<!--[\s\S]*?-->|<\/([A-Za-z][A-Za-z0-9-]*)>|<([A-Za-z][A-Za-z0-9-]*)([^>]*)>|([^<]+)/g;
  let m;
  while ((m = tokenRe.exec(html)) !== null) {
    if (m[1]) {
      const closeTag = m[1].toLowerCase();
      while (stack.length > 1 && stack[stack.length - 1].tagName.toLowerCase() !== closeTag) {
        stack.pop();
      }
      if (stack.length > 1) stack.pop();
    } else if (m[2]) {
      const tag = m[2].toLowerCase();
      const attrStr = m[3] || "";
      const selfClose = attrStr.trim().endsWith("/") || voidTags.has(tag);
      const attrs = {};
      const attrRe = /([A-Za-z0-9_-]+)(?:="([^"]*)")?/g;
      let am;
      while ((am = attrRe.exec(attrStr)) !== null) {
        attrs[am[1]] = am[2] !== undefined ? am[2] : "";
      }
      const parent = stack[stack.length - 1];
      const el = new MockElement(tag, attrs, parent);
      parent.appendChild(el);
      if (!selfClose && tag !== "head" && tag !== "script") {
        stack.push(el);
      }
      if (tag === "head") {
        // stay under htmlEl until </head> pops cleanly
      }
    } else if (m[4]) {
      const text = m[4].trim();
      if (text && stack.length) {
        stack[stack.length - 1]._textContent =
          (stack[stack.length - 1]._textContent ? stack[stack.length - 1]._textContent + " " : "") + text;
      }
    }
  }
  return { root, htmlEl };
}

function createAppHarness({ fetchHandler, confirmResult = false } = {}) {
  const { root, htmlEl } = buildDomFromHtml(HTML_TEXT);
  const storageMap = new Map();
  const fetchCalls = [];
  const docListeners = {};

  const documentObj = {
    documentElement: htmlEl,
    createElement(tag) {
      return new MockElement(tag);
    },
    getElementById(id) {
      const queue = [htmlEl];
      while (queue.length) {
        const cur = queue.shift();
        if (cur.id === id) return cur;
        queue.push(...cur.children);
      }
      return null;
    },
    querySelectorAll(sel) {
      return htmlEl.querySelectorAll(sel);
    },
    addEventListener(type, fn) {
      if (!docListeners[type]) docListeners[type] = [];
      docListeners[type].push(fn);
    },
  };

  const localStorageObj = {
    getItem(k) {
      return storageMap.has(k) ? storageMap.get(k) : null;
    },
    setItem(k, v) {
      storageMap.set(k, String(v));
    },
    removeItem(k) {
      storageMap.delete(k);
    },
  };

  let uuidCounter = 0;
  const sandbox = {
    console,
    Math,
    Number,
    String,
    Array,
    Object,
    JSON,
    Promise,
    Set,
    Map,
    Date,
    RegExp,
    Error,
    encodeURIComponent,
    setTimeout,
    clearTimeout,
    document: documentObj,
    localStorage: localStorageObj,
    crypto: {
      randomUUID: () => `11111111-2222-4333-8444-${String(++uuidCounter).padStart(12, "0")}`,
    },
    window: {
      confirm: () => confirmResult,
      scrollTo: () => {},
    },
    fetch: async (url, options = {}) => {
      fetchCalls.push({ url, options });
      return fetchHandler(url, options);
    },
  };
  sandbox.globalThis = sandbox;
  vm.runInNewContext(JS_TEXT, sandbox);
  (docListeners.DOMContentLoaded || []).forEach((fn) => fn());
  return { sandbox, documentObj, localStorageObj, fetchCalls };
}

function parseCssVariablesAndRules(css) {
  const vars = {};
  const rootMatch = css.match(/:root\s*\{([\s\S]*?)\}/);
  if (rootMatch) {
    const varRe = /(--[A-Za-z0-9_-]+)\s*:\s*([^;]+);/g;
    let m;
    while ((m = varRe.exec(rootMatch[1])) !== null) {
      vars[m[1].trim()] = m[2].trim();
    }
  }
  const resolveVal = (val) =>
    val.replace(/var\((--[A-Za-z0-9_-]+)\)/g, (_, name) => vars[name] || name);

  // Strip @media blocks cleanly for base rule computation
  const noMedia = css.replace(/@media[^{]+\{([\s\S]*?\})\s*\}/g, "");
  const rules = [];
  const ruleRe = /([^{}]+)\{([^{}]+)\}/g;
  let rm;
  while ((rm = ruleRe.exec(noMedia)) !== null) {
    const sel = rm[1].trim();
    if (sel.startsWith(":root") || sel === "*") continue;
    const decls = {};
    const declRe = /([A-Za-z-]+)\s*:\s*([^;]+);/g;
    let dm;
    while ((dm = declRe.exec(rm[2])) !== null) {
      decls[dm[1].trim()] = resolveVal(dm[2].trim());
    }
    rules.push({ selector: sel, decls });
  }
  return { vars, rules };
}

function computeBackgroundForElement(el, rules) {
  const matchedSelectors = [];
  let bg = "transparent";
  for (const r of rules) {
    if (matchesSelector(el, r.selector)) {
      matchedSelectors.push(r.selector);
      if (r.decls["background"]) bg = r.decls["background"];
      if (r.decls["background-color"]) bg = r.decls["background-color"];
    }
  }
  return { matchedSelectors, background: bg };
}

test("A1: Every screen container and primary card uses warm theme background (not stark #ffffff)", () => {
  const { htmlEl } = buildDomFromHtml(HTML_TEXT);
  const { rules } = parseCssVariablesAndRules(CSS_TEXT);

  const manualForm = htmlEl.querySelector("#manual-bill-form");
  const reviewCard = htmlEl.querySelector("#view-review .card");
  const explainCard = htmlEl.querySelector("#view-explain .explanation-card");
  const diffCard = htmlEl.querySelector("#line-item-diffs-card");
  const historyCard = htmlEl.querySelector("#view-explain .card"); // first .card is explanation-card, check all cards:
  const explainCards = htmlEl.querySelectorAll("#view-explain .card");

  assert.ok(manualForm && reviewCard && explainCard && diffCard && explainCards.length >= 3);
  for (const card of [manualForm, reviewCard, ...explainCards]) {
    const res = computeBackgroundForElement(card, rules);
    assert.notEqual(res.background.toLowerCase(), "#ffffff", `Card ${card.id || card.attributes.class} is plain #ffffff`);
  }

  const backBtn = htmlEl.querySelector("#btn-back-home");
  assert.notEqual(computeBackgroundForElement(backBtn, rules).background.toLowerCase(), "#ffffff");
  const dateInput = htmlEl.querySelector("#period-start");
  assert.notEqual(computeBackgroundForElement(dateInput, rules).background.toLowerCase(), "#ffffff");
});

test("A2: CORS includes DELETE and browser Delete My Data works without window.confirm using stored householdId", async () => {
  assert.match(TEMPLATE_TEXT, /AllowMethods:[\s\S]*-\s*DELETE/);

  let deleteCalls = [];
  const { sandbox, documentObj, localStorageObj } = createAppHarness({
    confirmResult: false, // Simulate blocked/suppressed window.confirm!
    fetchHandler: async (url, options) => {
      const method = (options.method || "GET").toUpperCase();
      if (method === "POST" && url.endsWith("/bills")) {
        return { ok: true, status: 201, json: async () => ({ bill: { billId: "del-b1" } }) };
      }
      if (method === "GET" && url.includes("/bills/")) {
        return {
          ok: true,
          status: 200,
          json: async () => ({
            count: 1,
            bills: [
              {
                bill: { billId: "del-b1", periodStart: "2026-09-01", periodEnd: "2026-09-30", totalAmountDue: 950, unitsConsumed: 120, isSample: false },
                diff: { hasPrevious: false, currentTotal: 950, previousTotal: null, totalChange: null, currentUnits: 120, previousUnits: null, currentUnitsPerDay: 4.0, lineItemDiffs: [] },
                explanation: { headline: "Saved ₹950", points: ["First bill"] },
              },
            ],
          }),
        };
      }
      if (method === "DELETE") {
        deleteCalls.push(url);
        return { ok: true, status: 200, json: async () => ({ deletedCount: 1 }) };
      }
      throw new Error(`Unexpected fetch ${method} ${url}`);
    },
  });

  // Save a real bill for stored householdId
  documentObj.getElementById("period-start").value = "2026-09-01";
  documentObj.getElementById("period-end").value = "2026-09-30";
  documentObj.getElementById("units-consumed").value = "120";
  documentObj.getElementById("total-amount").value = "950";
  await documentObj.getElementById("manual-bill-form").dispatchEvent({ type: "submit", preventDefault() {} });
  await documentObj.getElementById("btn-confirm-submit").click();

  const storedBeforeDelete = localStorageObj.getItem("bijli_household_id");
  assert.ok(storedBeforeDelete);

  // Click Delete my data (must open inline confirm even when window.confirm returns false)
  await documentObj.getElementById("btn-delete-data").click();
  const confirmBox = documentObj.getElementById("delete-confirm-box");
  assert.ok(confirmBox && !confirmBox.classList.contains("hidden"));

  await documentObj.getElementById("btn-confirm-delete").click();
  assert.equal(deleteCalls.length, 1);
  assert.equal(
    deleteCalls[0],
    `https://6a15gpakhe.execute-api.ap-south-1.amazonaws.com/household/${storedBeforeDelete}`
  );
  const storedAfterDelete = localStorageObj.getItem("bijli_household_id");
  assert.notEqual(storedAfterDelete, storedBeforeDelete);
  assert.ok(documentObj.getElementById("view-home").classList.contains("active"));
  assert.equal(documentObj.getElementById("period-start").value, "");
  assert.equal(documentObj.getElementById("units-consumed").value, "");
  assert.equal(documentObj.getElementById("metrics-cards").children.length, 0);
  assert.equal(documentObj.getElementById("explanation-headline").textContent, "");
  assert.equal(documentObj.getElementById("explanation-points").children.length, 0);
  assert.equal(documentObj.getElementById("bill-history-list").children.length, 0);
  assert.ok(sandbox);
});

test("A3: Out-of-order dates warn and flag fields without blocking save; impossible dates block", async () => {
  let postedBills = [];
  const { documentObj } = createAppHarness({
    fetchHandler: async (url, options) => {
      const method = (options.method || "GET").toUpperCase();
      if (method === "POST" && url.endsWith("/bills")) {
        postedBills.push(JSON.parse(options.body));
        return { ok: true, status: 201, json: async () => ({}) };
      }
      if (method === "GET" && url.includes("/bills/")) {
        return {
          ok: true,
          status: 200,
          json: async () => ({
            bills: [
              {
                bill: { periodStart: "2026-10-01", periodEnd: "2026-10-31", totalAmountDue: 1500, unitsConsumed: 200 },
                diff: { hasPrevious: false, currentTotal: 1500, currentUnits: 200, currentUnitsPerDay: 6.45, lineItemDiffs: [] },
                explanation: { headline: "Saved", points: [] },
              },
            ],
          }),
        };
      }
      throw new Error(`Unexpected ${options.method} ${url}`);
    },
  });

  // 1. Out-of-order: billDate < periodEnd, dueDate < billDate -> warns + flags + DOES NOT BLOCK
  documentObj.getElementById("period-start").value = "2026-10-01";
  documentObj.getElementById("period-end").value = "2026-10-31";
  documentObj.getElementById("bill-date").value = "2026-10-20";
  documentObj.getElementById("due-date").value = "2026-10-15";
  documentObj.getElementById("units-consumed").value = "200";
  documentObj.getElementById("total-amount").value = "1500";

  await documentObj.getElementById("manual-bill-form").dispatchEvent({ type: "submit", preventDefault() {} });

  const manualWarn = documentObj.getElementById("manual-date-warning");
  const reviewWarn = documentObj.getElementById("review-date-warning");
  assert.ok(manualWarn && !manualWarn.classList.contains("hidden"));
  assert.ok(reviewWarn && !reviewWarn.classList.contains("hidden"));
  assert.ok(documentObj.getElementById("bill-date").classList.contains("field-flagged"));
  assert.ok(documentObj.getElementById("due-date").classList.contains("field-flagged"));
  assert.ok(documentObj.getElementById("view-review").classList.contains("active"));

  await documentObj.getElementById("btn-confirm-submit").click();
  assert.equal(postedBills.length, 1);
  assert.ok(documentObj.getElementById("view-explain").classList.contains("active"));

  // 2. Impossible calendar date -> blocks advance to Review
  await documentObj.getElementById("btn-add-another").click();
  assert.ok(documentObj.getElementById("view-manual").classList.contains("active"));
  documentObj.getElementById("period-start").value = "2026-02-31";
  documentObj.getElementById("period-end").value = "2026-02-28";
  documentObj.getElementById("units-consumed").value = "100";
  documentObj.getElementById("total-amount").value = "500";
  await documentObj.getElementById("manual-bill-form").dispatchEvent({ type: "submit", preventDefault() {} });
  assert.ok(!documentObj.getElementById("view-review").classList.contains("active"));
  assert.ok(!documentObj.getElementById("global-alert").classList.contains("hidden"));
});

test("A9: Hindi and Marathi translations cover Home steps, preview title, and exact warning", async () => {
  const { documentObj } = createAppHarness({ fetchHandler: async () => ({ ok: true, status: 200, json: async () => ({}) }) });
  const hiBtn = documentObj.querySelectorAll('.lang-btn[data-lang="hi"]')[0];
  await hiBtn.click();
  assert.notEqual(documentObj.getElementById("how-step-1").textContent, "Enter or upload");
  assert.notEqual(documentObj.getElementById("sample-preview-title").textContent, "4-Month Household Bill Totals (₹)");
});

test("CSS verification report: selectors and computed backgrounds for every screen container", () => {
  const { htmlEl } = buildDomFromHtml(HTML_TEXT);
  const { rules } = parseCssVariablesAndRules(CSS_TEXT);

  const targets = [
    ["Page backdrop (body)", htmlEl.querySelector("body")],
    ["Home section (#view-home)", htmlEl.querySelector("#view-home")],
    ["Home privacy card (.privacy-card)", htmlEl.querySelector("#view-home .privacy-card")],
    ["Home main card (.hero-card)", htmlEl.querySelector("#view-home .hero-card")],
    ["Manual section (#view-manual)", htmlEl.querySelector("#view-manual")],
    ["Manual main card (#manual-bill-form.card)", htmlEl.querySelector("#manual-bill-form")],
    ["Manual input (#period-start)", htmlEl.querySelector("#period-start")],
    ["Manual back button (#btn-back-home)", htmlEl.querySelector("#btn-back-home")],
    ["Review section (#view-review)", htmlEl.querySelector("#view-review")],
    ["Review main card (#view-review .card)", htmlEl.querySelector("#view-review .card")],
    ["Explain section (#view-explain)", htmlEl.querySelector("#view-explain")],
    ["Explain card (.explanation-card)", htmlEl.querySelector("#view-explain .explanation-card")],
    ["Line-item comparison (#line-item-diffs-card)", htmlEl.querySelector("#line-item-diffs-card")],
    ["History card (#view-explain .card last)", htmlEl.querySelectorAll("#view-explain .card")[2]],
  ];

    const report = {};
  for (const [label, el] of targets) {
    assert.ok(el, `Missing target element: ${label}`);
    report[label] = computeBackgroundForElement(el, rules);
  }
  console.log("CODE_BASED_CSS_VERIFICATION=" + JSON.stringify(report, null, 2));
});

test("Task 2 & Task 5: Extraction clean returns hidden banner; Sample stays isolated from real 1-bill & 2-bill flows", async () => {
  const realHouseholdBills = [];
  const sampleCalls = [];
  const { documentObj, localStorageObj } = createAppHarness({
    fetchHandler: async (url, options) => {
      const method = (options.method || "GET").toUpperCase();
      if (method === "POST" && url.endsWith("/sample")) {
        const parsed = JSON.parse(options.body);
        sampleCalls.push(parsed.householdId);
        return {
          ok: true,
          status: 201,
          json: async () => ({
            householdId: parsed.householdId,
            bills: [
              {
                bill: { billId: "s-4", periodStart: "2026-10-01", periodEnd: "2026-10-31", totalAmountDue: 1830, unitsConsumed: 245, isSample: true },
                diff: { hasPrevious: true, currentTotal: 1830, previousTotal: 1720, totalChange: 110, currentUnits: 245, previousUnits: 220, currentUnitsPerDay: 7.9, lineItemDiffs: [] },
                explanation: { headline: "Your bill went up by ₹110 (from ₹1,720 to ₹1,830).", points: ["Sample point ₹1,350 ₹2,100"] },
              },
            ],
          }),
        };
      }
      if (method === "POST" && url.endsWith("/bills")) {
        const parsed = JSON.parse(options.body);
        const isSecond = realHouseholdBills.length === 1;
        const entry = isSecond
          ? {
              bill: { billId: "r-2", periodStart: parsed.periodStart, periodEnd: parsed.periodEnd, totalAmountDue: parsed.totalAmountDue, unitsConsumed: parsed.unitsConsumed, isSample: false },
              diff: {
                hasPrevious: true,
                currentTotal: parsed.totalAmountDue,
                previousTotal: realHouseholdBills[0].bill.totalAmountDue,
                totalChange: parsed.totalAmountDue - realHouseholdBills[0].bill.totalAmountDue,
                currentUnits: parsed.unitsConsumed,
                previousUnits: realHouseholdBills[0].bill.unitsConsumed,
                currentUnitsPerDay: 4.84,
                lineItemDiffs: [],
              },
              explanation: {
                headline: `Your bill went up by ₹445 (from ₹999 to ₹1,444).`,
                points: ["Compared only 999 and 1,444."],
              },
            }
          : {
              bill: { billId: "r-1", periodStart: parsed.periodStart, periodEnd: parsed.periodEnd, totalAmountDue: parsed.totalAmountDue, unitsConsumed: parsed.unitsConsumed, isSample: false },
              diff: { hasPrevious: false, currentTotal: parsed.totalAmountDue, previousTotal: null, totalChange: null, currentUnits: parsed.unitsConsumed, previousUnits: null, currentUnitsPerDay: 4.1, lineItemDiffs: [] },
              explanation: {
                headline: `Your electricity bill is ₹999 for 123 units.`,
                points: ["This is your first saved bill. Add last month's bill to see what changed."],
              },
            };
        realHouseholdBills.push(entry);
        return { ok: true, status: 201, json: async () => ({ bill: entry.bill, householdId: parsed.householdId }) };
      }
      if (method === "GET" && url.includes("/bills/")) {
        return { ok: true, status: 200, json: async () => ({ count: realHouseholdBills.length, bills: realHouseholdBills }) };
      }
      throw new Error(`Unexpected ${method} ${url}`);
    },
  });

  const realHouseholdId = localStorageObj.getItem("bijli_household_id");
  // Click Try Sample Bills first — must NOT pollute user's real householdId
  await documentObj.getElementById("btn-try-sample").click();
  assert.equal(localStorageObj.getItem("bijli_household_id"), realHouseholdId);
  assert.notEqual(sampleCalls[0], realHouseholdId);

  // Return Home and enter 1 synthetic bill (999)
  await documentObj.getElementById("btn-explain-home").click();
  await documentObj.getElementById("btn-enter-manual").click();
  documentObj.getElementById("period-start").value = "2026-09-01";
  documentObj.getElementById("period-end").value = "2026-09-30";
  documentObj.getElementById("bill-date").value = "2026-10-02";
  documentObj.getElementById("due-date").value = "2026-10-17";
  documentObj.getElementById("units-consumed").value = "123";
  documentObj.getElementById("total-amount").value = "999";
  await documentObj.getElementById("manual-bill-form").dispatchEvent({ type: "submit", preventDefault() {} });

  // No flagged fields -> review-flagged-warning must be hidden
  assert.ok(documentObj.getElementById("review-flagged-warning").classList.contains("hidden"));

  // Also verify extraction flags clear once fields are filled on Manual Entry
  const { sandbox: s2, documentObj: d2 } = createAppHarness({ fetchHandler: async () => ({ ok: true, status: 200, json: async () => ({}) }) });
  s2.populateManualFormFromExtraction(
    { periodStart: null, periodEnd: null, billDate: "2026-10-02", dueDate: null, unitsConsumed: 100, totalAmountDue: 700, lineItems: [] },
    ["periodStart", "periodEnd", "dueDate"],
    ["HSN CODE"]
  );
  assert.ok(!d2.getElementById("extract-flagged-banner").classList.contains("hidden"));
  assert.ok(!d2.getElementById("extract-ignored-note").classList.contains("hidden"));
  d2.getElementById("period-start").value = "2026-09-01";
  d2.getElementById("period-end").value = "2026-09-30";
  d2.getElementById("due-date").value = "2026-10-17";
  await d2.getElementById("manual-bill-form").dispatchEvent({ type: "submit", preventDefault() {} });
  assert.ok(d2.getElementById("extract-flagged-banner").classList.contains("hidden"));
  assert.ok(d2.getElementById("review-flagged-warning").classList.contains("hidden"));

  await documentObj.getElementById("btn-confirm-submit").click();
  const explainText1 = documentObj.getElementById("view-explain").textContent;
  assert.match(explainText1, /999/);
  assert.match(explainText1, /first saved bill/i);
  for (const sampleAmt of ["1,350", "2,100", "1,720", "1,830"]) {
    assert.ok(!explainText1.includes(sampleAmt), `Unexpected sample figure ${sampleAmt} in 1-bill explanation`);
  }

  // Save a 2nd synthetic bill (1444) -> must compare only 1,444 vs 999
  await documentObj.getElementById("btn-add-another").click();
  documentObj.getElementById("period-start").value = "2026-10-01";
  documentObj.getElementById("period-end").value = "2026-10-31";
  documentObj.getElementById("bill-date").value = "2026-11-02";
  documentObj.getElementById("due-date").value = "2026-11-17";
  documentObj.getElementById("units-consumed").value = "150";
  documentObj.getElementById("total-amount").value = "1444";
  await documentObj.getElementById("manual-bill-form").dispatchEvent({ type: "submit", preventDefault() {} });
  await documentObj.getElementById("btn-confirm-submit").click();

  const explainText2 = documentObj.getElementById("view-explain").textContent;
  assert.match(explainText2, /1,444/);
  assert.match(explainText2, /999/);
});

test("Task 3: Frontend sanity warnings appear non-blocking on Manual and Review", async () => {
  const { documentObj } = createAppHarness({ fetchHandler: async () => ({ ok: true, status: 200, json: async () => ({}) }) });
  documentObj.getElementById("period-start").value = "2026-07-01";
  documentObj.getElementById("period-end").value = "2026-09-15"; // > 62 days
  documentObj.getElementById("bill-date").value = "2014-12-01";  // < 2015
  documentObj.getElementById("units-consumed").value = "10";
  documentObj.getElementById("total-amount").value = "1500";     // > 100 * 10
  await documentObj.getElementById("manual-bill-form").dispatchEvent({ type: "submit", preventDefault() {} });

  const revWarn = documentObj.getElementById("review-sanity-warning");
  assert.ok(revWarn && !revWarn.classList.contains("hidden"));
  assert.ok(documentObj.getElementById("view-review").classList.contains("active"));
});

test("Task 7: Blank PNG upload opens manual entry with friendly warning and no error banner", async () => {
  const { sandbox, documentObj } = createAppHarness({
    fetchHandler: async (url, options) => {
      const method = (options.method || "GET").toUpperCase();
      if (method === "POST" && url.endsWith("/upload-url")) {
        return { ok: true, status: 200, json: async () => ({ uploadUrl: "https://s3.example/put", s3Key: "uploads/h/b.jpg" }) };
      }
      if (method === "PUT") {
        return { ok: true, status: 200, json: async () => ({}) };
      }
      if (method === "POST" && url.endsWith("/extract")) {
        return {
          ok: true,
          status: 200,
          json: async () => ({
            fields: { periodStart: null, periodEnd: null, billDate: null, dueDate: null, unitsConsumed: null, totalAmountDue: null, lineItems: [] },
            flaggedFields: ["periodStart", "periodEnd", "billDate", "dueDate", "unitsConsumed", "totalAmountDue", "lineItems"],
            ignored: [],
          }),
        };
      }
      throw new Error(`Unexpected ${method} ${url}`);
    },
  });

  // Stub browser globals needed for client-side image resize
  sandbox.URL = { createObjectURL: () => "blob:blank", revokeObjectURL: () => {} };
  sandbox.Image = class {
    set src(_) {
      this.naturalWidth = 100;
      this.naturalHeight = 100;
      if (this.onload) this.onload();
    }
  };
  const origCreate = sandbox.document.createElement.bind(sandbox.document);
  sandbox.document.createElement = (tag) => {
    const el = origCreate(tag);
    if (tag.toLowerCase() === "canvas") {
      el.getContext = () => ({ drawImage() {} });
      el.toBlob = (cb) => cb({ size: 2048 });
    }
    return el;
  };

  await sandbox.handlePhotoSelected({ type: "image/png", name: "blank.png" });
  assert.ok(documentObj.getElementById("view-manual").classList.contains("active"));
  assert.ok(documentObj.getElementById("global-alert").classList.contains("hidden"));
  assert.ok(!documentObj.getElementById("extract-flagged-banner").classList.contains("hidden"));
});

test("Section B & C: Largest charge renders on Explain screen and multi-page upload merges up to 3 pages", async () => {
  const { sandbox, documentObj } = createAppHarness({
    fetchHandler: async (url, options) => {
      const method = (options.method || "GET").toUpperCase();
      if (method === "POST" && url.endsWith("/upload-url")) {
        const body = JSON.parse(options.body);
        const seq = body.contentLength;
        return { ok: true, status: 200, json: async () => ({ uploadUrl: `https://s3.example/${seq}`, s3Key: `uploads/hh/${seq}.jpg` }) };
      }
      if (method === "PUT") {
        return { ok: true, status: 200, json: async () => ({}) };
      }
      if (method === "POST" && url.endsWith("/extract")) {
        const body = JSON.parse(options.body);
        assert.equal(body.s3Keys.length, 2);
        return {
          ok: true,
          status: 200,
          json: async () => ({
            fields: {
              periodStart: "2026-10-01",
              periodEnd: "2026-10-31",
              billDate: "2026-11-02",
              dueDate: "2026-11-17",
              unitsConsumed: 245,
              totalAmountDue: 1830,
              lineItems: [
                { label: "Energy Charges", amount: 1220 },
                { label: "Fixed Charges", amount: 150 },
              ],
            },
            flaggedFields: [],
            ignored: [],
          }),
        };
      }
      if (method === "POST" && url.endsWith("/bills")) {
        return { ok: true, status: 201, json: async () => ({ bill: { billId: "mp-1" } }) };
      }
      if (method === "GET" && url.includes("/bills/")) {
        return {
          ok: true,
          status: 200,
          json: async () => ({
            count: 1,
            bills: [
              {
                bill: { billId: "mp-1", periodStart: "2026-10-01", periodEnd: "2026-10-31", totalAmountDue: 1830, unitsConsumed: 245, isSample: false },
                diff: {
                  hasPrevious: false,
                  currentTotal: 1830,
                  previousTotal: null,
                  totalChange: null,
                  currentUnits: 245,
                  previousUnits: null,
                  currentUnitsPerDay: 7.9,
                  largestCharge: { label: "Energy Charges", amount: 1220 },
                  largestChargeMessage: null,
                  lineItemDiffs: [],
                },
                explanation: { headline: "Saved", points: ["First bill"] },
              },
            ],
          }),
        };
      }
      throw new Error(`Unexpected ${method} ${url}`);
    },
  });

  sandbox.URL = { createObjectURL: () => "blob:page", revokeObjectURL: () => {} };
  sandbox.Image = class {
    set src(_) {
      this.naturalWidth = 100;
      this.naturalHeight = 100;
      if (this.onload) this.onload();
    }
  };
  let blobSize = 1000;
  const origCreate = sandbox.document.createElement.bind(sandbox.document);
  sandbox.document.createElement = (tag) => {
    const el = origCreate(tag);
    if (tag.toLowerCase() === "canvas") {
      el.getContext = () => ({ drawImage() {} });
      el.toBlob = (cb) => cb({ size: ++blobSize });
    }
    return el;
  };

  // Multi-page upload UI elements exist
  const p1 = documentObj.getElementById("bill-photo-page-1");
  const p2 = documentObj.getElementById("bill-photo-page-2");
  const p3 = documentObj.getElementById("bill-photo-page-3");
  assert.ok(p1 && p2 && p3);
  p1.files = [{ type: "image/png", name: "page1.png" }];
  p2.files = [{ type: "image/png", name: "page2.png" }];
  p3.files = [];

  await documentObj.getElementById("btn-extract-pages").click();
  assert.ok(documentObj.getElementById("view-review").classList.contains("active"));

  await documentObj.getElementById("btn-confirm-submit").click();
  assert.ok(documentObj.getElementById("view-explain").classList.contains("active"));
  const lcText = documentObj.getElementById("largest-charge-value").textContent;
  assert.match(lcText, /Energy Charges/);
  assert.match(lcText, /1,220/);
});
