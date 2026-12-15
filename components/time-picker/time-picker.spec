@extern { selectFocusedText } from "@spec/components/field-next.js"

// TimePicker — the typed time box (I-9919).
//
// Vector's approved shared time picker, brought into Spec: type `530p`, see what
// it reads as, Enter takes the top row. Design:
// docs/superpowers/specs/2026-12-15-time-picker-typed-design.md, after Vector's
// docs/superpowers/specs/2026-12-13-shared-time-picker-design.md. The parse below
// is a port of Vector's web-spec/src/utils/time-input.spec without its "now" and
// time-zone helpers (Vector-only, like the end-after-start reading and presets).
//
// It replaced hour and minute arrow columns with an AM/PM button (0.x), which
// nothing in Vector's web app used. The props and the `change` contract are the
// arrows': `value`, `format`, `minuteStep`, `label`, `disabled`, and `change`
// emits "HH:MM" in format "24", "hh:MM AM" / "hh:MM PM" in format "12". It now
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
// list and the gray reading are what speak the locale's a. m. / p. m.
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

// Typed text as "HH:MM" on a 24-hour reading, or '' when it is not a time.
//   "0900" "900" "9" -> "09:00"   "13" -> "13:00"   "9:5" -> "09:05"
//   "2:30pm" "230p" -> "14:30"    "12am" -> "00:00"  "noon" -> "12:00"
// (Vector's normalizeTimeStr, without "now".)
fn _tpNormalize(raw: any) -> string {
  if raw == null { return '' }
  let s = "{raw}" |> trim() |> toLowerCase()
  if s == '' { return '' }
  if s == 'noon' { return '12:00' }
  if s == 'midnight' { return '00:00' }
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
//              the text is a word ("noon") or "9:5": read literally.
// (Vector's tiParse, without "now".)
fn _tpTyped(raw: any) -> any {
  if raw == null { return null }
  let s = "{raw}" |> trim() |> toLowerCase()
  if s == '' { return null }
  let m = regexMatch(s, '^(\d{1,2})(?::?(\d{2}))?\s*(a|am|p|pm)?\.?$')
  if m == null {
    let legacy = _tpNormalize(s)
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

// Typed text resolved to "HH:MM", { value, ok }. A bare 1-12 on a 12-hour clock
// is guessed: the reading inside the 7 AM to 9 PM day (Vector's default business
// day), the earlier one when both are. A 24-hour clock guesses nothing.
fn _tpResolve(raw: any, twelve: boolean) -> map {
  let p = _tpTyped(raw)
  if p == null { return { value: '', ok: false } }
  if !twelve || p.explicit || p.wide { return { value: _tpHhmm(p.h, p.m), ok: true } }
  let am = p.h % 12
  let pm = am + 12
  if am >= 7 && am < 21 { return { value: _tpHhmm(am, p.m), ok: true } }
  if pm >= 7 && pm < 21 { return { value: _tpHhmm(pm, p.m), ok: true } }
  return { value: _tpHhmm(am, p.m), ok: true }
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
fn _tpReadings(raw: any, twelve: boolean, am: string, pm: string) -> any {
  let s = _tpReadingText(raw)
  if s == '' { return [] }
  let p = _tpTyped(s)
  if p == null { return [] }
  let r = _tpResolve(s, twelve)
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

// The whole day, `step` minutes apart: an empty box's list.
fn _tpDayRows(step: number, twelve: boolean, am: string, pm: string) -> any {
  let rows = []
  for t in range(0, 1440, step) {
    let v = _tpHhmm(floor(t / 60), t % 60)
    push(rows, { value: v, label: _tpSpoken(v, twelve, am, pm), sep: false })
  }
  return rows
}

// The row an empty box's list opens on: the slot nearest the box's time, else
// 7:00. Never row zero, which is midnight.
fn _tpOpenIndex(hhmm: string, step: number) -> number {
  let p = _tpParse(hhmm)
  let total = p.ok ? p.h * 60 + p.m : 7 * 60
  let i = round(total / step)
  let last = floor(1439 / step)
  return i > last ? last : i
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

component TimePicker(value: string = "", format: string = "24", minuteStep: number = 1, label: text = "", disabled: boolean = false) {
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
  }

  @computed {
    twelve:      format == "12"
    amWord:      calendarMeridiem('am')
    pmWord:      calendarMeridiem('pm')
    typedTrim:   trim(draft)
    typing:      editing && typedTrim != ''
    shownText:   editing ? draft : (leftBad != '' ? leftBad : _tpShown(cur, twelve))
    step:        minuteStep >= 15 ? minuteStep : 30
    dayRows:     _tpDayRows(step, twelve, amWord, pmWord)
    readings:    typing ? _tpReadings(draft, twelve, amWord, pmWord) : []
    listRows:    typing ? readings : dayRows
    showList:    open && !disabled && listRows.length > 0
    topLabel:    readings.length > 0 ? readings[0].label : ''
    reading:     typing && at == 0 && topLabel != '' && toLowerCase(topLabel) != toLowerCase(typedTrim) ? topLabel : ''
    showBad:     leftBad != '' && !editing
    badWords:    twelve ? t('Not a time. Try 530p or 5:30 PM.') : t('Not a time. Try 1730 or 17:30.')
    boxName:     label != '' ? label : t('Time')
    caretIcon:   disabled ? '' : 'chevron-down'
  }

  @watch {
    // At mount and on every change. A parent writing back the string `change`
    // emitted parses to the time already held, so nothing moves.
    value!: {
      let p = _tpParse(value)
      cur = p.ok ? _tpHhmm(p.h, p.m) : ''
      leftBad = ''
    }
  }

  @actions {
    enter() {
      if disabled { return }
      editing = false
      moved = false
      // Open first, then light the row: the row's scroll-to runs when `at`
      // changes, and a hidden list cannot scroll.
      open = true
      at = _tpOpenIndex(cur, step)
      // Typing replaces a filled box rather than adding to it.
      if shownText != '' { selectFocusedText() }
    }
    handleType(v) {
      if disabled { return }
      editing = true
      leftBad = ''
      moved = false
      open = true
      draft = _tpMask(v)
      at = trim(draft) != '' ? 0 : _tpOpenIndex(cur, step)
    }
    close() {
      editing = false
      draft = ''
      open = false
      at = -1
      moved = false
    }
    // Set a time: the one place `change` is emitted, once.
    setTime(hhmm) {
      close()
      leftBad = ''
      let out = hhmm == '' ? '' : _tpEmitted(hhmm, twelve)
      let was = cur
      cur = hhmm
      if hhmm != was || out != value { emit("change", out) }
    }
    // Enter, Tab and leaving the box all come here.
    take() {
      if typing {
        if at >= 0 && at < readings.length {
          setTime(readings[at].value)
          return
        }
        let r = _tpResolve(draft, twelve)
        if r.ok {
          setTime(r.value)
          return
        }
        let bad = draft
        close()
        // Off, then on: leaving the same bad text twice is heard twice.
        leftBad = ''
        leftBad = bad
        return
      }
      if editing {
        // The text was deleted: the box is cleared.
        if cur != '' {
          setTime('')
          return
        }
        close()
        return
      }
      if moved && at >= 0 && at < dayRows.length {
        setTime(dayRows[at].value)
        return
      }
      close()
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
        // closed box still closes on this Escape. Puts the earlier time back.
        if showList || editing {
          e.preventDefault()
          e.stopPropagation()
          close()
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
  }

  block {
    layout: vertical
    width: 170px

    // The box. The gray reading rides on TextInput's `suffix`, inside its
    // border; the caret is its `trailingIcon`, where Select draws one.
    block {
      TextInput(
        value: shownText,
        label: label,
        placeholder: '--:--',
        ariaLabel: boxName,
        inputMode: 'numeric',
        autocomplete: 'off',
        error: showBad,
        errorMessage: showBad ? badWords : '',
        disabled: disabled,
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
          min-height: 36px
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
            visibility: idx == at && (typing || moved)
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
}
