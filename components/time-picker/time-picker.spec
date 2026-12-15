@extern { selectFocusedText } from "@spec/components/field-next.js"

// TimePicker — the typed time box (I-9919), with Vector's extras (I-9937).
//
// Vector's approved shared time picker, brought into Spec: type `530p`, see what
// it reads as, Enter takes the top row. Design:
// docs/superpowers/specs/2026-12-15-time-picker-typed-design.md, after Vector's
// docs/superpowers/specs/2026-12-13-shared-time-picker-design.md. The parse below
// is a port of Vector's web-spec/src/utils/time-input.spec, the parse behind
// Vector's TimeField, which is now a thin wrapper over this component (1.1.0):
// an end read after its start (`relativeTo`), the business day (`dayStart` /
// `dayEnd`), typed "now" and the Now pick on a clock (`tzOffset`), the quick
// picks (`picks`, `anchor`), the screen's own list (`options`), `presets`, the
// touch-sized rows (`touchDevice`) and the `input` / `commit` events.
//
// It replaced hour and minute arrow columns with an AM/PM button (0.x), which
// nothing in Vector's web app used. The props and the `change` contract are the
// arrows': `value`, `format`, `minuteStep`, `label`, `disabled`, and `change`
// emits "HH:MM" in format "24", "hh:MM AM" / "hh:MM PM" in format "12". It
// emits once, when a time is set, never per key.

// The time a TimePicker `value` names, as { ok, h, m } with h 0-23 (spec#203).
// "HH:MM" is 24-hour; "hh:MM AM" / "hh:MM PM" is 12-hour, which is what `change`
// emits in format "12". So a suffix-free value is always 24-hour: "15:00" is
// 3 PM in either format. Anything else, the empty string included, is ok false.
fn _tpParse(raw: string) -> map {
  let s = toUpperCase(trim(raw ?? ''))
  let twelve = regexMatch(s, '^(\d{1,2}):(\d{2}) ?(AM|PM)$')
  if twelve != null {
    let h12 = parseInt(twelve[1], 10)
    let m12 = parseInt(twelve[2], 10)
    if h12 < 1 || h12 > 12 || m12 > 59 { return { ok: false, h: 12, m: 0 } }
    return { ok: true, h: (h12 % 12) + (twelve[3] == 'PM' ? 12 : 0), m: m12 }
  }
  let plain = regexMatch(s, '^(\d{1,2}):(\d{2})$')
  if plain != null {
    let h24 = parseInt(plain[1], 10)
    let m24 = parseInt(plain[2], 10)
    if h24 > 23 || m24 > 59 { return { ok: false, h: 12, m: 0 } }
    return { ok: true, h: h24, m: m24 }
  }
  return { ok: false, h: 12, m: 0 }
}

// "HH:MM" from integer parts.
fn _tpHhmm(h: number, m: number) -> string {
  return ("{h}" |> padStart(2, '0')) + ':' + ("{m}" |> padStart(2, '0'))
}

// The value a time is stored and emitted as: "17:30" in format "24", "05:30 PM"
// in format "12". English in every locale: a consumer parses this string.
fn _tpEmitted(hhmm: string, twelve: boolean) -> string {
  let p = _tpParse(hhmm)
  if !p.ok { return '' }
  if !twelve { return _tpHhmm(p.h, p.m) }
  let hh = p.h % 12 == 0 ? 12 : p.h % 12
  let suffix = p.h >= 12 ? ' PM' : ' AM' // i18n-ignore: the emitted value, which consumers parse; the list speaks the locale's words
  let mm = p.m
  return ("{hh}" |> padStart(2, '0')) + ':' + ("{mm}" |> padStart(2, '0')) + suffix
}

// What the box shows at rest: "5:30 PM" or "17:30". English, as Vector's box: the
// list and the gray reading are what speak the locale's a. m. / p. m. It is also
// `commit`'s `display`.
fn _tpShown(hhmm: string, twelve: boolean) -> string {
  let p = _tpParse(hhmm)
  if !p.ok { return '' }
  if !twelve { return _tpHhmm(p.h, p.m) }
  let hh = p.h % 12 == 0 ? 12 : p.h % 12
  let suffix = p.h >= 12 ? ' PM' : ' AM' // i18n-ignore: the box's resting text, as Vector's TimeField shows it
  let mm = p.m
  return "{hh}:" + ("{mm}" |> padStart(2, '0')) + suffix
}

// "5:30 PM" (or "5:30 p. m." in Spanish) on a 12-hour clock, "17:30" on a
// 24-hour one: the list rows and the gray reading.
fn _tpSpoken(hhmm: string, twelve: boolean, am: string, pm: string) -> string {
  let p = _tpParse(hhmm)
  if !p.ok { return '' }
  if !twelve { return _tpHhmm(p.h, p.m) }
  let hh = p.h % 12 == 0 ? 12 : p.h % 12
  let word = p.h >= 12 ? pm : am
  let mm = p.m
  return "{hh}:" + ("{mm}" |> padStart(2, '0')) + ' ' + word
}

// The current "HH:MM" on the clock a UTC offset like "-07:00" names; '' (the
// default `tzOffset`) is the device's own clock. '' when the offset is not one.
fn _tpNow(tzOffset: string) -> string {
  let ms = nowMs()
  let east = localOffsetMin(ms)
  if tzOffset != '' {
    let o = regexMatch(tzOffset, '^([+-])(\d{2}):(\d{2})$')
    if o == null { return '' }
    let mins = parseInt(o[2], 10) * 60 + parseInt(o[3], 10)
    east = o[1] == '-' ? 0 - mins : mins
  }
  let total = ((floor(ms / 60000) + east) % 1440 + 1440) % 1440
  return _tpHhmm(floor(total / 60), total % 60)
}

// Typed text as "HH:MM" on a 24-hour reading, or '' when it is not a time.
//   "0900" "900" "9" -> "09:00"   "13" -> "13:00"   "9:5" -> "09:05"
//   "2:30pm" "230p" -> "14:30"    "12am" -> "00:00"  "noon" -> "12:00"
//   "now" -> the time on the clock `tzOffset` names (_tpNow).
// (Vector's normalizeTimeStr.)
fn _tpNormalize(raw: any, tzOffset: string) -> string {
  if raw == null { return '' }
  let s = "{raw}" |> trim() |> toLowerCase()
  if s == '' { return '' }
  if s == 'noon' { return '12:00' }
  if s == 'midnight' { return '00:00' }
  if s == 'now' { return _tpNow(tzOffset) }
  let mer = ''
  let sfx = regexMatch(s, '^([0-9:]+)\s*(a|am|p|pm)\.?$')
  if sfx != null {
    s = sfx[1]
    mer = sfx[2]
  }
  let h = ''
  let m = ''
  if s |> includes(':') {
    let parts = s |> split(':')
    if length(parts) != 2 { return '' }
    h = parts[0]
    m = parts[1]
  } else {
    if !regexTest(s, '^\d{1,4}$') { return '' }
    let n = length(s)
    if n <= 2 {
      h = s
      m = '0'
    } else if n == 3 {
      h = s |> slice(0, 1)
      m = s |> slice(1)
    } else {
      h = s |> slice(0, 2)
      m = s |> slice(2)
    }
  }
  if !regexTest(h, '^\d{1,2}$') { return '' }
  if !regexTest(m, '^\d{1,2}$') { return '' }
  let hi = parseInt(h, 10)
  let mi = parseInt(m, 10)
  if hi < 0 || hi > 23 || mi < 0 || mi > 59 { return '' }
  if mer != '' {
    if hi < 1 || hi > 12 { return '' }
    hi = (hi % 12) + ((mer |> startsWith('p')) ? 12 : 0)
  }
  return _tpHhmm(hi, mi)
}

// Typed text in parts, { h, m, explicit, wide }, or null when it is not a time.
//   explicit — a meridiem was typed, so there is nothing to guess.
//   wide     — the hour can only be 24-hour (above 12, or a leading zero), or
//              the text is a word ("noon", "now") or "9:5": read literally.
// (Vector's tiParse.)
fn _tpTyped(raw: any, tzOffset: string) -> any {
  if raw == null { return null }
  let s = "{raw}" |> trim() |> toLowerCase()
  if s == '' { return null }
  let m = regexMatch(s, '^(\d{1,2})(?::?(\d{2}))?\s*(a|am|p|pm)?\.?$')
  if m == null {
    let legacy = _tpNormalize(s, tzOffset)
    if legacy == '' { return null }
    return { h: parseInt(legacy |> slice(0, 2), 10), m: parseInt(legacy |> slice(3), 10), explicit: false, wide: true }
  }
  let h = parseInt(m[1], 10)
  let mins = m[2] != null ? parseInt(m[2], 10) : 0
  let mer = m[3] || ''
  if mins > 59 { return null }
  if mer != '' {
    if h < 1 || h > 12 { return null }
    let hh = h == 12 ? 0 : h
    return { h: (mer |> startsWith('p')) ? hh + 12 : hh, m: mins, explicit: true, wide: false }
  }
  if h > 23 { return null }
  return { h: h, m: mins, explicit: false, wide: h > 12 || (s |> startsWith('0')) }
}

// Minutes since midnight, or -1 when the text is not a time.
fn _tpMinutes(hhmm: any) -> number {
  let p = _tpTyped(hhmm, '')
  if p == null { return -1 }
  return p.h * 60 + p.m
}

// Typed text resolved to "HH:MM", { value, ok, inferred }. `inferred` is true
// when the box chose AM or PM. A 24-hour clock guesses nothing. On a 12-hour
// clock a bare 1-12 is guessed: after `relative` (an end box's start), the
// first reading later than the start; otherwise the reading inside the
// `dayStart`-`dayEnd` business day, the earlier one when both are.
// (Vector's tiResolveTyped.)
fn _tpResolve(raw: any, twelve: boolean, relative: string, dayStart: number, dayEnd: number, tzOffset: string) -> map {
  let p = _tpTyped(raw, tzOffset)
  if p == null { return { value: '', ok: false, inferred: false } }
  if !twelve || p.explicit || p.wide { return { value: _tpHhmm(p.h, p.m), ok: true, inferred: false } }
  let am = p.h % 12
  let pm = am + 12
  let rel = relative != '' ? _tpMinutes(relative) : -1
  if rel >= 0 {
    // An end before its start is not corrected here: it means the next day.
    if am * 60 + p.m > rel { return { value: _tpHhmm(am, p.m), ok: true, inferred: true } }
    if pm * 60 + p.m > rel { return { value: _tpHhmm(pm, p.m), ok: true, inferred: true } }
    return { value: _tpHhmm(am, p.m), ok: true, inferred: true }
  }
  if am >= dayStart && am < dayEnd { return { value: _tpHhmm(am, p.m), ok: true, inferred: true } }
  if pm >= dayStart && pm < dayEnd { return { value: _tpHhmm(pm, p.m), ok: true, inferred: true } }
  return { value: _tpHhmm(am, p.m), ok: true, inferred: true }
}

// Two digits that cannot be an hour ("53", on the way to "530") read as the hour
// and the tens of its minutes, so the list already says 5:30.
fn _tpReadingText(raw: any) -> string {
  if raw == null { return '' }
  let s = "{raw}" |> trim() |> toLowerCase()
  if regexTest(s, '^\d\d$') {
    let n = parseInt(s, 10)
    let tens = parseInt(s |> slice(1), 10)
    if n > 23 && tens < 6 { return (s |> slice(0, 1)) + ':' + (s |> slice(1)) + '0' }
  }
  return s
}

// What typed text reads as, the guess first, as rows { value: 'HH:MM', label,
// sep }. [] when it is not a time. A bare hour adds :15, :30 and :45 under the
// guess; text that could mean either half of the day adds the other half last.
//   12-hour: '5'   -> 5:00 PM, 5:15 PM, 5:30 PM, 5:45 PM | 5:00 AM
//            '530' -> 5:30 PM | 5:30 AM   '530a' -> 5:30 AM   '1730' -> 5:30 PM
//   24-hour: '530' -> 05:30 | 17:30       '1730' -> 17:30
fn _tpReadings(raw: any, twelve: boolean, relative: string, dayStart: number, dayEnd: number, tzOffset: string, am: string, pm: string) -> any {
  let s = _tpReadingText(raw)
  if s == '' { return [] }
  let p = _tpTyped(s, tzOffset)
  if p == null { return [] }
  let r = _tpResolve(s, twelve, relative, dayStart, dayEnd, tzOffset)
  if !r.ok { return [] }
  let first = parseInt(r.value |> slice(0, 2), 10) * 60 + parseInt(r.value |> slice(3), 10)
  let bareHour = regexTest(s, '^\d{1,2}\s*(a|am|p|pm)?\.?$')
  let mins = bareHour ? [first, first + 15, first + 30, first + 45] : [first]
  let rows = []
  for x in mins {
    let v = _tpHhmm(floor(x / 60), x % 60)
    push(rows, { value: v, label: _tpSpoken(v, twelve, am, pm), sep: false })
  }
  if !p.explicit && !p.wide {
    let h = floor(first / 60)
    let other = _tpHhmm(h < 12 ? h + 12 : h - 12, first % 60)
    push(rows, { value: other, label: _tpSpoken(other, twelve, am, pm), sep: bareHour })
  }
  return rows
}

// The list an empty box opens on, when the screen gives no `options`:
//   an end box (a `relative` start): the slots after the start, `step` apart;
//   'day':   the whole day, `step` apart, midnight first (opened at the box's
//            time, `anchor`, or the business day's start);
//   'ahead': Now, then the next slots to the end of the day, skipping one
//            within 15 minutes of Now (12:26 -> Now, 1:00 PM, 1:30 PM …);
//   'back':  Now, then the slots before it to the start of the day, for
//            something already done (2:41 -> Now, 2:30 PM, 2:00 PM …).
// The Now row reads "Now · 12:26 PM". (Vector's tiQuickPicks.)
fn _tpQuickPicks(mode: string, now: string, relative: string, twelve: boolean, step: number, am: string, pm: string, nowWord: string) -> any {
  let rows = []
  if mode != 'ahead' && mode != 'back' && mode != 'day' { return rows }
  let rel = relative != '' ? _tpMinutes(relative) : -1
  if rel >= 0 {
    for t in range(rel + step, 1440, step) {
      let v = _tpHhmm(floor(t / 60), t % 60)
      push(rows, { value: v, label: _tpSpoken(v, twelve, am, pm), sep: false })
    }
    return rows
  }
  if mode == 'day' {
    for t in range(0, 1440, step) {
      let v = _tpHhmm(floor(t / 60), t % 60)
      push(rows, { value: v, label: _tpSpoken(v, twelve, am, pm), sep: false })
    }
    return rows
  }
  let n = _tpMinutes(now)
  if n < 0 { return rows }
  let nowV = _tpHhmm(floor(n / 60), n % 60)
  push(rows, { value: nowV, label: nowWord + ' · ' + _tpSpoken(nowV, twelve, am, pm), sep: false })
  if mode == 'ahead' {
    for t in range(ceil((n + 15) / step) * step, 1440, step) {
      let v = _tpHhmm(floor(t / 60), t % 60)
      push(rows, { value: v, label: _tpSpoken(v, twelve, am, pm), sep: false })
    }
  } else {
    // Counted forward, read backward: the slot at or before Now, never Now itself.
    let top = floor(n / step) * step
    if top == n { top = top - step }
    if top >= 0 {
      for i in range(0, floor(top / step) + 1) {
        let t = top - i * step
        let v = _tpHhmm(floor(t / 60), t % 60)
        push(rows, { value: v, label: _tpSpoken(v, twelve, am, pm), sep: false })
      }
    }
  }
  return rows
}

// The nearest slot on a `step` grid, so an off-grid 11:12 still opens its list
// near 11:00 rather than at midnight. The last slot of the day, never 24:00.
fn _tpNearestSlot(hhmm: any, step: number) -> string {
  let t = _tpMinutes(hhmm)
  if t < 0 { return '' }
  let snapped = round(t / step) * step
  let last = floor(1439 / step) * step
  if snapped > last { snapped = last }
  return _tpHhmm(floor(snapped / 60), snapped % 60)
}

// Where an empty box's list opens, as "HH:MM": the box's time (snapped to the
// grid), else `anchor`, else one slot after an end box's start, else the
// business day's start. Never row zero, which is midnight on a whole-day list.
fn _tpOpenValue(cur: string, anchor: string, relative: string, dayStart: number, step: number) -> string {
  if _tpMinutes(cur) >= 0 { return _tpNearestSlot(cur, step) }
  if _tpMinutes(anchor) >= 0 { return _tpNearestSlot(anchor, step) }
  let rel = relative != '' ? _tpMinutes(relative) : -1
  if rel >= 0 {
    let after = rel + step
    let capped = after > 1439 ? 1439 : after
    return _tpNearestSlot(_tpHhmm(floor(capped / 60), capped % 60), step)
  }
  return _tpHhmm(dayStart, 0)
}

// The row of `rows` nearest a time, or -1. A screen's `options` may say
// "2:30 PM" rather than "14:30", so each row's value is read as typed text; a
// row that is not a time ("Any time") never wins.
fn _tpRowAt(rows: any, target: string) -> number {
  let t = _tpMinutes(target)
  if t < 0 || !isList(rows) { return -1 }
  let best = -1
  let bestGap = 100000
  let i = 0
  for o in rows {
    if o != null && o.value != null {
      let m = _tpMinutes(o.value)
      if m >= 0 {
        let gap = m > t ? m - t : t - m
        if gap < bestGap {
          bestGap = gap
          best = i
        }
      }
    }
    i = i + 1
  }
  return best
}

// Whether the box has room for the gray reading beside the typed text: a box
// narrower than 120px does not (its list still shows the reading). A width
// that is not in px ('100%', '') grows with its column: room.
fn _tpReadingFits(maxWidth: string, boxWidth: string) -> boolean {
  let w = boxWidth != '' ? boxWidth : maxWidth
  let m = regexMatch(w, '^(\d+)px$')
  if m == null { return true }
  return parseInt(m[1], 10) >= 120
}

// The colon appears at the fourth digit ("1030" reads 10:30 while typed), and
// nowhere earlier: three digits may still be H:MM. Text with a colon is left alone.
fn _tpMask(raw: any) -> string {
  if raw == null { return '' }
  let s = "{raw}"
  if s |> includes(':') { return s }
  if !regexTest(s, '^\d{4}$') { return s }
  return (s |> slice(0, 2)) + ':' + (s |> slice(2))
}

// What an HH:MM placeholder says on the box's clock ("14:00" reads "2:00 PM"
// on a 12-hour clock); any other placeholder ("--:--", "Optional") as written.
fn _tpPlaceholder(placeholder: string, twelve: boolean) -> string {
  if !regexTest(placeholder, '^[0-9][0-9]:[0-9][0-9]$') { return placeholder }
  let shown = _tpShown(placeholder, twelve)
  return shown != '' ? shown : placeholder
}

component TimePicker(
  value: string = "",
  format: string = "24",
  minuteStep: number = 1,
  label: text = "",
  disabled: boolean = false,
  // What an empty box says. An "HH:MM" one speaks the box's clock.
  placeholder: text = "--:--",
  // The box's announced name; else `label`, else "Time".
  ariaLabel: text = "",
  // The host's own error ring and line, which replace the box's "Not a time".
  error: boolean = false,
  errorMessage: text = "",
  // Passed to TextInput: 'default' | 'warning' | 'danger' | 'highlight' | 'accent'.
  tone: string = "default",
  // Passed to TextInput: 'sm' | 'md' | 'lg'.
  size: string = "md",
  // Passed to TextInput: a 44px-tall box below 768px.
  touch: boolean = false,
  // The host says this is a phone or tablet: 44px rows, no ↵ and no caret, and
  // the error line's 12-hour example is one a keypad can type ("215").
  touchDevice: boolean = false,
  // The box is a clock, not a sentence. '100%' fills a column. Below 120px the
  // gray reading is left out and the list is wider than the box.
  maxWidth: string = "170px",
  // An exact width for the box ('112px'); '' keeps it as wide as maxWidth allows.
  boxWidth: string = "",
  // The screen's own list, [{ value, label }], shown when the box is entered.
  // A value may be "HH:MM" or "2:30 PM"; both are read.
  options: array = [],
  // Quick picks for an empty box with no `options`: 'ahead' (Now, then the
  // next slots), 'back' (Now, then the slots before it), '' the whole day.
  picks: string = "",
  // Where an empty box's list opens, "HH:MM", when the box holds no time.
  anchor: string = "",
  // This box is an end: the start time it reads after ("5" after 1 PM is 5 PM),
  // and its list is the slots after the start.
  relativeTo: string = "",
  // The business day, in hours, that a bare 1-12 is read inside on a 12-hour clock.
  dayStart: number = 7,
  dayEnd: number = 21,
  // The UTC offset ("-05:00") whose clock a typed "now" and the Now pick read;
  // '' is the device's clock.
  tzOffset: string = "",
  // [{ value: 'HH:MM', label }] drawn as small buttons under the box.
  presets: array = []
) {
  @state {
    // The time the box holds, "HH:MM" 24-hour, or ''. Seeded from `value`, and
    // set when a time is taken, so a host that does not bind `value` back still
    // shows the time picked.
    cur: ''
    // The text typed since the box was entered. Only read while `editing`.
    draft: ''
    editing: false
    open: false
    // The lit row, -1 for none.
    at: -1
    // The arrows (or a click) moved the light: only then does Enter take a row
    // of an empty box's list.
    moved: false
    // The text last left unreadable; the box keeps it and the error line shows.
    leftBad: ''
    // `value` when the box was entered: what Escape gives back through `input`.
    kept: ''
    // An empty box's list, built when the box is entered: Now is read then.
    pickRows: []
  }

  @computed {
    twelve:      format == "12"
    amWord:      calendarMeridiem('am')
    pmWord:      calendarMeridiem('pm')
    nowWord:     t('Now')
    typedTrim:   trim(draft)
    typing:      editing && typedTrim != ''
    // At rest: a left-bad text, else the time on the box's clock, else a value
    // that is not a time as written (a host's "930" an error line points at).
    restText:    leftBad != '' ? leftBad : (cur != '' ? _tpShown(cur, twelve) : (_tpParse(value ?? '').ok ? '' : (value ?? '')))
    shownText:   editing ? draft : restText
    shownPlaceholder: _tpPlaceholder(placeholder, twelve)
    step:        minuteStep >= 15 ? minuteStep : 30
    optionList:  isList(options) ? options : []
    hasOptions:  optionList.length > 0
    pickMode:    picks != '' ? picks : 'day'
    // The list that opens on the box's time: the screen's, or the whole day
    // (Now-first quick picks open at their top).
    timedRows:   hasOptions ? optionList : (pickMode == 'day' ? pickRows : [])
    openValue:   _tpOpenValue(cur, anchor, relativeTo, dayStart, step)
    openIndex:   timedRows.length > 0 ? _tpRowAt(timedRows, openValue) : -1
    readings:    typing ? _tpReadings(draft, twelve, relativeTo, dayStart, dayEnd, tzOffset, amWord, pmWord) : []
    restRows:    hasOptions ? optionList : pickRows
    listRows:    typing ? readings : restRows
    showList:    open && !disabled && listRows.length > 0
    // The ↵ goes on the row Enter would take: the lit row while typing, or one
    // the arrows reached.
    enterShows:  !touchDevice && (typing || moved)
    fits:        _tpReadingFits(maxWidth, boxWidth)
    topLabel:    readings.length > 0 ? readings[0].label : ''
    reading:     typing && fits && at == 0 && topLabel != '' && toLowerCase(topLabel) != toLowerCase(typedTrim) ? topLabel : ''
    ownBad:      leftBad != '' && !editing && !error
    badWords:    twelve ? (touchDevice ? t('Not a time. Try 215 or 2:15 PM.') : t('Not a time. Try 530p or 5:30 PM.')) : t('Not a time. Try 1730 or 17:30.')
    showError:   error || ownBad
    errorWords:  error ? errorMessage : (ownBad ? badWords : '')
    boxName:     ariaLabel != '' ? ariaLabel : (label != '' ? label : t('Time'))
    caretIcon:   !touchDevice && !disabled ? 'chevron-down' : ''
    // A narrow box's list is wider than the box, so the narrow boxes keep
    // their width. '' leaves the list exactly the box's width.
    panelW:      fits ? '' : '128px'
    rowMinH:     touchDevice ? '44px' : '36px'
    boxW:        boxWidth != '' ? boxWidth : 'auto'
    boxMinW:     boxWidth != '' ? boxWidth : '92px'
    presetList:  isList(presets) ? presets : []
    hasPresets:  presetList.length > 0
  }

  @watch {
    // At mount and on every change. A parent writing back the string `change`
    // emitted parses to the time already held, so nothing moves. While the box
    // is typed in, its text is its own: a host that stores each `input` writes
    // the keystrokes back, and that is not a new time.
    value!: {
      if !editing {
        let p = _tpParse(value ?? '')
        cur = p.ok ? _tpHhmm(p.h, p.m) : ''
        leftBad = ''
      }
    }
    // The screen can redraw its own list while it is open (Tab from a start
    // commits it, and the page rewrites this end's options), and the new rows
    // come up at midnight. Light the open row again so its scroll-to runs.
    restRows: {
      relightOpenRow()
    }
    openIndex: {
      relightOpenRow()
    }
  }

  @actions {
    enter() {
      if disabled { return }
      kept = value ?? ''
      editing = false
      moved = false
      pickRows = _tpQuickPicks(pickMode, _tpNow(tzOffset), relativeTo, twelve, step, amWord, pmWord, nowWord)
      // Open first, then light the row: the row's scroll-to runs when `at`
      // changes, and a hidden list cannot scroll.
      open = true
      at = openIndex
      // Typing replaces a filled box rather than adding to it.
      if shownText != '' { selectFocusedText() }
    }
    relightOpenRow() {
      if open && !moved && !editing && openIndex >= 0 {
        at = -1
        at = openIndex
      }
    }
    handleType(v) {
      if disabled { return }
      editing = true
      leftBad = ''
      moved = false
      open = true
      draft = _tpMask(v)
      at = trim(draft) != '' ? 0 : openIndex
      emit("input", draft)
    }
    close() {
      editing = false
      draft = ''
      open = false
      at = -1
      moved = false
    }
    // Set a time: the one place `change` is emitted, once, and before `commit`,
    // so a host that stores `change` holds the time when it reads `commit`.
    setTime(hhmm, raw, inferred) {
      close()
      leftBad = ''
      let out = hhmm == '' ? '' : _tpEmitted(hhmm, twelve)
      let was = cur
      cur = hhmm
      if hhmm != was || out != value { emit("change", out) }
      emit("commit", { value: hhmm, display: _tpShown(hhmm, twelve), raw: raw, valid: true, inferred: inferred })
    }
    // A row of an empty box's list. The screen's own rows may say "2:30 PM", so
    // they are read like typed text; quick picks are already HH:MM.
    takeRest(row) {
      if hasOptions {
        let r = _tpResolve(row.value, twelve, relativeTo, dayStart, dayEnd, tzOffset)
        if r.ok { setTime(r.value, row.value, false) }
        return
      }
      setTime(row.value, row.value, false)
    }
    // Enter, Tab and leaving the box all come here.
    take() {
      if typing {
        let r = _tpResolve(draft, twelve, relativeTo, dayStart, dayEnd, tzOffset)
        if at >= 0 && at < readings.length {
          let row = readings[at]
          let same = r.ok && r.value == row.value
          setTime(row.value, same ? draft : _tpShown(row.value, twelve), same && r.inferred)
          return
        }
        if r.ok {
          setTime(r.value, draft, r.inferred)
          return
        }
        let bad = draft
        close()
        // Off, then on: leaving the same bad text twice is heard twice.
        leftBad = ''
        leftBad = bad
        emit("commit", { value: '', display: '', raw: bad, valid: false, inferred: false })
        return
      }
      if editing {
        // The text was deleted: the box is cleared.
        if cur != '' {
          setTime('', '', false)
          return
        }
        close()
        emit("commit", { value: '', display: '', raw: '', valid: true, inferred: false })
        return
      }
      if moved && at >= 0 && at < restRows.length {
        takeRest(restRows[at])
        return
      }
      // Left without typing (tabbing through): the box's text as it stands.
      let text = shownText
      close()
      let q = _tpResolve(text, twelve, relativeTo, dayStart, dayEnd, tzOffset)
      emit("commit", {
        value:    q.ok ? q.value : '',
        display:  q.ok ? _tpShown(q.value, twelve) : '',
        raw:      text,
        valid:    trim(text) == '' || q.ok,
        inferred: q.ok && q.inferred
      })
    }
    moveBy(d) {
      let n = listRows.length
      if n == 0 { return }
      open = true
      moved = true
      if at < 0 {
        at = d > 0 ? 0 : n - 1
        return
      }
      let next = at + d
      at = next < 0 ? 0 : (next > n - 1 ? n - 1 : next)
    }
    // Escape puts back the time the box held when it was entered, and gives a
    // host that stores each `input` its own text back.
    cancel() {
      let typed = editing && draft != kept
      close()
      leftBad = ''
      if typed { emit("input", kept) }
    }
    handleKey(e) {
      if e.key == 'ArrowDown' {
        e.preventDefault()
        moveBy(1)
      }
      if e.key == 'ArrowUp' {
        e.preventDefault()
        moveBy(-1)
      }
      if e.key == 'Enter' {
        // A row is about to be taken: the Enter is the list's, not the form's.
        if showList && at >= 0 && (typing || moved) { e.preventDefault() }
        take()
      }
      if e.key == 'Escape' {
        // Consumed only when there is something to close, so a dialog around a
        // closed box still closes on this Escape.
        if showList || editing {
          e.preventDefault()
          e.stopPropagation()
          cancel()
        } else {
          open = false
          at = -1
        }
      }
    }
    // mouse-down, not click: the box keeps its focus (no blur takes the typed
    // text first), and the row is taken in the same press.
    pickRow(e, idx) {
      e.preventDefault()
      at = idx
      moved = true
      take()
    }
    // A press on the list's scroll bar or padding must not blur the box.
    holdFocus(e) { e.preventDefault() }
    pickPreset(p) {
      let q = _tpParse(p.value ?? '')
      if q.ok { setTime(_tpHhmm(q.h, q.m), p.value, false) }
    }
  }

  block {
    layout: vertical, gap: 6px
    max-width: maxWidth

    block {
      layout: vertical

      // The box. The gray reading rides on TextInput's `suffix`, inside its
      // border; the caret is its `trailingIcon`, where Select draws one.
      block {
        width: boxW
        min-width: boxMinW
        TextInput(
          value: shownText,
          label: label,
          placeholder: shownPlaceholder,
          ariaLabel: boxName,
          inputMode: 'numeric',
          autocomplete: 'off',
          error: showError,
          errorMessage: errorWords,
          tone: tone,
          disabled: disabled,
          size: size,
          touch: touch,
          suffix: reading,
          trailingIcon: caretIcon
        ) {
          on change(v): handleType(v)
          on focus: enter()
          on blur: take()
          on keydown(e): handleKey(e)
        }
      }

      // The list: the box's IMMEDIATE next sibling, which is what `anchor:`
      // positions against (position:fixed, so it floats over the form).
      block {
        visibility: showList
        anchor: 'bottom'
        z-index: 200
        role: 'listbox'
        aria-label: t('Suggested times')
        width: panelW
        background: token.select-bg
        border: token.input-borderWidth + ' solid ' + semantic.border
        border-radius: token.select-radius
        max-height: 240px
        overflow: 'auto'
        shadow: '0 8px 24px rgba(14,22,38,0.14)'
        layout: vertical
        on mouse-down(e): holdFocus(e)

        each listRows as r, idx {
          block {
            min-height: rowMinH
            padding-x: 11px
            layout: horizontal, align: center, justify: between, gap: 8px
            cursor: 'pointer'
            border-top: match r.sep == true {
              true -> '1px solid ' + semantic.border,
              _ -> 'none'
            }
            background: match idx == at {
              true -> token.select-optionHover,
              _ -> 'transparent'
            }
            scroll-to: idx == at
            aria-selected: idx == at
            on mouse-down(e): pickRow(e, idx)
            on hover { background: token.select-optionHover }
            text(r.label) {
              style: idx == at ? type.body-md-strong : type.body-md
              color: idx == at ? semantic.interactive : semantic.text-primary
              white-space: 'nowrap'
            }
            // The ↵ on the row Enter would take. Its visibility on a block of its
            // own: bindVisibility owns the aria-hidden of the element it sits on.
            block {
              visibility: idx == at && enterShows
              text('↵') {
                aria-hidden: 'true'
                style: type.label-sm
                color: semantic.text-tertiary
              }
            }
          }
        }
      }
    }

    block {
      visibility: hasPresets
      layout: horizontal, gap: 6px, wrap
      each presetList as p (p.value) {
        Button(label: p.label, variant: 'ghost', size: 'sm', shape: 'pill', disabled: disabled) {
          on click: pickPreset(p)
        }
      }
    }
  }
}
