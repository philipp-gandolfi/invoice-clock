/*
 * invoice-clock calculator. The same formulas as src/invoice_clock/price.py, checked
 * against the same reference values (tests/fixtures/price_reference.json).
 * Runs in the browser and in Node; no dependencies, no network.
 */
(function (root) {
  "use strict";

  var TERMS = /^\s*(\d+(?:\.\d+)?)\s*\/\s*(\d+)\s*,?\s*(?:net|n)\s*\/?\s*(\d+)\s*$/i;
  /* The same message as src/invoice_clock/price.py */
  var RANGE_ERROR = "The annualized result is outside the supported numeric range.";

  function finite(value) {
    return typeof value === "number" && isFinite(value);
  }

  /* fee as a fraction (0.03 for 3 %), paid daysEarlier days before the standard date */
  function earlyPaymentCost(fee, daysEarlier) {
    if (!(finite(fee) && fee > 0 && fee < 1)) {
      throw new RangeError("The fee must lie between 0 and 100 percent.");
    }
    if (!(finite(daysEarlier) && daysEarlier > 0)) {
      throw new RangeError("The payment must come more than zero days earlier.");
    }
    var simple = (fee / (1 - fee)) * (365 / daysEarlier);
    var compound = Math.pow(1 / (1 - fee), 365 / daysEarlier) - 1;
    if (!finite(simple) || !finite(compound)) {
      throw new RangeError(RANGE_ERROR);
    }
    return { fee: fee, daysEarlier: daysEarlier, simple: simple, compound: compound };
  }

  /* days saved by an offer: the early payment comes at day 0 or later, before the standard one */
  function offerDays(standardDays, paidAfterDays) {
    if (!(finite(standardDays) && finite(paidAfterDays) && paidAfterDays >= 0 && paidAfterDays < standardDays)) {
      throw new RangeError("The early payment must come 0 days or more after the invoice, and sooner than the standard payment.");
    }
    return standardDays - paidAfterDays;
  }

  function parseTerms(text) {
    var match = TERMS.exec(String(text));
    if (!match) {
      throw new RangeError("Terms must look like 2/10 net 30.");
    }
    var fee = Number(match[1]) / 100;
    var discount = Number(match[2]);
    var net = Number(match[3]);
    if (net <= discount) {
      throw new RangeError("The net days must be more than the discount days.");
    }
    return { fee: fee, discountDays: discount, netDays: net };
  }

  function termsCost(text) {
    var terms = parseTerms(text);
    return earlyPaymentCost(terms.fee, terms.netDays - terms.discountDays);
  }

  function costOfWaiting(amount, annualRate, days) {
    if (!(finite(amount) && amount >= 0) || !(finite(annualRate) && annualRate >= 0) || !(finite(days) && days >= 0)) {
      throw new RangeError("Amount, rate and days must be finite numbers, not negative.");
    }
    var simple = (amount * annualRate * days) / 365;
    var compound = amount * (Math.pow(1 + annualRate, days / 365) - 1);
    if (!finite(simple) || !finite(compound)) {
      throw new RangeError(RANGE_ERROR);
    }
    return { amount: amount, annualRate: annualRate, days: days, simple: simple, compound: compound };
  }

  var api = {
    RANGE_ERROR: RANGE_ERROR,
    earlyPaymentCost: earlyPaymentCost,
    offerDays: offerDays,
    parseTerms: parseTerms,
    termsCost: termsCost,
    costOfWaiting: costOfWaiting
  };
  if (typeof module !== "undefined" && module.exports) {
    module.exports = api;
  } else {
    root.InvoiceClock = api;
  }
})(typeof globalThis !== "undefined" ? globalThis : this);
