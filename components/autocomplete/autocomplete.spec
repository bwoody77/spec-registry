// Autocomplete — typing-driven combobox.
//
// A TextInput that opens an inline dropdown beneath itself filtered by
// what the user types. Use this instead of `Select(searchable: true)`
// when the option list is long enough that "click → popup → click search →
// type" is too many steps. The user just clicks the field and starts
// typing; matches appear as they go.
//
// Two activation modes (toggled by `openOnFocus`):
//
//   • openOnFocus: false (default) — dropdown opens only after the user
//     starts typing. Best for very long lists where popping a giant
//     menu on every focus would be noisy. Pairs naturally with server-
//     side filtering (caller recomputes `options` from a debounced
//     query against the bound `value`).
//
//   • openOnFocus: true — clicking/focusing the field opens the dropdown
//     immediately with all options visible; typing then narrows the
//     list. This is the "dropdown that also accepts typing" UX — the
//     right choice for short bounded lists (aircraft, instructors,
//     time slots) where users often want to browse without typing.
//     This mode also paints Select's chevron-down caret INSIDE the field
//     at its right edge, so the field advertises the menu it drops;
//     clicking the caret focuses the input and opens it.
//     Typing-driven mode (the default) deliberately has no caret — there
//     is no menu to promise until the user has typed.
//
// Two value modes (toggled by `freeText`):
//
//   • Strict (default) — value MUST come from the options list. The input
//     shows the matching option's `label` when not being edited; on blur
//     the typed text reverts to the selected label. Internal filter trims
//     `options` against the typed query.
//
//   • freeText: true — value is whatever the user types. Suggestions are
//     hints — typing "06A2" (not in the list) is preserved and emitted
//     as-is. The caller is responsible for filtering / scoring `options`
//     externally (typically by recomputing them from the bound `value`
//     signal); the component does NO internal filter in this mode, and
//     no client-side revert on blur. Use this for ICAO/airport pickers,
//     tag inputs, or any field where a free string is sometimes valid.
//
// Props
//   options:      [{ label, value, detail? }] — list of suggestions. An
//                                       option's `detail` (0.13.0) is drawn as
//                                       a second, smaller gray line under its
//                                       label ("1981-03-02 · 165 lb" under a
//                                       person's name). Filtering and Enter's
//                                       exact match read the label only. An
//                                       option without one is a single line,
//                                       as before.
//   value:        string             — currently-selected `value`. In
//                                       strict mode, the input shows the
//                                       matching option's `label` while
//                                       idle; in freeText mode the input
//                                       just shows `value` directly.
//   placeholder:  string             — empty-state placeholder.
//   error:        boolean            — destructive-tinted border.
//   freeText:     boolean            — see modes above. Default false.
//   clearable:    boolean            — draw the Clear pill while something
//                                       is selected. Default true.
//   emptyText:    text               — the hint when a typed search matches
//                                       nothing. Empty (the default) says
//                                       "No matches for <query>"; a caller
//                                       searching people can say "No one by
//                                       that name".
//
// Events
//   change(v):    in strict mode, fires with the picked option's `value`
//                 (or `''` on Clear). In freeText mode, fires on every
//                 keystroke with the typed text, AND on pick with the
//                 selected option's value.
//
// Keyboard
//   ArrowDown / ArrowUp — move highlight (wraps).
//   Enter               — commits when the user has arrow-keyed a highlight,
//                         when the typed text exactly matches an option label,
//                         or (strict mode) when typing has narrowed the list to
//                         a single option. Otherwise it just closes: Enter on an
//                         untouched field must never commit whichever option
//                         happens to sit at the default highlight position.
//   Escape              — close dropdown without picking.
//   Tab                 — in strict mode, commits the typed text when it
//                         exactly matches an option label (case-insensitive);
//                         otherwise reverts to the selected label so the
//                         field never displays an uncommitted value. In
//                         freeText mode it just closes the dropdown.
//
// Floating dropdown — the suggestion panel is anchored to the input row via
// `anchor: 'bottom'`, which positionDropdown renders position:fixed with
// viewport-relative coords. It therefore floats OVER the page (no sibling
// push-down) and escapes any overflow:hidden|auto ancestor (scrollable cards,
// data grids, modal bodies) — same pattern as Select / MultiSelect.
// positionDropdown only restyles the panel in place (no reparenting), so it
// stays a child of this component's wrapper.
//
// Outside-click dismissal — the panel carries `role="listbox"` and
// `data-autocomplete-popup` so a host application can wire its own
// outside-click → Escape dispatch (see e.g. the popup.js helper used by golf /
// vector). Such helpers must detect visibility via offsetHeight rather than
// offsetParent: a position:fixed element reports offsetParent === null even
// when fully visible. Spec's `overlay()` would auto-dismiss but tends to
// collapse the surrounding layout when nested in a vertical stack; the
// anchored-panel approach here is more predictable.
//
// Styling — uses semantic + token color names so it adapts to themes.
// Override `font` and `border` tokens via the host's @theme to reskin.

fn _wrapIndex(index: number, delta: number, len: number) -> number {
  if len <= 0 { return 0 }
  return ((index + delta) % len + len) % len
}

component Autocomplete(
  options: array = [],
  value: string = "",
  placeholder: text = "Type to search…",
  error: boolean = false,
  errorMessage: text = "",
  disabled: boolean = false,
  freeText: boolean = false,
  openOnFocus: boolean = false,
  // Draw the inline Clear pill while something is selected. False is for a
  // field that saves on pick and must never be emptied by one click (Vector's
  // charter trip "Billed to", I-4171): there a pill that does nothing reads
  // as broken. The default keeps every existing caller's pill.
  clearable: boolean = true,
  // The hint under a typed search that matches nothing. A default cannot
  // hold the typed query, so empty (the default) keeps "No matches for
  // {query}" for every existing caller (Vector I-6767, #6393).
  emptyText: text = "",
  // The option value the panel opens on. Empty (the default) means "open on
  // the value, as Select does" — see openIndex. It exists for the case a bound
  // value cannot express: an EMPTY field that still knows roughly where the
  // user is going, and a value that is not one of the options at all.
  highlight: string = "",
  // Supplied by the compiler from the adjacent visible label; forwarded
  // to the wrapped TextInput, which is the element that needs the name.
  ariaLabel: text = "",
  // `data-testid` on the root element, for an end-to-end test to find this
  // one field by (Vector #24). Empty, the default, emits no attribute, so
  // every caller that never passed one renders exactly as before. Not
  // forwarded to the wrapped TextInput: one id names one element.
  testId: string = "",
  // Forwarded to the wrapped TextInput: below 768px the field is drawn at
  // least 44px tall, a finger-high target on a phone form (Vector #7405).
  // Below 768px Clear moves inside the field too, as an X in a 44px square
  // where the caret was (spec#549, see `touchClear`). Off by default, and
  // from 768px up nothing changes.
  touch: boolean = false
) {
  // `touch`'s threshold, the same 768px TextInput's `touch` turns off at. One
  // MediaQueryList is shared by every component asking it (breakpoints.ts).
  @viewport { md: 768px }

  @state {
    query: ""
    open: false
    typing: false
    highlightIndex: 0
    // True only once the user has actively moved the highlight with the
    // arrow keys. Distinguishes "option 0 is highlighted because it's the
    // default resting position" from "the user chose this option". Enter
    // must NOT silently commit the default-position option (that booked
    // phantom 6:00 AM flights — the first time-slot option — when a user
    // pressed Enter on an empty/partial field). Reset on focus / fresh
    // input so a stale highlight can't leak across edits.
    userHighlighted: false
    // The input has focus. Read by the phone Clear (clearFromField): its
    // mouse-down keeps the focus where it was, so a focused openOnFocus field
    // reopens its list after Clear, as a fresh focus would have opened it.
    hasFocus: false
    // True from a Tab that committed (handleTabAway, either mode) until the
    // blur that Tab causes. That blur would otherwise commit AGAIN, and by
    // then `typing` is false, so `inputValue` is the `value` prop the host
    // has not updated yet: the second commit carried the OLD value ("" for a
    // new line) and a page that saves on commit blanked what was just typed
    // (claude-inbox I-7186). Cleared by that blur, and by focus and input, so
    // a later blur with no Tab still commits.
    tabCommitted: false
  }

  @computed {
    safeOptions:    options != null ? options : []
    // null removes the attribute; "" would set data-testid="".
    testIdAttr:     testId != "" ? testId : null
    selectedOption: safeOptions |> find(o => o.value == value)
    selectedLabel:  selectedOption != null ? selectedOption.label : ""

    // In strict mode the input shows the option label while idle; in
    // freeText mode it shows the raw `value` (typed by the user) since
    // there's no canonical label to revert to. While typing, both modes
    // show the in-progress `query` string.
    inputValue:     typing ? query : (freeText ? value : selectedLabel)

    qLower:         query.toLowerCase()

    // Strict mode: filter client-side so the dropdown narrows as the user
    // types. freeText mode: the CALLER controls `options` (typically by
    // recomputing matches from the bound `value` signal with its own
    // scoring), so don't filter again — we'd just chew the caller's
    // pre-ranked list.
    filteredOptions: freeText
                      ? safeOptions
                      : (typing && query != "" ? (safeOptions |> filter(o => o.label.toLowerCase().includes(qLower))) : safeOptions)

    // freeText has no "selected option" concept — the value IS the typed
    // string. We still hide the Clear pill while the dropdown is open in
    // freeText, since there's no resting "selected" state to clear FROM.
    hasSelection:   freeText ? (value != "" && !typing) : (selectedOption != null && !typing)

    // Dropdown caret, handed to the wrapped TextInput so it paints INSIDE the
    // field's border — the same mark, size and tone Select uses, so a browse-
    // style Autocomplete reads as a sibling of the Selects beside it rather
    // than as a plain text field that mysteriously drops a menu. It used to be
    // a "▾" text glyph in a block of its own OUTSIDE the input, which is what
    // made it look bolted on next to the field instead of part of it.
    //
    // Only in openOnFocus mode. Without it there IS no menu to promise until
    // the user has typed something, and a permanent caret on a typing-driven
    // search field would advertise a dropdown that clicking cannot produce.
    // "" is the TextInput's "no trailing icon" value.
    //
    // It needs no click handler of its own any more: TextInput's field
    // container is a <label> wrapping the input, so a click on the caret is
    // delegated to the input, which fires the focus event this component
    // already listens to. That is strictly better than the old block's
    // `on click: handleFocus()` — the caret press now really does put the
    // caret in the field, instead of opening a menu the user then had to
    // click again to type into.
    //
    // The phone Clear (touchClear, below) takes the caret's place while it
    // shows, so the caret is declared after it.

    // Who may Clear: something is picked, the field is not being edited, the
    // caller allows it (`clearable`), and the field is enabled.
    canClear:       clearable && hasSelection && !disabled
    // Clear on a phone (spec#549): with `touch` below 768px it is an X inside
    // the field's right edge, a 44px square that replaces the caret, instead
    // of the "Clear" pill beside the field. The pill was 31px tall, took taps
    // over 25px, and cost the picked name about 48px of a 390px screen
    // (Vector's New Trip cut "Dave Ortiz" to "Dave O"). A square beside the
    // caret would give the name nothing back, so the X is drawn INSTEAD of the
    // caret, and the box has no padding after it. Tapping the field still
    // opens the list: the label around the input takes that click.
    touchClear:     touch && !md && canClear
    clearIcon:      touchClear ? "x" : ""
    pillShown:      canClear && !touchClear
    caretIcon:      openOnFocus && !disabled && !touchClear ? "chevron-down" : ""

    matchLen:       filteredOptions.length
    safeIndex:      matchLen > 0 && highlightIndex < matchLen ? highlightIndex : 0

    // WHERE THE PANEL OPENS — `highlight` if the caller named a row, else the
    // option matching `value`, else the first one.
    //
    // The middle term is parity with Select, which has opened on its selection
    // since `selectedIndex` landed. This component instead reset the highlight
    // to 0 on every focus, and the panel scrolls to whatever is highlighted —
    // so an openOnFocus field opened on its FIRST option no matter how long the
    // list was or what the field already held. On a 48-slot half-hour time list
    // that is 12:00 AM, every time, on a booking form schedulers live in.
    //
    // Used on FOCUS only. `handleInput` still resets to 0, because once the
    // user types, the right row is the top of what they typed — in freeText the
    // caller has re-ranked `options` around it — not wherever the panel opened.
    highlightOption: highlight != "" ? safeOptions.find(o => o.value == highlight) : null
    openIndex:      highlightOption != null
                      ? safeOptions.findIndex(o => o.value == highlight)
                      : (selectedOption != null ? safeOptions.findIndex(o => o.value == value) : 0)
    // The floating panel is shown when there are matches to list OR a typed
    // query yielded none (so the "no matches" hint can render). Both the
    // options list and the empty hint live inside this single anchored panel.
    showEmptyHint:  open && typing && query != "" && matchLen == 0
    showPanel:      open && (matchLen > 0 || showEmptyHint)
  }

  @actions {
    handleFocus() {
      tabCommitted = false
      hasFocus = true
      if disabled { return }
      if openOnFocus {
        open = true
        // Stay in "not typing" mode so the input shows the selected label
        // (strict) or the raw value (freeText) until the user actually
        // types. filteredOptions reduces to safeOptions when query == "",
        // so all options are visible on focus.
        typing = false
        query = ""
        // NOT 0 — see openIndex. `userHighlighted` stays false, so opening ON a
        // row still does not let Enter commit it: the phantom-6:00-AM guard is
        // about whether the USER chose the row, which opening somewhere is not.
        highlightIndex = openIndex
        userHighlighted = false
      }
    }
    handleInput(v) {
      if disabled { return }
      tabCommitted = false
      query = v
      typing = true
      // openOnFocus: stay open while the field has focus; v != "" still
      // toggles open for the non-focus path.
      open = openOnFocus || v != ""
      highlightIndex = 0
      userHighlighted = false
      // freeText: propagate every keystroke so the caller's signal tracks
      // what the user is typing (and can refresh `options` from it).
      // Strict: stay silent until pickOption / clearSelection.
      if freeText { emit("change", v) }
    }
    pickOption(opt) {
      emit("change", opt.value)
      // A pick is also a commit — see the `commit` note on handleBlur. A
      // wrapper that normalizes typed text has to hear about the picked row
      // too, or it normalizes only half the ways a value can arrive.
      emit("commit", opt.value)
      query = ""
      typing = false
      open = false
      highlightIndex = 0
      userHighlighted = false
    }
    clearSelection() {
      emit("change", "")
      query = ""
      typing = false
      open = false
      highlightIndex = 0
      userHighlighted = false
    }
    // The phone X. The button keeps the focus where it was (no blur, so no
    // commit of the old value), so a focused openOnFocus field opens its full
    // list again, as tapping into it would have.
    clearFromField() {
      clearSelection()
      if hasFocus && openOnFocus {
        open = true
        highlightIndex = 0
      }
    }
    moveDown() {
      if matchLen > 0 {
        highlightIndex = _wrapIndex(safeIndex, 1, matchLen)
        userHighlighted = true
        if !open { open = true }
      }
    }
    moveUp() {
      if matchLen > 0 {
        highlightIndex = _wrapIndex(safeIndex, -1, matchLen)
        userHighlighted = true
        if !open { open = true }
      }
    }
    // Enter handling. We commit an option when the user has (a) actively
    // highlighted it with the arrow keys, (b) typed a query that EXACTLY
    // matches an option's label, or (c) typed a query that narrowed the list
    // to a SINGLE option. Pressing Enter on an empty / partial field where
    // option 0 just happens to sit at the default highlight position must NOT
    // silently pick it — in freeText mode we keep the typed value and just
    // close the dropdown; in strict mode we close without committing a wrong
    // selection.
    selectHighlighted() {
      if open && userHighlighted && matchLen > 0 && safeIndex < matchLen {
        pickOption(filteredOptions[safeIndex])
        return
      }
      let q = query.trim().toLowerCase()
      let exactHit = q != "" ? (safeOptions |> find(o => o.label.toLowerCase() == q)) : null
      if exactHit != null {
        pickOption(exactHit)
        return
      }
      // Sole surviving match — standard combobox behaviour, and not the
      // ambiguity the default-highlight guard exists for: the user's own
      // typing is what singled this option out, so Enter commits it rather
      // than forcing a reach for the mouse. STRICT MODE ONLY: freeText does
      // no internal filtering (the caller owns `options`), so one option
      // there is a suggestion, not a match, and must never overwrite the
      // typed value.
      if !freeText && open && typing && q != "" && matchLen == 1 {
        pickOption(filteredOptions[0])
        return
      }
      // No user-chosen highlight, no exact match, no sole match: don't snap to
      // the default option. freeText keeps the typed value; both modes close.
      //
      // It is still a COMMIT, though — the user pressed Enter, which is how a
      // person says they are done. Nothing is picked; the text stands. This is
      // the signal a wrapper normalizes on ("930" -> "09:30"), and it is why
      // commit cannot live in closeDropdown(): escapeKey() routes through there
      // and Escape CANCELS. Same keystroke count, opposite meanings.
      emit("commit", inputValue)
      closeDropdown()
    }
    closeDropdown() {
      open = false
      typing = false
      highlightIndex = 0
      userHighlighted = false
    }
    // escapeKey — close the suggestion list AND say so.
    //
    // The registry's Escape contract is "cancel it exactly when you consumed
    // it". This component had the under-capturing half of that wrong: it
    // closed the list on Escape but never called preventDefault, so a dialog
    // or drawer around it also closed. One keystroke, two levels destroyed.
    //
    // The cancel has to be written by hand here. The compiler's automatic
    // preventDefault only applies to a `match event.key` that is a top-level
    // STATEMENT of the handler (ast-to-ir.ts checks Array.isArray on the
    // handler action); this handler's action is a bare `match` expression, so
    // no key gets one. That is deliberate and worth preserving — wrapping the
    // match in a block would silently start cancelling Enter too, and Enter
    // with nothing highlighted must stay available to submit the surrounding
    // form.
    escapeKey(event) {
      if !open {
        return
      }
      event.preventDefault()
      // Consumed, as in Popover: without it a Modal around the field closes on
      // the same press.
      event.stopPropagation()
      closeDropdown()
    }
    // Tab-away while typing. Strict mode previously left the typed text
    // VISIBLE while the bound value silently kept its old selection — the
    // field lied (forms then submitted the stale value). Tab is handled in
    // key-down (it fires before blur, so this can't race the dropdown's
    // click-to-pick the way an on-blur handler would). Note: NOT
    // preventDefault'd — focus still moves to the next field.
    handleTabAway() {
      if !typing { return }
      if freeText {
        // Tabbing out of a typed field finishes it, exactly as Enter does.
        // (The strict branch below commits through pickOption when the text
        // resolves to an option, and otherwise reverts — nothing to commit.)
        emit("commit", inputValue)
        closeDropdown()
        tabCommitted = true
      } else {
        let q = query.trim().toLowerCase()
        let exactHit = safeOptions |> find(o => o.label.toLowerCase() == q)
        if exactHit != null {
          pickOption(exactHit)
          tabCommitted = true
        } else {
          closeDropdown()
        }
      }
    }
    // The field lost focus, so whatever is in it is what the user meant.
    //
    // `change` fires per keystroke in freeText mode and says nothing about when
    // the typing STOPPED, so a wrapper that normalizes or validates a finished
    // value had nowhere to do it: TextInput emits `blur` and this component
    // swallowed it.
    //
    // It deliberately does NOT close the panel. Blur fires before a row's
    // click (mousedown -> blur -> click), so closing here would tear the panel
    // down mid-pick and the click would land on nothing. Dismissal stays with
    // the host's outside-click helper, which is where it already lived.
    //
    // Skipped once after a Tab that already committed — see `tabCommitted`.
    handleBlur() {
      hasFocus = false
      if tabCommitted {
        tabCommitted = false
        return
      }
      emit("commit", inputValue)
    }
  }

  block {
    layout: vertical, gap: spacing.1
    data-testid: testIdAttr
    opacity: match disabled { true -> 0.5, _ -> 1 }

    // Input row — listens for arrow / Enter / Escape via key-down
    // bubbling up from the wrapped textInput primitive. Also the anchor the
    // floating panel positions against (its immediate next sibling).
    block {
      layout: horizontal, gap: spacing.1, align: center
      on key-down(event): match event.key {
        "ArrowDown" -> moveDown(),
        "ArrowUp"   -> moveUp(),
        "Enter"     -> selectHighlighted(),
        "Escape"    -> escapeKey(event),
        "Tab"       -> handleTabAway(),
        _ -> {}
      }

      // `autocomplete: "no-autofill"` keeps the browser's own saved-entry list
      // from opening over ours (Vector I-9986: Chrome drew saved names and
      // companies on top of New Trip's "Who is flying" list). The field has
      // no name or id, so Chrome's per-field history never applies; what it
      // shows is address autofill, which ignores "off" on a field it reads as
      // a name or company. A token Chrome does not recognize turns that popup
      // off, which is why this is not "off".
      block {
        grow: true
        TextInput(value: inputValue, placeholder: placeholder, error: error, errorMessage: errorMessage, disabled: disabled, ariaLabel: ariaLabel, trailingIcon: caretIcon, trailingButton: clearIcon, trailingButtonLabel: "Clear", touch: touch, autocomplete: "no-autofill") {
          on change(v): handleInput(v)
          on trailingClick: clearFromField()
          on focus: handleFocus()
          on blur: handleBlur()
        }
      }

      // Inline "Clear" pill — only visible when something's selected and
      // the field isn't being edited (and the caller allows it, `clearable`).
      // Tapping it clears the selection. On a phone with `touch` the X inside
      // the field (touchClear) stands in for it.
      //
      // A `button`, not a `block` (bwoody77/cf#209): as a div it painted as a
      // pill but was not a control, so keyboard users could not rely on
      // reaching it and it announced as a group, not as a button named
      // "Clear". Native, it is in the tab order, keeps the user agent's focus
      // ring, and Enter / Space activate it (the compiler writes
      // type="button", so it never submits a host's form). Every style the
      // pill sets is explicit, so the compiler's button reset changes nothing
      // a person sees.
      //
      // Enter and Space stop HERE. The row above handles key-down for the
      // input, and its Enter arm is selectHighlighted(), which emits `commit`
      // (or picks the highlighted option): without the stop, Enter on Clear
      // said "commit the old value" and then "change to ''" in one keystroke.
      // A bare `match` with no preventDefault, so the browser still turns the
      // key into the click below.
      button {
        visibility: pillShown
        padding-y: spacing.1
        padding-x: spacing.2
        border-radius: radius.sm
        background: token.select-bg
        border: borders.default
        cursor: "pointer"
        on key-down(event): match event.key {
          "Enter" -> event.stopPropagation(),
          " "     -> event.stopPropagation(),
          _ -> {}
        }
        on click: clearSelection()
        on hover { background: semantic.surface-raised }
        text("Clear") { style: type.label-sm-strong, color: semantic.text-secondary }
      }

      // The dropdown caret used to be a third block here, outside the field.
      // It now rides on the TextInput as `trailingIcon: caretIcon` (see the
      // caretIcon computed) so it paints inside the field's border, which is
      // where Select has always drawn it.
    }

    // Floating suggestion panel — anchored to the input row above, rendered
    // position:fixed by positionDropdown so it floats over the page instead of
    // pushing siblings down, and escapes overflow:hidden|auto ancestors. Holds
    // both the options list and the empty-state hint.
    block {
      visibility: showPanel
      anchor: 'bottom'
      z-index: 200
      role: "listbox"
      data-autocomplete-popup: "true"
      background: token.select-bg
      border: token.input-borderWidth + " solid " + semantic.border
      border-radius: token.select-radius
      max-height: 240px
      overflow: auto
      shadow: "0 8px 16px rgba(0,0,0,0.08), 0 2px 4px rgba(0,0,0,0.04)"
      layout: vertical

      // Options list
      block {
        visibility: matchLen > 0
        layout: vertical

        each filteredOptions as opt, idx {
          block {
            padding: spacing.2
            cursor: "pointer"
            background: match idx == safeIndex {
              true -> token.select-optionHover,
              _ -> "transparent"
            }
            scroll-to: idx == safeIndex
            // role="option" is the compiler's; which row is current is ours.
            aria-selected: idx == safeIndex
            on click: pickOption(opt)
            on hover { background: token.select-optionHover }
            text(opt.label) {
              style: idx == safeIndex ? type.body-md-strong : type.body-md
              color: idx == safeIndex ? semantic.interactive : semantic.text-primary
            }
            // The optional second line (Vector I-7134): what tells two options
            // of one label apart, such as two people of one name. It stays
            // gray on the highlighted row; only the label takes the highlight.
            // Hidden (display:none) when absent, so a one-line option keeps
            // its height. In a block of its own, as Select's `sub`: a text is
            // an inline span, and a bare one ran on after the label on the
            // same line (0.13.0) instead of under it.
            block {
              visibility: opt.detail != null && opt.detail != ''
              text(opt.detail != null ? opt.detail : '') {
                style: type.label-sm
                color: semantic.text-tertiary
              }
            }
          }
        }
      }

      // Empty-state hint while typing
      block {
        visibility: showEmptyHint
        padding: spacing.2
        text("No matches for {query}") {
          visibility: emptyText == ""
          style: type.body-md
          color: semantic.text-tertiary
        }
        text(emptyText) {
          visibility: emptyText != ""
          style: type.body-md
          color: semantic.text-tertiary
        }
      }
    }
  }
}
