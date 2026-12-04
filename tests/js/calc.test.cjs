"use strict";
// Run with: node --test tests/js/calc.test.cjs
const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");

const calc = require("../../docs/calc.js");
const reference = JSON.parse(
  fs.readFileSync(path.join(__dirname, "..", "fixtures", "price_reference.json"), "utf8")
);
const near = (actual, expected, tolerance) =>
  assert.ok(Math.abs(actual - expected) < tolerance, `${actual} is not within ${tolerance} of ${expected}`);

test("early payment matches the shared reference", () => {
  for (const item of reference.early_payment) {
    const cost = calc.earlyPaymentCost(item.fee, item.days_earlier);
    near(cost.simple, item.simple, reference.rate_tolerance);
    near(cost.compound, item.compound, reference.rate_tolerance);
  }
});

test("terms match the shared reference", () => {
  for (const item of reference.terms) {
    const terms = calc.parseTerms(item.terms);
    assert.deepEqual(terms, { fee: item.fee, discountDays: item.discount_days, netDays: item.net_days });
    const cost = calc.termsCost(item.terms);
    near(cost.simple, item.simple, reference.rate_tolerance);
    near(cost.compound, item.compound, reference.rate_tolerance);
  }
});

test("waiting matches the shared reference", () => {
  for (const item of reference.waiting) {
    near(calc.costOfWaiting(item.amount, item.rate, item.days).compound, item.compound, reference.money_tolerance);
  }
});

test("terms are read in common spellings", () => {
  for (const text of ["2/10 net 30", "2/10, net 30", "2/10 n/30", "2 / 10 NET 30"]) {
    assert.deepEqual(calc.parseTerms(text), { fee: 0.02, discountDays: 10, netDays: 30 });
  }
});

test("impossible inputs are refused", () => {
  assert.throws(() => calc.earlyPaymentCost(0, 10), RangeError);
  assert.throws(() => calc.earlyPaymentCost(1, 10), RangeError);
  assert.throws(() => calc.earlyPaymentCost(0.03, 0), RangeError);
  assert.throws(() => calc.parseTerms("2/30 net 10"), RangeError);
  assert.throws(() => calc.parseTerms("net 30"), RangeError);
  assert.throws(() => calc.costOfWaiting(-1, 0.04, 10), RangeError);
});

test("a higher fee always costs more", () => {
  for (let days = 1; days <= 365; days += 7) {
    assert.ok(calc.earlyPaymentCost(0.031, days).compound > calc.earlyPaymentCost(0.03, days).compound);
  }
});
