/*
 * invoice-clock calculator. The same formulas as src/invoice_clock/price.py, checked
 * against the same reference values (tests/fixtures/price_reference.json).
 * Runs in the browser and in Node; no dependencies, no network.
 */
(function (root) {
  "use strict";

  var TERMS = /^\s*(\d+(?:\.\d+)?)\s*\/\s*(\d+)\s*,?\s*(?:net|n)\s*\/?\s*(\d+)\s*$/i;

  /* fee as a fraction (0.03 for 3 %), paid daysEarlier days before the standard date */
  function earlyPaymentCost(fee, daysEarlier) {
    if (!(fee > 0 && fee < 1)) {
      throw new RangeError("The fee must lie between 0 and 100 percent.");
    }
    if (!(daysEarlier > 0)) {
      throw new RangeError("The payment must come at least one day earlier.");
    }
    return {
      fee: fee,
      daysEarlier: daysEarlier,
      simple: (fee / (1 - fee)) * (365 / daysEarlier),
      compound: Math.pow(1 / (1 - fee), 365 / daysEarlier) - 1
    };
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
    if (!(amount >= 0) || !(annualRate >= 0) || !(days >= 0)) {
      throw new RangeError("Amount, rate and days must not be negative.");
    }
    return {
      amount: amount,
      annualRate: annualRate,
      days: days,
      simple: (amount * annualRate * days) / 365,
      compound: amount * (Math.pow(1 + annualRate, days / 365) - 1)
    };
  }

  var api = {
    earlyPaymentCost: earlyPaymentCost,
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
