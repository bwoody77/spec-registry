// money — the one way a Spec app prints an amount of money a person reads,
// and turns typed money into the stored amount and back.
//
//   @import { moneyFormat, moneySymbol } from "@spec/components/money"
//
//   moneyFormat(30400, 'USD')     → "$304.00"
//   moneyFormat(85000, 'JPY')     → "¥85,000"
//   moneyFormat(1234567, 'KWD')   → "KWD 1,234.567"
//   moneySymbol('JPY')            → "¥"   (a money field's prefix)
//
//   moneyParseExact('$1,250.5', 'USD') → 125050   (typed text to minor units)
//   moneyMinorFromMajor(12.5, 'USD')   → 1250     (a number, half away from 0)
//   moneyMajorFixed(85000, 'JPY')      → "85000"  (refill a field)
//   moneyMajorPlain(4250, 'USD')       → "42.5"
//
// Amounts are integer MINOR units (cents, yen, fils), the way money is stored.
// The formatCurrency stdlib always divides by 100, which is right for two-
// decimal currencies only: on its own it printed 85000 yen as "¥850.00". Here
// each currency is printed at its ISO 4217 minor unit, the ACCOUNTING digits,
// not CLDR's display digits (they disagree for HUF, IDR, COP, PKR and IQD), so
// the figure on screen always equals the stored figure and is never rounded.
//
// The table is ISO 4217 list one (published 2026-01-01) plus ANG and BGN,
// withdrawn but still held by apps: the same 167 codes as the Avento shell's
// generated currency-exponents.js, whose test holds this copy to it. Each list
// is space-separated and searched with indexOf, so a call builds no map.
//
// An unknown code prints as given at hundredths ("ZZZ 1234.56"): nothing is
// known about its scale, and the code is honest where a guessed symbol is not.
//
// Every target prints the same text: formatCurrency pins en-US on the web, iOS
// and Android alike. Nothing here throws; these run inside @computed.

// The ISO 4217 minor unit of `code` (case-insensitive), or -1 for a code that
// is not three letters or not in the table.
fn moneyDecimals(code: any) -> number {
  if typeOf(code) != 'string' { return -1 }
  let c = toUpperCase(code)
  if !regexTest(c, '^[A-Z]{3}$') { return -1 }
  let key = ' ' + c + ' '
  let two = ' AED AFN ALL AMD ANG AOA ARS AUD AWG AZN BAM BBD BDT BGN BMD BND BOB BOV BRL BSD '
    + 'BTN BWP BYN BZD CAD CDF CHE CHF CHW CNY COP COU CRC CUP CVE CZK DKK DOP DZD EGP '
    + 'ERN ETB EUR FJD FKP GBP GEL GHS GIP GMD GTQ GYD HKD HNL HTG HUF IDR ILS INR IRR '
    + 'JMD KES KGS KHR KPW KYD KZT LAK LBP LKR LRD LSL MAD MDL MGA MKD MMK MNT MOP MRU '
    + 'MUR MVR MWK MXN MXV MYR MZN NAD NGN NIO NOK NPR NZD PAB PEN PGK PHP PKR PLN QAR '
    + 'RON RSD RUB SAR SBD SCR SDG SEK SGD SHP SLE SOS SRD SSP STN SVC SYP SZL THB TJS '
    + 'TMT TOP TRY TTD TWD TZS UAH USD USN UYU UZS VED VES WST XAD XCD XCG YER ZAR ZMW ZWG '
  if indexOf(two, key) >= 0 { return 2 }
  if indexOf(' BIF CLP DJF GNF ISK JPY KMF KRW PYG RWF UGX UYI VND VUV XAF XOF XPF ', key) >= 0 { return 0 }
  if indexOf(' BHD IQD JOD KWD LYD OMR TND ', key) >= 0 { return 3 }
  if indexOf(' CLF UYW ', key) >= 0 { return 4 }
  return -1
}

// Integer minor units → the text a person reads. null, '' or a non-number
// prints nothing (formatCurrency alone would print "$0.00" for null). A string
// parses with parseInt, base 10.
//
// formatCurrency divides by 100 and prints `d` decimals, so it is handed the
// amount as hundredths: × 10^(2−d) up to two decimals (exact integers), and one
// division by 10^(d−2) above two (a single correctly rounded step).
fn moneyFormat(minor: any, code: any) -> string {
  if minor == null { return '' }
  let n = typeOf(minor) == 'string' ? parseInt(minor, 10) : minor * 1
  if !(n * 0 == 0) { return '' }
  let d = moneyDecimals(code)
  if d < 0 { return code + ' ' + toFixed(n / 100, 2) }
  let hundredths = d > 2 ? n / pow(10, d - 2) : n * pow(10, 2 - d)
  return formatCurrency(hundredths, toUpperCase(code), d)
}

// A money field's prefix ("$", "¥", "CA$", "KWD"): moneyFormat's zero with the
// figure taken out, so a field can never wear a different symbol from the
// amounts printed beside it.
fn moneySymbol(code: any) -> string {
  return regexReplace(moneyFormat(0, code), '[0-9.,\s]', '')
}

// ── Typed money to stored minor units, and back into field text ─────────────
//
// A form that turns typed text into minor units with `* 100` and refills its
// field with `/ 100` is right for two-decimal currencies only: a yen user
// typing 85000 would store 8500000. These scale by 10^moneyInputDecimals(code)
// instead, from the same table moneyFormat prints at, with 2 for an unknown or
// missing code (storage needs a scale where display prints the code as given).
// Moved from Vector's money-input.spec as Vector had them (spec#350, I-7943).

// The ISO minor unit of `code`, or 2 for an unknown or missing one.
fn moneyInputDecimals(code: any) -> number {
  let d = moneyDecimals(code)
  return d < 0 ? 2 : d
}

// 10^decimals: 100 for USD, 1 for JPY, 1000 for KWD.
fn moneyInputScale(code: any) -> number {
  return pow(10, moneyInputDecimals(code))
}

// A major-unit NUMBER (12.5 dollars, 85000 yen) to integer minor units,
// rounded half away from zero: -3.005 USD is -301, the mirror of 3.005 → 301.
// The caller checks its input first: a non-number gives NaN.
fn moneyMinorFromMajor(major: any, code: any) -> number {
  let exact = (major * 1) * moneyInputScale(code)
  return exact < 0 ? 0 - round(0 - exact) : round(exact)
}

// Minor units to a major-unit number: 4250 USD → 42.5, 85000 JPY → 85000.
fn moneyMajor(minor: any, code: any) -> number {
  return (minor * 1) / moneyInputScale(code)
}

// Minor units to field text at the currency's decimals: "42.50", "85000",
// "1.234". The caller decides what blank and junk show.
fn moneyMajorFixed(minor: any, code: any) -> string {
  return toFixed(moneyMajor(minor, code), moneyInputDecimals(code))
}

// Minor units to the plain number text ('' + minor / scale): "42.5", "85000",
// "1.23". For fields that never padded the decimals.
fn moneyMajorPlain(minor: any, code: any) -> string {
  return '' + moneyMajor(minor, code)
}

// Typed text to minor units, digit-exact (no float): "$1,250.5" USD → 125050,
// "85000" JPY → 85000, "1.234" KWD → 1234. Strips `$` and commas only. null
// for null or blank text, a minus sign, garbage, or more decimals than the
// currency has ("10.005" USD, "1.5" JPY). moneyParseExact(moneyMajorFixed(n,
// code), code) is n.
fn moneyParseExact(text: any, code: any) -> any {
  if text == null { return null }
  let cleaned = "{text}" |> trim() |> regexReplace('[$,]', '')
  if cleaned == '' { return null }
  if cleaned |> startsWith('-') { return null }
  let m = regexMatch(cleaned, '^(\d*)(?:\.(\d*))?$')
  if m == null { return null }
  let wholeStr = m[1] ?? ''
  let fracStr = m[2] ?? ''
  if wholeStr == '' && fracStr == '' { return null }
  let d = moneyInputDecimals(code)
  if length(fracStr) > d { return null }
  let whole = wholeStr == '' ? 0 : parseInt(wholeStr, 10)
  // right-pad to d digits ("5" → "50" at 2); padEnd is not in the fn stdlib.
  let frac = d == 0 ? 0 : parseInt(slice(fracStr + '0000', 0, d), 10)
  return whole * moneyInputScale(code) + frac
}
