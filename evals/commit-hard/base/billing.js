// SPDX-License-Identifier: MIT
export function invoiceTotal(lines) {
  return lines.reduce((sum, line) => sum + line.amount, 0);
}
