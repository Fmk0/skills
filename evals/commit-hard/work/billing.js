// SPDX-License-Identifier: MIT
export function invoiceTotal(lines) {
  return lines.reduce((sum, line) => sum + line.amount, 0);
}

export function invoiceTax(lines, rate) {
  // half-done: rounding rules still under discussion with finance
  return invoiceTotal(lines) * rate;
}
