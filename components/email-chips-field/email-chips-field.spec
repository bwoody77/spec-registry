// EmailChipsField — a LIST of people to email, one chip each: picked from the
// people the app suggests, or typed as an address.
//
// A registry component since 2026-12-13 (avento-apps#294): Vector's kit field
// (kit/email-chips-field.spec) plus suggestions, used for To, Cc and Bcc in
// SendEmailDialog. Vector's held plain address strings; this one holds people,
// so a picked person keeps their name and `userId`.
//
// A person is `{ email, name?, userId? }`. `userId` lets the app's server apply
// that person's email settings. An address appears once, whatever its case.
//
// WHAT PUTS AN ADDRESS ON THE LIST
//   - Picking a suggestion: a click, or Enter on the highlighted row.
//   - Enter, a comma, or leaving the field, on typed text shaped like an
//     address. One that is a suggestion's address takes that suggestion's name
//     and userId. Text that is not an address stays in the input and the field
//     says so (emailNotAnAddress), never while the person is still typing. A
//     comma after text with no @ is part of a name being searched for
//     ("Delgado, Carlos"), so it adds nothing and faults nothing.
//   - A space after typed text that is already a full address, so a list of
//     addresses can be typed or pasted the way one says them. A space after
//     anything else is part of a search ("carlos delg") and adds nothing.
//
// The first suggestion is highlighted as the list opens, so Enter on "delg"
// takes the row the person can see is marked. Typed text that is already a full
// address highlights none: Enter adds what was typed, unless the arrows moved
// to a row. A comma, a space and leaving the field never pick a suggestion.
//
// SUGGESTIONS are the app's: `[{ name, email, userId?, about? }]`, `about`
// being a word on who they are ("Payer"). The field shows those whose name and
// email hold every word typed and who are not on the list yet. An app with too
// many people to hand over at once answers `pending(text)` with a new list.
//
// CONTROLLED, as Vector's: `value` is the list, `pending` what is still typed.
// The field emits `change(list)` and `pending(text)` and changes neither
// itself, so a form's Save can check what is still typed, with the field's own
// words, and not drop it:
//
//   @import { emailChipsPendingError, emailChipsWithPending } from "@spec/components/email-chips-field"
//
// The page's `error` + `errorMessage` win the caption, as on EmailField. When
// the page says the field's own sentence, the field drops its copy
// (`yieldToHost`), so a page that turns its error off and straight back on
// empties the line for that moment and the second refusal is heard (Vector
// #1430, #1654); and the page taking the words over is an attempt of its own,
// so the field empties the line for a moment there too (`hush`, spec I-4974).
//
// `actionLabel` draws a link at the box's right end (a "Bcc" that opens another
// line) and emits `action`.
//
// Emits: change(list) · pending(text) · action

// ── The fns ──────────────────────────────────────────────────────────────────

fn emailChipsStr(v: any) -> string {
  if v == null { return '' }
  return '' + v
}

// What makes two addresses one: trimmed, whatever their case.
fn emailChipsKey(p: any) -> string {
  if p == null { return '' }
  return toLowerCase(emailTrim(emailChipsStr(p.email)))
}

// Is this address one of these people's?
fn emailChipsHas(people: any, email: any) -> boolean {
  if !isList(people) { return false }
  let key = toLowerCase(emailTrim(emailChipsStr(email)))
  return key != '' && (people |> some(p => emailChipsKey(p) == key))
}

// One person as the list holds them: the address trimmed, and a name and a
// userId only when there is one.
fn emailChipsPerson(p: any) -> map {
  let email = emailTrim(emailChipsStr(p.email))
  let name = emailChipsStr(p.name) |> trim()
  let hasUser = p.userId != null && p.userId != ''
  if name != '' && hasUser { return { email: email, name: name, userId: p.userId } }
  if name != '' { return { email: email, name: name } }
  if hasUser { return { email: email, userId: p.userId } }
  return { email: email }
}

// An app's list of people as the field holds it: each address once, the first
// kept, and nobody without one.
fn emailChipsPeople(people: any) -> list {
  if !isList(people) { return [] }
  return people |> reduce((all, p) => emailChipsKey(p) == '' || emailChipsHas(all, p.email) ? all : all + [emailChipsPerson(p)], [])
}

// "Name · email", or whichever of the two there is.
fn emailPersonLabel(p: any) -> string {
  if p == null { return '' }
  let name = emailChipsStr(p.name) |> trim()
  let email = emailChipsStr(p.email) |> trim()
  if name != '' && email != '' && name != email { return name + ' · ' + email }
  if name != '' { return name }
  return email
}

// A chip on a phone, where both do not fit: the name, or the address of someone
// with none. Its remove button still says both.
fn emailPersonShort(p: any) -> string {
  let name = emailChipsStr(p.name) |> trim()
  return name != '' ? name : emailPersonLabel(p)
}

// The suggestions for what is typed: those whose name and email hold every word
// of it, less the people already on the list. Eight at most.
fn emailChipsMatches(suggestions: any, value: any, typed: any) -> list {
  let q = toLowerCase(emailTrim(emailChipsStr(typed)))
  if q == '' || !isList(suggestions) { return [] }
  let words = split(q, ' ') |> filter(w => w != '')
  return suggestions
    |> filter(s => emailChipsKey(s) != '' && !emailChipsHas(value, s.email) && emailChipsHolds(s, words))
    |> slice(0, 8)
}

fn emailChipsHolds(s: any, words: list) -> boolean {
  let hay = toLowerCase(emailChipsStr(s.name) + ' ' + emailChipsStr(s.email))
  return !(words |> some(w => !(hay |> includes(w))))
}

// Is the typed text a whole address, so a space after it adds it?
fn emailChipsFull(typed: any) -> boolean {
  let v = emailTrim(emailChipsStr(typed))
  return v != '' && !includes(v, ',') && emailFieldError(v) == ''
}

// Why the typed text cannot go on the list, '' when it can, or when there is
// none. An address already on the list is no problem: it is simply there.
fn emailChipsPendingError(value: any, pending: any, max: number) -> string {
  let v = emailTrim(emailChipsStr(pending))
  if v == '' { return '' }
  // A comma parts two addresses, so one inside is never an address.
  if emailFieldError(v) != '' || includes(v, ',') { return emailNotAnAddress(v) }
  let n = isList(value) ? value.length : 0
  if n >= max && !emailChipsHas(value, v) { return t("No more than {max} addresses on this line.") }
  return ''
}

// The list with the typed address on it, as the suggestion it belongs to when
// there is one. The list as it was when nothing is typed, or it is on already.
// Check emailChipsPendingError first.
fn emailChipsWithPending(value: any, pending: any, suggestions: any) -> list {
  let list = isList(value) ? value : []
  let v = emailTrim(emailChipsStr(pending))
  if v == '' || emailChipsHas(list, v) { return list }
  let known = isList(suggestions) ? (suggestions |> filter(s => emailChipsKey(s) == toLowerCase(v))) : []
  return list + [known.length > 0 ? emailChipsPerson(known[0]) : { email: v }]
}

// ── The field ────────────────────────────────────────────────────────────────
component EmailChipsField(
  value:        list    = [],
  pending:      string  = '',
  suggestions:  list    = [],
  // Drawn above the box; '' for a page that labels the line itself, which then
  // passes `ariaLabel`.
  label:        text    = '',
  ariaLabel:    text    = '',
  placeholder:  text    = 'Add an address…',
  error:        boolean = false,
  errorMessage: text    = '',
  max:          number  = 10,
  disabled:     boolean = false,
  field:        string  = '',
  // A link at the box's right end, '' for none.
  actionLabel:  text    = '',
  // The chips' fill, '' for RemovableChip's own (semantic.surface-raised).
  chipBackground: string = '',
  testId:       string  = ''
) {
  @state {
    // Mirrors `pending`; the primitive textInput binds a local signal.
    draft: pending
    // Set when a commit was refused; cleared by the next keystroke.
    refused: false
    // On for one moment while the page takes over the field's words (header).
    hush: false
    // The suggestions are down. Typing opens them; a pick, Escape and leaving
    // the field close them.
    listOpen: false
    highlightIndex: 0
    // The arrows moved to a row, so Enter takes it even over a full address.
    moved: false
    focused: false
    listId: uniqueId('email-chips')
  }

  // Under 640px, and on iOS and Android, a chip is the name alone and a
  // suggestion's address goes under its name: there is no room for both.
  @viewport { sm: 640px }

  @watch {
    pending: { if pending != draft { draft = pending } }
    // Both: a page may hand its two props over one at a time, so whichever
    // lands second is the one that finds them saying the same thing.
    error: { hostSays() }
    errorMessage: { hostSays() }
  }

  @computed {
    people:     isList(value) ? value : []
    count:      people.length
    matches:    listOpen && !disabled ? emailChipsMatches(suggestions, people, draft) : []
    matchLen:   matches.length
    showList:   matchLen > 0
    // -1: no row is marked (header).
    activeIndex: !showList || (!moved && emailTrim(draft) != '' && emailFieldError(draft) == '') ? 0 - 1 : (highlightIndex < matchLen ? highlightIndex : 0)
    ownMsg:     refused ? emailChipsPendingError(people, draft, max) : ''
    showErr:    error || ownMsg != ''
    shownMsg:   hush ? '' : (error ? errorMessage : ownMsg)
    // TextInput's box, so it matches the fields above and below it.
    boxBorder:  token.input-borderWidth + ' solid ' + (showErr ? semantic.destructive : (focused ? token.input-focusBorder : token.input-border))
    boxShadow:  focused ? ('0 0 0 3px ' + token.input-focusRing) : token.input-shadow
    // Room for an address once one is being typed: past the chips when there is
    // none beside them.
    inputMin:   draft.length > 12 ? '200px' : '110px'
    inputHint:  count > 0 ? t('Add another…') : placeholder
    inputAria:  ariaLabel != '' ? ariaLabel : (label != '' ? label : t('Email addresses'))
    invalid:    showErr ? 'true' : 'false'
    expanded:   showList ? 'true' : 'false'
    // null takes the attribute off.
    controls:   showList ? listId : null
    activeId:   activeIndex >= 0 ? listId + '-' + activeIndex : null
    testIdAttr: testId != '' ? testId : null
    hasAction:  actionLabel != ''
    rowColumns: sm ? 'minmax(0, 1fr) 200px' : 'minmax(0, 1fr)'
    rowGap:     sm ? '0px 10px' : '0px'
  }

  @actions {
    // The page is saying the field's own sentence: drop the field's copy, so
    // the page turning its error off empties the line.
    yieldToHost() {
      if error && refused && errorMessage == ownMsg { refused = false }
    }
    // The page started saying the field's own sentence (an attempt it
    // refused): yield, and empty the line for that moment so it is heard.
    hostSays() {
      if error && refused && errorMessage == ownMsg {
        refused = false
        hush = true
        hush = false
      }
    }
    typed() {
      refused = false
      highlightIndex = 0
      moved = false
      listOpen = true
      // The comma is read here, not off a key: a phone's keyboard sends none.
      if regexTest(draft, '@.*,$') {
        draft = draft |> regexReplace(',$', '')
        emit("pending", draft)
        commit()
        return
      }
      // The space likewise, on iOS and Android. The web's email input drops a
      // trailing space before this sees it, so there handleKey reads the key.
      if regexTest(draft, ' $') && emailChipsFull(draft) {
        draft = emailTrim(draft)
        emit("pending", draft)
        commit()
        return
      }
      emit("pending", draft)
    }
    commit() {
      listOpen = false
      if emailTrim(draft) == '' {
        clearDraft()
        return
      }
      if emailChipsPendingError(people, draft, max) != '' {
        // error-clear-allow: enter() clears before it commits, so a repeat is said again; leaving the field must not repeat it.
        refused = true
        yieldToHost()
        return
      }
      let next = emailChipsWithPending(people, draft, suggestions)
      let added = next.length > count
      clearDraft()
      if added { emit("change", next) }
    }
    left() {
      focused = false
      commit()
    }
    clearDraft() {
      refused = false
      listOpen = false
      if draft != '' {
        draft = ''
        emit("pending", '')
      }
    }
    pick(s) {
      if count >= max {
        // The same words a typed address past the limit gets.
        draft = s.email
        emit("pending", draft)
        commit()
        return
      }
      clearDraft()
      emit("change", people + [emailChipsPerson(s)])
    }
    enter() {
      if activeIndex >= 0 {
        pick(matches[activeIndex])
        return
      }
      // Off first, so Enter on the same bad address again is heard again.
      refused = false
      commit()
    }
    move(by) {
      if !showList { return }
      highlightIndex = activeIndex < 0 ? (by > 0 ? 0 : matchLen - 1) : (activeIndex + by + matchLen) % matchLen
      moved = true
    }
    handleKey(event) {
      if event.key == 'Enter' {
        event.preventDefault()
        enter()
        return
      }
      // Like Enter, but what was typed: a space never picks a row.
      if event.key == ' ' && emailChipsFull(draft) {
        event.preventDefault()
        refused = false
        commit()
        return
      }
      if event.key == 'ArrowDown' && showList {
        event.preventDefault()
        move(1)
        return
      }
      if event.key == 'ArrowUp' && showList {
        event.preventDefault()
        move(0 - 1)
        return
      }
      // Only while it closes the list: otherwise it is the dialog's.
      if event.key == 'Escape' && showList {
        event.preventDefault()
        listOpen = false
        return
      }
      if event.key == 'Backspace' && draft == '' && count > 0 {
        emit("change", people |> slice(0, count - 1))
      }
    }
    removeAt(email) {
      emit("change", people |> filter(p => p.email != email))
    }
    // A press on the list must not take focus from the input: leaving the field
    // commits what is typed, so the press would first fault "delg". On iOS and
    // Android a tap does not take it, and neither reads this.
    keepFocus(event) { event.preventDefault() }
  }

  block {
    layout: vertical, gap: 4px
    min-width: 0px
    data-field: field
    data-testid: testIdAttr
    block {
      visibility: label != ''
      text(label) { color: semantic.text-secondary, style: type.label-sm-strong }
    }
    block {
      border: boxBorder
      shadow: boxShadow
      border-radius: token.input-radius
      padding: 4px 6px
      min-height: 36px
      background: token.input-bg
      layout: horizontal, gap: 6px, align: center, wrap
      each people as p (p.email) {
        RemovableChip(label: sm ? emailPersonLabel(p) : emailPersonShort(p), value: p.email, shape: 'pill', tone: 'neutral', labelLevel: type.body-sm, background: chipBackground, removeLabel: "Remove {emailPersonLabel(p)}", disabled: disabled) {
          on remove(v): removeAt(v)
        }
      }
      block {
        grow: true
        min-width: inputMin
        padding: 2px 4px
        textInput(draft) {
          border: 'none'
          background: 'transparent'
          width: 100%
          type: 'email'
          autocomplete: 'off'
          placeholder: inputHint
          aria-label: inputAria
          aria-invalid: invalid
          role: 'combobox'
          aria-autocomplete: 'list'
          aria-expanded: expanded
          aria-controls: controls
          aria-activedescendant: activeId
          disabled: disabled
          on input: typed()
          on keydown(event): handleKey(event)
          on focus: { focused = true }
          on blur: left()
        }
      }
      block {
        visibility: hasAction
        padding: '0 6px 0 0'
        Button(label: actionLabel, variant: 'link', disabled: disabled) { on click: emit("action") }
      }
    }
    // Over what is under the field, as wide as the box.
    block {
      visibility: showList
      id: listId
      anchor: 'bottom'
      z-index: 200
      role: 'listbox'
      aria-label: inputAria
      background: token.select-bg
      border: '1px solid ' + token.select-border
      border-radius: token.select-radius
      shadow: elevation.floating
      max-height: 264px
      overflow: auto
      layout: vertical
      on mousedown(event): keepFocus(event)
      each matches as s, i (s.email) {
        block {
          id: listId + '-' + i
          padding: 8px 10px
          cursor: 'pointer'
          background: i == activeIndex ? token.select-optionHover : 'transparent'
          layout: grid, columns: rowColumns, gap: rowGap
          scroll-to: i == activeIndex
          aria-selected: i == activeIndex
          on click: pick(s)
          on hover { background: token.select-optionHover }
          block {
            min-width: 0px
            layout: horizontal, gap: 8px, align: center, wrap
            text(emailChipsStr(s.name) != '' ? s.name : s.email) { color: semantic.text-primary, style: type.body-md }
            text(emailChipsStr(s.about)) { visibility: emailChipsStr(s.about) != '', color: semantic.text-tertiary, style: type.body-sm }
          }
          block {
            width: 100%
            min-width: 0px
            visibility: emailChipsStr(s.name) != ''
            text(s.email) { color: semantic.text-secondary, style: type.body-sm, overflow-wrap: 'anywhere' }
          }
        }
      }
    }
    ErrorLine(message: shownMsg, name: field, level: type.body-sm)
  }
}
