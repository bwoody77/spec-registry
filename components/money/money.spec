// money — the one way a Spec app prints an amount of money a person reads.
//
//   @import { moneyFormat, moneySymbol } from "@spec/components/money"
//
//   moneyFormat(30400, 'USD')     → "$304.00"
//   moneyFormat(85000, 'JPY')     → "¥85,000"
//   moneyFormat(1234567, 'KWD')   → "KWD 1,234.567"
//   moneySymbol('JPY')            → "¥"   (a money field's prefix)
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
