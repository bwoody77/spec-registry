fn wrapIndex(index: number, delta: number, len: number) -> number {
  if len <= 0 { return 0 }
  return ((index + delta) % len + len) % len
}

// ── Disabled options (0.19.1, Vector bwoody77/vector#5923) ──────────────────
//
// An option may carry `disabled: true`: it is drawn dimmed and announced
// aria-disabled, a click on it does nothing, the arrows step over it, and
// Enter or Space on it picks nothing. Before 0.19.1 only type-ahead read the
// flag, so a click or arrows-plus-Enter picked a value the form meant to
// refuse.
//
// The row `delta` (1 or -1) away from `from` that is not disabled, wrapping
// past either end, as the arrows move. A list with no enabled row leaves the
// highlight where it is.
fn selectStepEnabledIndex(options: list, from: number, delta: number) -> number {
  let n = length(options)
  if n <= 0 { return 0 }
  let i = from
  for k in range(0, n) {
    i = wrapIndex(i, delta, n)
    if options[i] == null || options[i].disabled != true { return i }
  }
  return from
}

// ── Type-ahead (Vector I-6156) ──────────────────────────────────────────────
//
// A focused Select answers typed letters the way a native <select> does:
// "c" goes to the first option whose label starts with C, "ca" typed quickly
// to the first starting with "ca", and the letters are forgotten after a
// second without typing (the `typeAheadReset` delay). Case is ignored.
//
// Pressing the SAME letter again walks the options that start with it, so
// "c", "c", "c" visits each C in turn, as a native select does: when the
// current option already starts with the letter, the next one after it is
// taken (wrapping); otherwise the first one from the top.
//
// A disabled option (`disabled: true`) is never landed on, and neither is a
// pinned one: a pinned row is an action ("Add aircraft type…"), and a typed
// letter must not fire it from a closed field.
//
// -1 means nothing matches, and the caller changes nothing.
fn selTypeAheadHit(o: map, q: string) -> boolean {
  if o == null || o.disabled == true || o.pinned == true || o.label == null { return false }
  return startsWith(toLowerCase(o.label), q)
}

fn selectTypeAheadIndex(options: list, buffer: string, current: number) -> number {
  let n = length(options)
  if n == 0 || buffer == "" { return -1 }
  let q = toLowerCase(buffer)
  let one = charAt(q, 0)
  let repeated = true
  for i in range(1, length(q)) {
    if charAt(q, i) != one { repeated = false }
  }
  if repeated && current >= 0 && current < n && selTypeAheadHit(options[current], one) {
    for k in range(1, n) {
      let j = (current + k) % n
      if selTypeAheadHit(options[j], one) { return j }
    }
    return current
  }
  let want = repeated ? one : q
  for i in range(0, n) {
    if selTypeAheadHit(options[i], want) { return i }
  }
  return -1
}

// `ariaLabel` is normally supplied by the compiler, not by hand: a control
// rendered under its own `text('ROLE')` gets that label synthesized in as this
// prop (ast-to-ir inferAccessibleNames). Pass it explicitly only when the
// visible label is somewhere the compiler can't see, or when the control needs
// a longer name than the one on screen.
//
// `testId` puts `data-testid` on the root element, for an end-to-end test to
// find this one field by (Vector #24). Empty, the default, emits no attribute.
//
// `fontSize` (Vector #4934): the selected text and the option rows at a fixed
// size ('13px'), for an app whose type scale is FIXED (Vector's shop phone
// app: a 16px squawk picker sat beside 13px rows), as Button, Badge and
// TextInput take it (#4819). '' (the default) draws body-md exactly as
// before. A size keeps body-md's weight and line height and replaces only its
// size; on iOS the closed field lowers to `.system(size:)`, which Dynamic
// Type leaves alone (the open Menu is the system's and keeps its own font).
// Each text is two arms of a `match` (see textArm), not one bound
// `font-size:`, because a `font-size:` bound to '' clears the level's size.
//
// `truncate` (Vector I-10349): the closed field's value stays on one line
// and a value longer than the field ends in "…", as Button's `truncate`
// does. Off (the default), nothing below emits a style and a long value wraps
// to as many lines as it needs, growing the field, as it always has. On a
// form whose fields line up in rows (a long base name such as "KFDK · Cedar
// Ridge Aviation, Frederick Municipal" made its row taller than the others),
// turn it on; the open list still shows each option whole. Web only: the iOS
// emitter emits nothing for a bound overflow, as Button's note says.
//
// `touch` (Vector #7405): below 768px the closed field is drawn at least 44px
// tall, a finger-high target on a phone form (see `touchTall`). From 768px up,
// and for every caller that leaves it off, the field draws exactly as before.
// Button's `touch` adds an invisible tap box; a field grows instead, so the
// box the finger aims at is the box it sees.
component Select(options: array = [], value: string = "", highlight: string = "", placeholder: text = "Select...", searchable: boolean = false, disabled: boolean = false, readonly: boolean = false, label: text = "", clearable: boolean = false, clearLabel: text = "Clear selection", error: boolean = false, errorMessage: text = "", ariaLabel: text = "", autoFocus: boolean = false, size: string = "md", appearance: string = "field", testId: string = "", fontSize: string = "", valueColor: string = "", touch: boolean = false, truncate: boolean = false) {
  // `touch`'s threshold: the same 768px Button's `touch` turns off at. One
  // MediaQueryList is shared by every component asking it (breakpoints.ts).
  @viewport { md: 768px }

  @state {
    open: false
    query: ""
    highlightIndex: 0
    focused: false
    // The error line's id, which the trigger's aria-describedby names. Minted
    // per mount: a literal would repeat on every Select on the page.
    msgId: uniqueId('spec-field-msg')
    // The words the error line says, through followError() (TextInput's
    // "Saying it again", Vector #987).
    errWords: error == true ? errorMessage : ''
    // True for 100ms after the line went empty.
    errHeld: false
    // The letters typed so far on the focused trigger (type-ahead, see
    // selectTypeAheadIndex). Emptied a second after the last one.
    typeBuf: ""
  }

  @computed {
    // null removes the attribute; "" would set data-testid="".
    testIdAttr: testId != "" ? testId : null
    // `fontSize`'s arm. It never changes at a call site, so one arm mounts.
    textArm: fontSize != "" ? "fixed" : "level"
    // `truncate`. '' sets no style, so a caller that leaves it off renders
    // exactly what it did before the prop. On: the value's box may shrink
    // below its text (a flex item with overflow hidden will), and the text
    // stays on one line and clips with an ellipsis. Only the trigger's inner
    // box and the text clip: the root holds the open list, which a clip there
    // would cut off.
    valueClip: truncate ? "hidden" : ""
    valueEllipsis: truncate ? "ellipsis" : ""
    valueWrap: truncate ? "nowrap" : ""

    // ── The error, said as well as painted (Vector #989) ─────────────────────
    //
    // TextInput's pattern (Vector #874, #987), and its comments say why. The
    // line used to be gated by `visibility: error == true`, which is
    // display:none: a live region that enters the accessibility tree together
    // with its words is never announced, and the trigger said neither that it
    // was invalid nor what was wrong. Now the line is always here, holds the
    // words while `error` is on, and is out of the flow while it is empty, so
    // a Select with no error takes exactly the room it took before.
    errText: error == true ? errorMessage : ''
    errShown: errWords != ''
    errPosition: errShown ? 'static' : 'absolute'
    errStandIn: errHeld ? errText : ''
    errStandInShown: errStandIn != ''
    // null, not "false" or "": bindAttr removes the attribute, so a Select
    // with no error carries neither.
    invalidAttr: error == true ? 'true' : null
    readonlyAttr: readonly == true ? 'true' : null
    describedBy: errShown ? msgId : null

    // ── size: "md" (default, unchanged) | "sm" ───────────────────────────────
    //
    // BOTH of these move together or neither does anything, which is the whole
    // reason they are named here instead of written inline at their two sites.
    // Per the padding invariant documented on the trigger below, the outer box
    // carries min-height and no padding while an inner box carries the padding
    // and the text. The rendered height is therefore
    // max(min-height, padding×2 + line) + 2×border, where `line` is the
    // app's body-md line box, not a constant. At a 20px line "md"'s outer 40
    // beats the inner 8+20+8=36 and the control measures 42; at Vector's 23.6
    // line under a global border-box the inner 39.6 + 2 border wins: 41.6.
    //
    // Drop min-height alone and the inner 36 becomes the floor: the control
    // goes 42 → 38 and looks untouched. Drop the padding alone and the outer 40
    // still wins: nothing moves at all. An earlier attempt at this prop changed
    // one of them, measured no change, and was reverted as a no-op.
    //
    // "sm" takes NO vertical padding (Vector I-5080), the same answer
    // TextInput's "sm" gives: the 30 floor sets the height and the text line
    // is centered inside it. It used to be 4px all round on the reasoning
    // "4+20+4=28 under a 30 floor", but the line is the app's body-md line,
    // not 20: Vector's is 23.6 (15.75px type), so the inner box was 31.6, beat
    // the floor, and a small Select stood 33.6 beside a 30px small TextInput.
    // With no vertical padding the floor wins for any line up to 30, so "sm"
    // measures exactly what a small TextInput measures in the same app: 30 +
    // 2×border in a content-box app (32), 30 where `box-sizing: border-box`
    // is global (Vector). Horizontal padding stays 4px, or the text moves.
    //
    // ⚠ THE UNITS ARE LOAD-BEARING, and this prop shipped without them.
    //
    // A size property written as a LITERAL in markup is resolved by the
    // compiler and emitted with its unit; bound to a `@computed` the raw value
    // is emitted. This line used to read `min-height: 40px` in the markup below
    // and worked. Hoisting it into a computed NUMBER emitted `min-height: 40`,
    // which is not a length — so the browser dropped the declaration, the floor
    // stopped applying, and every Select in every consuming app went 42 → 38
    // and "sm" 32 → 30.
    //
    // That is the third face of the same no-op this comment already warned
    // about twice: not "changed one of the two" but "changed both, and one of
    // them stopped being valid CSS on the way". `select-trigger-padding.test.ts`
    // asserts the emitted value is `40px` and has been RED on main since — a
    // guard doing its job into a room with nobody in it.
    //
    // `touch` below 768px: a 44px floor on the same outer box, and the inner
    // box's vertical padding dropped, as "sm" drops it, so the floor sets the
    // height and the text and caret center in it (the inner box stretches to
    // the row and centers its line). 44 is the whole field under a global
    // `box-sizing: border-box` (Vector) and 44 + 2×border in a content-box
    // app: at least 44 either way. Horizontal padding stays the size's, so
    // the text does not move sideways.
    touchTall: touch && !md && appearance == "field"
    triggerMinHeight: touchTall ? '44px' : (size == "sm" ? '30px' : '40px')
    triggerPad: appearance == "plain" ? '0px' : (size == "sm" ? '0px 4px' : (touchTall ? '0px ' + spacing.2 : spacing.2))

    // ── appearance: "field" (default) | "inline" (0.12.0) | "plain" (0.17.0) ─
    // Typed `string` since 0.12.2: a keyword, not copy, so `spec i18n extract`
    // leaves a call site's "inline" out of its catalogs (Vector #1807).
    //
    // "inline" is the trailing value of a settings row, the shape iOS
    // Settings draws for a menu picker: no box, the picked value in the
    // interactive color at the row's end, an up-down caret beside it. The
    // row around it carries the label; the Select fills what is left of it,
    // so its open list is as wide as that space. On iOS it is the same Menu
    // Picker with a plain label (Vector #1293). An error still draws the
    // destructive border, since an inline field has no other place to say it.
    //
    // "plain" (0.17.0) is a value written on a printed form (Vector I-5148,
    // the training record sheet): no box, the picked value at the START of
    // its cell in the text color, a small down caret after it, and no
    // padding, so the value lines up with the printed words above and below
    // it. The focus ring still shows where the keyboard is. A blank reads as
    // the placeholder, in the tertiary color; the form around it draws the
    // blank's own fill.
    isInline: appearance == "inline"
    isPlain: appearance == "plain"
    isBoxless: isInline || isPlain
    triggerBorder: error == true
      ? token.input-borderWidth + " solid " + semantic.destructive
      : (isBoxless ? "none" : (focused ? token.input-borderWidth + " solid " + token.input-focusBorder : token.input-borderWidth + " solid " + token.select-border))
    // `readonly` (spec#456): the value stays readable at full strength on the
    // gray read-only fill TextInput draws (token.input-readonlyBg), and the
    // list never opens. `disabled` still dims the whole control.
    triggerBg: isBoxless ? "transparent" : (readonly ? token.input-readonlyBg : token.select-bg)
    triggerHoverBg: disabled || readonly || isBoxless ? triggerBg : semantic.surface-raised
    triggerJustify: isInline ? "end" : (isPlain ? "start" : "between")
    triggerGap: isInline ? spacing.1 : (isPlain ? '4px' : '0px')
    // `valueColor` (0.17.0): the picked value, and its caret, in a color the
    // caller names, for a Select drawn on a surface that is not the theme's
    // (a paper form stays ink on white in a dark theme). '' (the default)
    // keeps each appearance's own color.
    caretColor: valueColor != "" ? valueColor : (isInline ? semantic.interactive : semantic.text-tertiary)

    safeOptions: options != null ? options : []
    // An option may carry `pinned: true` (0.13.0): the search never filters it
    // out, and it keeps its place in the list. For a trailing action row ("Add
    // a new issue type…", Vector #2657): a search that matches nothing is when
    // the user most needs it, and it stays last after whatever did match. It is
    // an ordinary row otherwise, so the arrows and Enter reach it.
    filteredOptions: searchable && query != "" ? safeOptions.filter(o => o.pinned == true || o.label.toLowerCase().includes(query.toLowerCase())) : safeOptions
    selectedOption: safeOptions.find(o => o.value == value)
    displayText: selectedOption != null ? selectedOption.label : placeholder
    displayColor: selectedOption != null ? (valueColor != "" ? valueColor : (isInline ? semantic.interactive : semantic.text-primary)) : semantic.text-tertiary
    hasOptions: filteredOptions.length > 0
    // Option groups. An option may carry `group: string`; a non-interactive
    // header row renders above the FIRST option of each contiguous run of the
    // same group (each row's `_gFirst` flag marks it — callers pass options already
    // ordered by group). This list is 1:1 with filteredOptions — same length,
    // same order — so highlightIndex, scroll-to and selectHighlighted never
    // learn that headers exist. Group-less options mark no firsts and render
    // no headers, keeping every existing caller untouched.
    // A pinned option is an action, not one more choice (0.18.0, Vector
    // #5349): its label reads in the link color, and a hairline sets the
    // first of a pinned run apart from the choices above it ("Custom
    // check…", "Add aircraft type…"). `_pTop` / `_pRadius` carry the row's
    // border and corners; a list with no pinned rows gets none and the
    // ordinary corners, exactly as before.
    pinnedRule: borders.default
    pinnedRadius: "0px 0px " + radius.sm + " " + radius.sm
    groupedOptions: filteredOptions |> map((o, i) => {
      _opt: o,
      _gFirst: o.group != null && o.group != '' && (i == 0 || filteredOptions[i - 1].group != o.group),
      _pinned: o.pinned == true,
      _pTop: o.pinned == true && (i == 0 || filteredOptions[i - 1].pinned != true) ? pinnedRule : "none",
      _pRadius: o.pinned == true && (i == 0 || filteredOptions[i - 1].pinned != true) ? pinnedRadius : radius.sm
    })
    // Index of the currently-selected option (0 when none) so opening the
    // dropdown highlights it — the `scroll-to: idx == highlightIndex` binding
    // below then scrolls the selected value into view instead of the top.
    selectedIndex: selectedOption != null ? safeOptions.findIndex(o => o.value == value) : 0
    // Where the list OPENS, which is not always where the selection is.
    //
    // `highlight` is for the two cases a selection cannot express: a field with
    // NO value that still knows roughly where the user is headed, and a value
    // that is not one of the options at all. Both are the same downstream
    // control — a half-hour time list, which opens on 12:00 AM when empty, and
    // whose 11:12 is in no half-hour grid. Naming a row to open on costs the
    // caller one prop and leaves every other caller exactly as it was.
    //
    // It outranks the selection deliberately: a caller that passes both is
    // saying "I know what is selected, open here anyway".
    highlightOption: highlight != "" ? safeOptions.find(o => o.value == highlight) : null
    openIndex: highlightOption != null
                 ? safeOptions.findIndex(o => o.value == highlight)
                 : selectedIndex
  }

  @watch {
    // Both props: a watch on one reads its sibling's old value when the
    // caller changes both.
    error: { followError() }
    errorMessage: { followError() }
  }

  @actions {
    // Words that arrive within 100ms of the line going empty wait out those
    // 100ms, so the empty line reaches the page before the same words come
    // back and a second failure is heard (TextInput's followError).
    followError() {
      let words = error == true ? errorMessage : ''
      if words == '' {
        if errWords != '' {
          errWords = ''
          errHeld = true
          delay("errRefill", 100) {
            errHeld = false
            errWords = error == true ? errorMessage : ''
          }
        }
        return
      }
      if !errHeld {
        errWords = words
      }
    }
    toggleOpen() {
      if disabled == false && readonly == false {
        open = open == false
        query = ""
        highlightIndex = openIndex
      }
    }
    openDropdown() {
      if disabled == false && readonly == false && open == false {
        open = true
        query = ""
        highlightIndex = openIndex
      }
    }
    closeDropdown() {
      open = false
      query = ""
    }
    selectOption(val) {
      emit("change", val)
      open = false
      query = ""
    }
    setQuery(v) {
      query = v
      highlightIndex = 0
    }
    // Steps over a disabled option (selectStepEnabledIndex).
    moveHighlight(delta) {
      if filteredOptions.length > 0 {
        highlightIndex = selectStepEnabledIndex(filteredOptions, highlightIndex, delta)
      }
    }
    // The one door a row is picked through, by click or by Enter / Space:
    // a disabled row picks nothing, and the list stays open on it.
    selectAt(i) {
      if i >= 0 && i < filteredOptions.length && filteredOptions[i].disabled != true {
        selectOption(filteredOptions[i].value)
      }
    }
    // Closed: the match becomes the value, as on a native select. Open: the
    // match is highlighted, and Enter picks it.
    typeAhead(ch) {
      typeBuf = typeBuf + ch
      delay("typeAheadReset", 1000) {
        typeBuf = ""
      }
      let current = open ? highlightIndex : (selectedOption != null ? selectedIndex : -1)
      let i = selectTypeAheadIndex(filteredOptions, typeBuf, current)
      if i >= 0 {
        if open {
          highlightIndex = i
        } else {
          if filteredOptions[i].value != value {
            emit("change", filteredOptions[i].value)
          }
        }
      }
    }
    selectHighlighted() {
      selectAt(highlightIndex)
    }
  }

  block {
    layout: vertical, gap: spacing.1
    data-testid: testIdAttr

    // Label
    block {
      visibility: label != ""
      text(label) { style: type.label-sm-strong, color: semantic.text-secondary }
    }

    // Trigger button
    //
    // THE PADDING INVARIANT — the same one DataGrid documents for column
    // widths. Spec blocks are content-box and Spec has no `box-sizing`, so
    // padding declared BESIDE `min-height` is added to it rather than absorbed:
    // this trigger asked for 40px and rendered 58 (40 + 2×spacing.2 + 2×border)
    // in every app that used it. So the height-bearing box carries no padding;
    // an inner block holds the padding and the content.
    block {
      layout: horizontal
      min-height: triggerMinHeight
      background: triggerBg
      border: triggerBorder
      shadow: match focused {
        true -> "0 0 0 3px " + token.input-focusRing,
        _ -> "none"
      }
      border-radius: token.select-radius
      cursor: disabled ? "not-allowed" : (readonly ? "default" : "pointer")
      opacity: disabled ? 0.5 : 1
      transition: transition.focus
      tabindex: "0"
      role: "combobox"
      // autoFocus — opt-in, so every existing caller is untouched. A caller
      // that reveals a Select (a disclosure, an inline editor) otherwise has
      // no way to move focus into it: a raw element can be driven with
      // `focus:`, but a component is a black box unless it offers the door.
      // Leaving focus behind means the user tabs forward blind to find the
      // control the disclosure exists to expose.
      focus: autoFocus
      // Was the bare literal "Select", which announced every select in every
      // app as "Select" and, worse, OVERRODE the visible label sitting beside
      // it. Prefer the name the compiler inferred from that visible label,
      // then this component's own rendered `label`, and only fall back to the
      // generic word when there is genuinely nothing to say.
      aria-label: ariaLabel != "" ? ariaLabel : (label != "" ? label : "Select")
      aria-invalid: invalidAttr
      aria-readonly: readonlyAttr
      aria-describedby: describedBy
      on hover { background: triggerHoverBg }
      on click: toggleOpen()
      on focus: { focused = true }
      on blur: { focused = false }
      // ESCAPE IS HANDLED OUTSIDE THE `match`, ON PURPOSE.
      //
      // `on key-down` + `match event.key` makes the compiler auto-add
      // preventDefault() for EVERY matched key (ast-to-ir.ts's
      // preventDefaultKeys, which spares only Tab). With "Escape" as an arm,
      // this trigger cancelled Escape whether or not there was a dropdown to
      // close — and closeDropdown() is a no-op when it is already closed.
      //
      // That made the Select a black hole for Escape: an ancestor that closes
      // on Escape (a drawer, a dialog, an inline editor strip) could not tell
      // "the Select consumed it" from "the Select ignored it", because
      // defaultPrevented was true either way. Consumers were left choosing
      // between a dropdown that cannot be dismissed and a container that
      // cannot be. The contract is now the honest one: cancel Escape when we
      // actually closed something, otherwise let it through untouched.
      //
      // Keep it OUT of the match. Adding an "Escape" arm back — even one
      // guarded by `open` — restores the unconditional preventDefault,
      // because the compiler reads the arm LIST, not the arm bodies.
      on key-down(event): {
        if event.key == 'Escape' {
          if open {
            event.preventDefault()
            // Consumed, as in Popover: a Modal around the Select listens on
            // document and does not read defaultPrevented, so one press closed
            // the list AND the dialog.
            event.stopPropagation()
            closeDropdown()
          }
          return
        }
        // Read-only: no key opens the list or changes the value (type-ahead
        // on a closed Select picks a value). Tab still moves on: nothing here
        // cancels it.
        if readonly { return }
        // Type-ahead: one printable character, with no Ctrl, Cmd or Alt
        // (a shortcut is not a letter). Space joins a search already under
        // way ("cessna 1"); on its own it still opens or picks, below. Kept
        // out of the match for the same reason as Escape: an arm per letter
        // is impossible, and the `_` arm must stay a no-op.
        if event.key.length == 1 && !event.ctrlKey && !event.metaKey && !event.altKey && (event.key != ' ' || typeBuf != '') {
          event.preventDefault()
          typeAhead(event.key)
          return
        }
        match event.key {
          "ArrowDown" -> open ? moveHighlight(1) : openDropdown(),
          "ArrowUp" -> open ? moveHighlight(-1) : openDropdown(),
          "Enter" -> open ? selectHighlighted() : toggleOpen(),
          " " -> open ? selectHighlighted() : toggleOpen(),
          "Tab" -> closeDropdown(),
          _ -> {}
        }
      }

      block {
        grow: true
        layout: horizontal, justify: triggerJustify, align: center, gap: triggerGap
        padding: triggerPad
        overflow: valueClip
        match textArm {
          "fixed" -> {
            text(displayText) {
              style: type.body-md
              font-size: fontSize
              color: displayColor
              overflow: valueClip
              text-overflow: valueEllipsis
              white-space: valueWrap
            }
          },
          _ -> {
            text(displayText) {
              style: type.body-md
              color: displayColor
              overflow: valueClip
              text-overflow: valueEllipsis
              white-space: valueWrap
            }
          }
        }
        // Caret. An Icon, not the "\u25BE" text glyph it used to be: that glyph
        // is font-dependent (it renders at a different weight and baseline
        // across platforms) and it left the registry disagreeing with itself,
        // since column-chooser and Vector's hand-rolled dropdown triggers all
        // draw `chevron-down`. Every combobox in the registry now uses this
        // exact mark at this exact size.
        // Two literal names, not one computed: an app's icon subset is
        // collected from the names written at Icon calls, so a computed name
        // drew an empty box (Vector #1293).
        block {
          visibility: !isBoxless
          layout: horizontal
          Icon(name: 'chevron-down', size: 16, color: caretColor)
        }
        // "plain": a small caret, so it reads as a mark beside the value, not
        // as a control's handle.
        block {
          visibility: isPlain
          layout: horizontal
          Icon(name: 'chevron-down', size: 12, color: caretColor)
        }
        block {
          visibility: isInline
          layout: horizontal
          Icon(name: 'chevrons-up-down', size: 16, color: caretColor)
        }
      }
    }

    // Dropdown panel — fixed-position below the trigger via anchor:'bottom'.
    // positionDropdown sets position:fixed with viewport-relative coords, so
    // the panel escapes any overflow:hidden|auto ancestor (data grids,
    // scrollable cards, modal bodies that scroll). The previous
    // overlay(anchor:"parent") rendered this panel position:absolute and
    // flex-centered over the ~40px trigger, so a clipping ancestor cut off its
    // top half — see MultiSelect, which uses this same pattern.
    // popup.js dispatches Escape to the combobox trigger on outside click; the
    // sibling backdrop below catches the remaining clicks.
      block {
        visibility: open
        anchor: 'bottom'
        padding: spacing.1
        max-height: 240px
        overflow: auto
        background: token.select-bg
        border: token.input-borderWidth + " solid " + semantic.border
        border-radius: token.select-radius
        shadow: "0 4px 16px rgba(0,0,0,.08), 0 2px 4px rgba(0,0,0,.04)"
        layout: vertical
        role: "listbox"
        z-index: 200

        // Search input
        block {
          visibility: searchable
          padding: spacing.2
          border-bottom: borders.default
          TextInput(placeholder: "Search...", ariaLabel: "Search", value: query) {
            on change(v): setQuery(v)
          }
        }

        // Clear row — shown when `clearable` is set and the field has a
        // non-empty value. Clicking it emits change("") so the caller can
        // reset the field. Lives inside the dropdown so the trigger button's
        // layout doesn't shift when a value is picked. Bottom border acts
        // as the divider between Clear and the options list.
        block {
          visibility: clearable && value != ""
          padding: spacing.2
          border-radius: radius.sm
          border-bottom: borders.default
          cursor: "pointer"
          on hover { background: token.select-optionHover }
          on click: selectOption("")

          block {
            layout: horizontal, gap: spacing.1, align: center
            text("✕") { style: type.body-md, color: semantic.text-tertiary }
            text(clearLabel) { style: type.body-md, color: semantic.text-tertiary }
          }
        }

        // Thin divider after the Clear row — bottom border on the Clear
        // block itself instead of a sibling div, since the Spec parser
        // doesn't accept margin-top/-bottom shortcuts (only `margin:`).

        // Options list
        block {
          visibility: hasOptions
          layout: vertical

          each groupedOptions as g, idx {
            // Group header — present in every iteration, shown only on the
            // first option of a run (`visibility:` compiles to display:none,
            // so hidden headers cost nothing visible). The explicit `role:`
            // opts this row out of markListboxOptions' automatic
            // `role="option"` stamp — the developer took responsibility.
            block {
              visibility: g._gFirst
              role: "presentation"
              padding: spacing.2
              cursor: "default"
              text(g._gFirst ? g._opt.group : "") {
                style: type.label-sm-strong
                color: semantic.text-tertiary
                letter-spacing: '0.06em'
              }
            }
            block {
              padding: spacing.2
              border-radius: g._pRadius
              border-top: g._pTop
              // A disabled option (0.19.1) is dimmed and offers no pointer,
              // as MultiSelect's row.
              cursor: g._opt.disabled == true ? "default" : "pointer"
              opacity: g._opt.disabled == true ? 0.5 : 1
              background: match idx == highlightIndex {
                true -> token.select-optionHover,
                _ -> match g._opt.value == value {
                  true -> token.select-optionSelected,
                  _ -> "transparent"
                }
              }
              scroll-to: idx == highlightIndex
              // `role="option"` is stamped by the compiler (every listbox row
              // is an option — ast-to-ir markListboxOptions). Selection is NOT
              // inferable: only this component knows which row is current, so
              // it says so here.
              aria-selected: g._opt.value == value
              aria-disabled: g._opt.disabled == true
              on hover { background: g._opt.disabled == true ? "transparent" : token.select-optionHover }
              on click: selectAt(idx)

              match textArm {
                "fixed" -> {
                  text(g._opt.label) {
                    style: type.body-md
                    font-size: fontSize
                    color: g._pinned ? semantic.interactive-text : (g._opt.value == value ? semantic.interactive : semantic.text-primary)
                  }
                },
                _ -> {
                  text(g._opt.label) {
                    style: type.body-md
                    color: g._pinned ? semantic.interactive-text : (g._opt.value == value ? semantic.interactive : semantic.text-primary)
                  }
                }
              }
              // An option may carry `sub: string` (0.12.0): a second line
              // under its label, as an iOS menu item's subtitle.
              block {
                visibility: g._opt.sub != null && g._opt.sub != ''
                text(g._opt.sub != null ? g._opt.sub : '') {
                  style: type.caption
                  color: semantic.text-tertiary
                }
              }
            }
          }
        }

        // Empty state
        block {
          visibility: hasOptions == false
          padding: spacing.3
          layout: horizontal, justify: center
          text("No options") { style: type.body-md, color: semantic.text-tertiary }
        }
      }

      // Outside-click backdrop — a fixed-position fullscreen sibling sitting
      // BELOW the panel in z-order (190 < 200) so the panel still wins clicks.
      // Placed AFTER the panel so the panel's `anchor: 'bottom'` resolves to
      // the trigger (its previous sibling), not the backdrop. Without this a
      // previously opened dropdown stays open and the next click on the same
      // trigger just toggles it closed (the "two clicks to reopen" bug).
      block {
        visibility: open
        position: 'fixed'
        top: 0px
        left: 0px
        right: 0px
        bottom: 0px
        z-index: 190
        on click: closeDropdown()
      }

    // Error message — a live region that is always here (see errText above).
    // role alert (assertive), as TextInput and Vector's kit ErrorLine.
    block {
      id: msgId
      role: 'alert'
      aria-live: 'assertive'
      position: errPosition
      text(errWords) {
        style: type.caption
        color: semantic.destructive
      }
    }

    // The same words while the line above waits out its empty moment,
    // painted in its place and aria-hidden (TextInput's stand-in).
    block {
      visibility: errStandInShown
      aria-hidden: 'true'
      text(errStandIn) {
        style: type.caption
        color: semantic.destructive
      }
    }
  }
}
