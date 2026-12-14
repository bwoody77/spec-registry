@extern { focusNextField } from "@spec/components/field-next.js"
// Input — form text input with label, prefix/suffix, leading icon, trailing icon, segmented unit, error state, focus ring
component TextInput(
  type: string = "text",
  // On-screen-keyboard hint for touch devices: "decimal" (number pad with a
  // decimal separator), "numeric" (digits only), "tel", "email", "search",
  // "url", "none". Empty means "say nothing" and the browser picks.
  //
  // This is the RIGHT prop for a numeric field, and `type: "number"` is the
  // wrong one. A number input's value getter returns "" for an intermediate
  // keystroke like "1." (HTML's own sanitization), so a field two-way-bound
  // to a string signal loses the character while it is being typed — the
  // whole reason several consumers deliberately kept a plain text input and
  // ate the alphanumeric keyboard. `inputMode` leaves `type` (and the value)
  // untouched and only changes which keyboard the phone raises.
  inputMode: string = "",
  // Textarea height, in rows. Was hardcoded at 4 with no way to ask for
  // more, so a paragraph field could not grow into the pane it was given.
  // Defaulted to 4, so every existing consumer renders exactly as before.
  rows: number = 4,
  // Character cap for the input or textarea; 0 means no limit, so every
  // consumer that never passed one renders exactly as before. A call site
  // that passed `maxLength` before this existed had it dropped without a
  // word (Vector #2228: outside-endorsement Notes took any length while the
  // server cut the saved text at 2000).
  maxLength: number = 0,
  // The browser's fill hint: "off", "one-time-code" (a PIN), "new-password",
  // "current-password", "email", … Empty means "say nothing", so every
  // consumer that never passed one renders exactly as before. A field could
  // not say it before this existed (Vector #2741: a pilot-record comment box
  // sat before a closed PIN step's password inputs, Chrome read it as the
  // username, and filled the editor's saved login email into it).
  autocomplete: string = "",
  // The keyboard's action key (bwoody77/discgolf#116). "next" asks for Next,
  // and Next moves the cursor to the following text box in reading order,
  // past buttons and chips, with the keyboard kept up: a list of boxes typed
  // one after another (ParFlight's feet for each hole). The web sets
  // `enterkeyhint` and moves on Enter (field-next.ts); Android raises
  // ImeAction.Next; iOS adds Next beside Done in the bar over the keyboard,
  // and labels a text keyboard's return key Next. Give the last box of the
  // run "done", so its key is Done and closes the keyboard: left off, Android
  // shows Go there (this component always listens for keys) and the keyboard
  // stays up (bwoody77/discgolf#130); iOS shows Done alone in the bar over
  // any field that did not ask for Next. "" (the default) says nothing, so
  // every field that never asked is exactly as before. A one-line field only:
  // a textarea's Enter is a new line.
  enterKeyHint: string = "",
  label: text = "",
  placeholder: text = "",
  value: string = "",
  disabled: boolean = false,
  readonly: boolean = false,
  // Which adornments hold copy (Vector #2514). `suffix` ("ft", "pts") and
  // `unit` ("gal", "months") are words, so they are `text`: a literal a call
  // site passes lands in that caller's catalog and reads in Spanish there.
  // `prefix` stays `string` because every caller passes a symbol ("$", "≥",
  // "≤") that reads the same in every language; a word belongs in `suffix`.
  // A unit that comes from data (a shop's own servicing unit) is passed
  // through as given, as any expression is.
  prefix: string = "",
  suffix: text = "",
  icon: string = "",
  // Trailing adornment icon, rendered INSIDE the field's border at its right
  // edge. Exists for combobox wrappers (Autocomplete, Vector's UserPicker)
  // that need Select's caret to sit inside the control rather than floating
  // beside it — the only trailing affordances before this were `suffix`
  // (text) and `unit` (a bordered segment), neither of which can carry a
  // glyph. Purely decorative and aria-hidden: the input container is a
  // <label>, so a click anywhere on the icon focuses the input and the
  // wrapper's own `on focus` handler opens its dropdown. Do NOT give it a
  // click handler — that would double-fire against the label delegation.
  trailingIcon: string = "",
  // An opt-in trailing BUTTON inside the box at its right edge (spec#549):
  // the icon to draw, with `trailingButtonLabel` its accessible name, and
  // `on trailingClick` when it is pressed. Unlike `trailingIcon` it is a real
  // `<button type="button">`: in the tab order, Enter and Space press it, and
  // they stop there, so they never reach a key handler around the field. A
  // mouse-down on it keeps the cursor where it was, so pressing it from a
  // focused field does not blur the field first. With `touch` below 768px it
  // takes taps over a 44px square and the box drops its right padding, so
  // the square sits against the border; otherwise it is a 24px square in the
  // padding. Autocomplete draws its phone Clear with it. '' (the default)
  // draws nothing, so every existing field renders as before.
  trailingButton: string = "",
  trailingButtonLabel: text = "",
  unit: text = "",
  // "default" | "warning" | "danger" | "highlight" | "accent". `highlight` is a
  // blue ring; `accent` is the ring with the interactive-bg-strong fill inside
  // it, for a value that is the user's own among values the screen worked out
  // (Vector #7422: the customer's requested leg time among the derived ones).
  tone: string = "default",
  error: boolean = false,
  errorMessage: text = "",
  // Normally supplied by the compiler from the visible label rendered
  // beside the field (ast-to-ir inferAccessibleNames), not by hand.
  ariaLabel: text = "",
  // "md" (default, unchanged) | "sm". Mirrors Select's prop of the same name,
  // and lands on the same measured height, so the two sit level in a toolbar
  // or a property grid — which is the gap that motivated this. Select took a
  // `size` in the toolbar-density work and TextInput did not, so every dense
  // surface that used both got a 32px control beside a 38px one, and a
  // fixed-height row holding a TextInput sheared open the moment it was
  // focused.
  //
  // "lg" (0.11.0) is the field read at arm's length: a 56px control with 24px
  // bold digits, for a phone app a mechanic types a tire pressure into while
  // standing at the plane. The size goes on the INPUT itself: the compiler
  // seeds every text control with the body-md size (so it never renders in
  // the UA's 13.33px), and an author font-size on the control wins while it
  // has a value and falls back to that seed when it is '' (compiler,
  // block-font-size.test.ts) — which is what keeps sm and md as they were.
  size: string = "md",
  // `fontSize` (Vector #4819): the input's text, and so its placeholder, at a
  // fixed size ('13px'), for an app whose type scale is FIXED (Vector's shop
  // phone app: a 16px search box sat in a card of 13px text). '' (the
  // default) leaves the size's own text: the body-md seed, or lg's 24px. It
  // wins over `size` for the text only; the box keeps the size's padding and
  // floor. On a text control an empty font-size falls back to the seed, so
  // this needs no `match`. NOTE iPhone Safari zooms the page when a field
  // under 16px takes focus; the iOS and Android apps do not.
  fontSize: string = "",
  // The typed text's alignment and face (Vector bwoody77/vector#6247): a
  // column of hours lines up with `align: "end"` and `fontFamily: "mono"`.
  // `align` takes text-align's logical words (start, center, end); '', the
  // default, sets nothing, so the field keeps the UA's start. `fontFamily`
  // takes "mono" (or "body", "heading", a font stack); '' keeps the
  // inherited face. Both defaults render every existing field as before.
  align: string = "",
  fontFamily: string = "",
  // `data-testid` on the root element, for an end-to-end test to find this
  // one field by (Vector #24). Empty, the default, emits no attribute, so
  // every caller that never passed one renders exactly as before.
  testId: string = "",
  // The error line's TYPE LEVEL (avento-apps#295): `type.body-sm` for a form
  // whose other text is larger than a caption. '' (the default) is the caption
  // level, so every existing field draws as before.
  errorLevel: string = "",
  // Below 768px the closed field is drawn at least 44px tall, a finger-high
  // target on a phone form (Vector #7405, see `touchTall`). From 768px up, and
  // for every caller that leaves it off, nothing changes. The field grows,
  // unlike Button's invisible tap box. A textarea and "lg" ignore it.
  touch: boolean = false,
  // autoFocus (spec#517): the field takes the cursor, and on a phone the
  // keyboard, when it mounts: a one-field sheet opens ready to type instead
  // of waiting for a tap. Opt-in, as Select's is, so every existing caller is
  // untouched. It also marks the root `data-autofocus`, so a web dialog aims
  // here even when this is not its first field (`focus:` on a component call
  // does not reach the input inside).
  autoFocus: boolean = false
) {
  // `touch`'s threshold: the same 768px Button's `touch` turns off at. One
  // MediaQueryList is shared by every component asking it (breakpoints.ts).
  @viewport { md: 768px }

  @state {
    focused: false
    // The error line's id, which the box's aria-describedby names. Minted
    // per mount: a literal would repeat on every TextInput on the page, and
    // each field would be described by whichever line came first.
    msgId: uniqueId('spec-field-msg')
    // The words the error line says. The props reach it through
    // followError(), not directly: see "Saying it again" below.
    errWords: error == true ? errorMessage : ''
    // True for 100ms after the line went empty: the page may not have drawn
    // the empty line yet, so words arriving now wait until it has.
    errHeld: false
  }

  @computed {
    // The level by name: `type` here is this component's own prop, so
    // `type.caption` would read that and give the line no size.
    errorStyle: errorLevel != '' ? errorLevel : 'caption'
    // The input carried NO accessible name at all: a bare <input> whose only
    // label was a sibling text node the browser never associates with it.
    // Prefer the compiler-inferred name, then this component's own rendered
    // `label`, then the placeholder as a last resort.
    // null, never "" — bindAttr REMOVES the attribute on null, whereas an
    // empty aria-label is a real (empty) name and hides whatever the
    // browser would otherwise have used. Falls through to the placeholder
    // only because a weak name beats none.
    inputAriaLabel: ariaLabel != "" ? ariaLabel : (label != "" ? label : (placeholder != "" ? placeholder : null))

    // null, not "", for the reason spelled out directly above: bindAttr
    // removes an attribute whose value is null, and `inputmode=""` is not a
    // valid keyboard token — it would land on all ~577 call sites that never
    // asked for one.
    inputModeAttr: inputMode != "" ? inputMode : null

    // null, not 0, for the same reason: `maxlength="0"` refuses every
    // character. iOS reads a bound null as no cap too (specMaxLength).
    maxLengthAttr: maxLength > 0 ? maxLength : null

    // null, not "": `autocomplete=""` is an invalid token, not the absence
    // of one. The one-line input only: the textArea primitive takes no
    // `autocomplete`, and Chrome never reads a textarea as a username.
    autocompleteAttr: autocomplete != "" ? autocomplete : null
    // null, not "": the attribute is absent unless asked for.
    enterKeyHintAttr: enterKeyHint != "" ? enterKeyHint : null
    testIdAttr: testId != "" ? testId : null
    autoFocusAttr: autoFocus ? "true" : null

    // ── The error, said as well as painted (Vector #874) ─────────────────────
    //
    // The line used to be a block gated by `visibility: error == true`, which
    // compiles to display:none. A live region that enters the accessibility
    // tree together with its words is never announced, and the box carried no
    // aria-invalid and no aria-describedby, so every field error was red to the
    // eye and silent to a screen reader.
    //
    // Now the line is never hidden. It holds the message while `error` is on
    // and '' otherwise, and while it is empty it is out of the flow, so a field
    // with no error takes exactly the room it took before (the root's `gap`
    // does not apply to an absolute child).
    //
    // ── Saying it again (Vector #987) ────────────────────────────────────────
    //
    // A live region speaks when its text CHANGES, so the same message set
    // twice is heard once. The caller's half is to empty the message (or turn
    // `error` off) as each attempt starts and then refill it. This half makes
    // that round trip reach the page: a check that fails without a request
    // clears and refills in ONE action, and Spec writes the DOM once per
    // frame, so the line went from the words to the same words and a screen
    // reader heard nothing. The line therefore shows `errWords`, not
    // `errText`: words that arrive within 100ms of the line going empty wait
    // out those 100ms with the line empty (Vector's kit ErrorLine does the
    // same, #1003). Meanwhile `errStandIn` paints them where the line stands,
    // aria-hidden, so the field neither blinks nor moves. A first message, or
    // a different one, shows at once, and a clear empties the field at once.
    errText: error == true ? errorMessage : ''
    errShown: errWords != ''
    errPosition: errShown ? 'static' : 'absolute'
    errStandIn: errHeld ? errText : ''
    errStandInShown: errStandIn != ''
    // null, not "false", for the reason given above: bindAttr removes the
    // attribute, and the ~577 fields with no error stay exactly as they were.
    invalidAttr: error == true ? 'true' : null
    // Only while there are words to read: a box described by an empty node
    // reads nothing, and a red box with no message (a caller that only paints)
    // has nothing to add after its name.
    describedBy: errShown ? msgId : null

    // ── size: "md" (default, unchanged) | "sm" ───────────────────────────────
    //
    // Both of these move together or neither does anything — the same
    // invariant Select's own size prop documents, and the same trap: an
    // earlier attempt at Select's prop changed one, measured no change, and
    // was reverted as a no-op.
    //
    // ⚠ A SPEC BLOCK IS CONTENT-BOX, so `min-height` is a floor on the CONTENT
    // and the padding is added on top of it — it does not floor the whole
    // control the way a border-box reading suggests. Rendered height is:
    //
    //     max(min-height, content) + padding×2 + border×2
    //
    // The first version of this prop read it the other way round and shipped
    // `padding: 4px` beside `min-height: 30px`, which measured 40 in a browser:
    // 30 + 8 + 2. The property grid it was written for holds a 32px row, so the
    // row still sheared open by 8px on click — the prop moved both declarations,
    // both were emitted, and the control was still the wrong height. Measured,
    // not calculated; the arithmetic here had been wrong twice.
    //
    //   md: content 25.6 (the input's own line box) + 16 + 2, floor auto → unchanged
    //   sm: floor 30 + 0 + 2                                             → 32
    //
    // "sm" therefore takes NO vertical padding at all and lets the floor set the
    // height. That is what makes it a fixed 32 rather than a number that drifts
    // with the font: an icon, a prefix or a unit segment has a taller line box
    // than a bare input, so without the floor the same `size: "sm"` would
    // measure differently depending on which adornments a call site passes.
    // Horizontal padding is kept, or the text sits on the border.
    //
    // md's floor is `auto`, the CSS initial value, and NOT `0px`. `0px` is a
    // real declaration that overrides the flex `min-height: auto` behaviour, so
    // it would change what an existing caller renders — which is the one thing
    // a new prop with a default must not do.
    //
    // ⚠ THE UNIT IS LOAD-BEARING, and it is why these are strings.
    //
    // A size property written as a LITERAL in markup (`min-height: 30px`) is
    // resolved by the compiler and emitted with its unit. A size property bound
    // to a COMPUTED gets the raw value: a computed number 30 emits
    // `min-height: 30`, which is not a length, so the browser drops the whole
    // declaration and the floor silently does nothing. Measured, all four
    // forms, on this component:
    //
    //     min-height: 30px            -> "30px"   ✓
    //     min-height: <computed 30>   -> "30"     ✗ dropped
    //     min-height: <computed '30px'> -> "30px" ✓
    //     min-height: size == "sm" ? 30 : 40  -> "30"  ✗ dropped
    //
    // Select's `size` shipped with the number form and its floor therefore
    // never applied. That is how this was found: matching Select's height
    // meant measuring Select, and Select was not the height it claimed.
    // Corrected on the same branch, so the two agree again.
    //   lg: floor 54 + 0 + 2                                             → 56
    //
    // `touch` below 768px (Vector #7405): a 44px floor with no vertical
    // padding, so the floor sets the height and the row centers the input and
    // its adornments in it. 44 is the whole field under a global border-box
    // (Vector), 44 + 2×border in a content-box app. md's own measure (25.6 +
    // 16 + 2) is 43.6, under a finger. "lg" is taller already and keeps its
    // own, and so does a textarea; horizontal padding stays the size's, so
    // the text does not move.
    touchTall: touch && !md && size != "lg" && type != "textarea"
    // `trailingButton` (spec#549). On a touch phone field the box drops its
    // right padding so the 44px square ends at the border, and the square
    // reaches 1px into the border above and below (the negative margins), so
    // it adds no height to a 44px field under a global border-box either. It
    // also takes back 8px of the row's gap: the icon already sits 14px inside
    // its square, so the typed text gets that room.
    hasTrailingButton: trailingButton != ""
    touchButton: touchTall && hasTrailingButton
    trailingButtonSize: touchButton ? '44px' : '24px'
    trailingButtonMargin: touchButton ? '-1px 0px -1px -8px' : '0px'
    trailingButtonName: trailingButtonLabel != "" ? trailingButtonLabel : null
    boxPad: size == "sm" ? '0 8px' : (size == "lg" ? '0 14px' : (touchButton ? '0px 0px 0px ' + spacing.2 : (touchTall ? '0px ' + spacing.2 : spacing.2)))
    boxMinHeight: touchTall ? '44px' : (size == "sm" ? '30px' : (size == "lg" ? '54px' : 'auto'))
    // The INPUT's own text. A text control is seeded with the body-md size by
    // the compiler; an author font-size on it wins while it has a value and
    // falls back to the seed when it is '' (block-font-size.test.ts), so md
    // and sm render exactly as before. The weight has no seed: '' clears it
    // to the UA's normal, which is what the other sizes already render.
    inputFontSize: fontSize != "" ? fontSize : (size == "lg" ? '24px' : '')
    inputFontWeight: size == "lg" ? 700 : ''
    // `fontFamily` (Vector bwoody77/vector#6247). Every form tag is given
    // font-family: inherit, so the default must SAY "inherit": a bound ''
    // would clear that inline value and draw the UA's own face. "mono" is a
    // keyword a bound font-family reads as the mono stack.
    inputFontFamily: fontFamily != "" ? fontFamily : "inherit"
  }

  @watch {
    // Both props, not `errText`: a watch on one prop reads its sibling's old
    // value when the caller changes both, so each runs the same follow.
    //
    // Immediate (`!:`, 0.12.2, Vector #1351). The line FOLLOWS these props; it
    // latches nothing, and the @state seed already shows an error set at
    // mount, so running followError() at construction is a no-op (words equal
    // the seed, or both are ''). A plain watch has Modal's `open` shape, which
    // a `visibility:` gate constructs already true and which then never sees
    // its edge; written this way, the field says the same at construction as
    // on every change, and a gated TextInput(error: true) is plainly safe.
    error!: { followError() }
    errorMessage!: { followError() }
  }

  @actions {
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
    // The caller's keydown first, as before; then, for a field that asked for
    // Next, a plain Enter moves to the next text box (field-next.ts).
    handleKeyDown(e) {
      emit("keydown", e)
      if enterKeyHint == "next" {
        focusNextField(e)
      }
    }
    handleFocus() {
      focused = true
      emit("focus")
    }
    handleBlur() {
      focused = false
      emit("blur")
    }
    // The trailing button's mouse-down: no focus move, so a focused field is
    // not blurred (and a host's blur handler not run) by pressing it.
    keepFocus(event) { event.preventDefault() }
  }

  // The label sits spacing.1 (4px) above the box, the same as Select and
  // DatePicker, so labels line up across a form mixing them (Vector #4295).
  // No label: the label row is display:none, so the gap never applies. A
  // shown error line sits the same 4px under the box, as Select's does.
  block {
    layout: vertical, gap: spacing.1
    data-testid: testIdAttr
    data-autofocus: autoFocusAttr
    opacity: match disabled { true -> 0.5, _ -> 1 }

    // Label: label-sm-strong, the level every field control's label draws at
    // (Select, DatePicker, FormField …), so a form mixing them reads as one (Vector #4292)
    block {
      visibility: label != ""
      text(label) {
        style: type.label-sm-strong
        color: semantic.text-secondary
      }
    }

    // Input container — label delegates clicks to the input inside
    label {
      layout: horizontal, align: center, gap: 8px
      padding: boxPad
      min-height: boxMinHeight
      border-radius: token.input-radius
      // `error` outranks `tone` here for the same reason it does on the border
      // below, and it has to be said in BOTH places or the precedence is only
      // half true: a field that is a setup gap AND a failed validation would
      // otherwise paint a red border over an amber fill — two states at once,
      // which is exactly the mixed signal the two-state split exists to avoid.
      background: match error {
        true -> semantic.destructive-bg,
        _ -> match tone {
          "warning" -> semantic.warning-bg,
          "danger"  -> semantic.destructive-bg,
          "accent"  -> semantic.interactive-bg-strong,
          // Read-only draws gray (spec#456), below error and tone so a
          // read-only field in either state still says so.
          _ -> match readonly {
            true -> token.input-readonlyBg,
            _ -> token.input-bg
          }
        }
      }
      border: match error {
        true -> token.input-borderWidth + " solid " + semantic.destructive,
        _ -> match tone {
          "warning"   -> token.input-borderWidth + " solid " + semantic.warning,
          "danger"    -> token.input-borderWidth + " solid " + semantic.destructive,
          "highlight" -> token.input-borderWidth + " solid " + semantic.interactive,
          "accent"    -> token.input-borderWidth + " solid " + semantic.interactive,
          _ -> match focused {
            true  -> token.input-borderWidth + " solid " + token.input-focusBorder,
            _     -> token.input-borderWidth + " solid " + token.input-border
          }
        }
      }
      shadow: match focused {
        true -> "0 0 0 3px " + token.input-focusRing,
        _ -> token.input-shadow
      }
      transition: transition.focus
      cursor: match disabled { true -> "not-allowed", _ -> "text" }

      // Leading icon
      block {
        visibility: icon != ""
        layout: horizontal, align: center
        Icon(name: icon, size: 16, color: semantic.text-tertiary)
      }

      // Prefix
      block {
        visibility: prefix != ""
        text(prefix) {
          style: type.body-md
          color: semantic.text-tertiary
        }
      }

      // The text box: an <input>, or a <textarea> for type "textarea" — ONE of
      // them. These were two sibling blocks gated by `visibility:`, which hides
      // without unmounting, so every field carried a display:none twin with
      // the same aria-label: `getByRole('textbox', { includeHidden: true })`
      // counted two boxes per field (Vector #796, a close-out Tach field read
      // as 4 for 2 layouts). `type` is fixed per call site, so a `match` mounts
      // one arm, and the arm never taken costs a comment node.
      //
      // The subject is the BOOLEAN, not `type`: a reveal toggle flips "password"
      // and "text" at runtime, and matching on `type` would put those in
      // different arms and remount the field — losing focus mid-keystroke. The
      // active arm's host is `display: contents`, so the `grow` block below is
      // still the flex item of the row.
      match type == "textarea" {
        true -> {
          block {
            grow: true
            textArea(value) {
              placeholder: placeholder
              aria-label: inputAriaLabel
              aria-invalid: invalidAttr
              aria-describedby: describedBy
              inputMode: inputModeAttr
              maxLength: maxLengthAttr
              disabled: disabled
              readonly: readonly
              rows: rows
              focus: autoFocus
              border: "none"
              background: "transparent"
              width: 100%
              font-size: fontSize
              on input: emit("change", value)
              on focus: handleFocus()
              on blur: handleBlur()
              on key-down(e): emit("keydown", e)
            }
          }
        },
        _ -> {
          block {
            grow: true
            textInput(value) {
              placeholder: placeholder
              aria-label: inputAriaLabel
              aria-invalid: invalidAttr
              aria-describedby: describedBy
              type: type
              inputMode: inputModeAttr
              maxLength: maxLengthAttr
              autocomplete: autocompleteAttr
              focus: autoFocus
              enterKeyHint: enterKeyHintAttr
              disabled: disabled
              readonly: readonly
              border: "none"
              background: "transparent"
              width: 100%
              font-size: inputFontSize
              font-weight: inputFontWeight
              font-family: inputFontFamily
              text-align: align
              on input: emit("change", value)
              on focus: handleFocus()
              on blur: handleBlur()
              on key-down(e): handleKeyDown(e)
            }
          }
        }
      }

      // Suffix (inline)
      block {
        visibility: suffix != ""
        text(suffix) {
          style: type.body-md
          color: semantic.text-tertiary
        }
      }

      // Trailing icon (e.g. a combobox caret). Sits before `unit` because the
      // unit segment draws its own left divider and reads as the field's right
      // edge — a caret outside it would look like it belonged to the unit box.
      // The two are never used together in practice.
      // No aria-hidden here: mountIcon already sets aria-hidden="true" and
      // focusable="false" on the <svg> whenever the Icon has no `label`, so an
      // unlabelled icon is out of the a11y tree on its own. Setting it here as
      // well would also collide with `visibility:` on this same element —
      // bindVisibility clears an aria-hidden it believes it owns, and the
      // runtime marker that would protect an authored one is not in the spec
      // build Vector currently pins.
      block {
        visibility: trailingIcon != ""
        layout: horizontal, align: center
        Icon(name: trailingIcon, size: 16, color: semantic.text-tertiary)
      }

      // Trailing button (spec#549, see the prop). After the trailing icon, so
      // a field with both reads icon, then button, then the unit segment.
      // Enter and Space stop here: a bare `match` with no preventDefault, so
      // the browser still turns the key into the click below.
      // Mounted only when asked for (a `match`, as the text box above), so a
      // field without one holds no hidden <button> a page could count.
      match hasTrailingButton {
        true -> {
          button {
            aria-label: trailingButtonName
            layout: horizontal, align: center, justify: center
            width: trailingButtonSize
            min-width: trailingButtonSize
            height: trailingButtonSize
            margin: trailingButtonMargin
            padding: 0px
            border: "none"
            border-radius: radius.sm
            background: "transparent"
            cursor: "pointer"
            on mousedown(event): keepFocus(event)
            on key-down(event): match event.key {
              "Enter" -> event.stopPropagation(),
              " "     -> event.stopPropagation(),
              _ -> {}
            }
            on click: emit("trailingClick")
            Icon(name: trailingButton, size: 16, color: semantic.text-tertiary)
          }
        },
        _ -> {}
      }

      // Segmented unit (e.g. "qts", "gal") — right-aligned box with a full-height divider
      block {
        visibility: unit != ""
        layout: horizontal, align: center, justify: center
        padding-x: spacing.2
        border-left: match focused {
          true -> "1px solid " + token.input-focusBorder,
          _ -> "1px solid " + token.input-border
        }
        text(unit) {
          style: type.body-sm-strong
          color: semantic.text-tertiary
        }
      }
    }

    // Error message — a live region that is always here (see errText above).
    // role alert (assertive), as Vector's kit ErrorLine: the field the user
    // just tried to submit was refused, and they need that before they move on.
    // The words are painted as they always were.
    block {
      id: msgId
      role: 'alert'
      aria-live: 'assertive'
      position: errPosition
      text(errWords) {
        style: errorStyle
        color: semantic.destructive
      }
    }

    // The same words while the line above waits out its empty moment (see
    // "Saying it again"), painted in the line's place so the field neither
    // blinks nor moves. aria-hidden and outside the region: the line is what
    // speaks, once the wait is over. Empty and display:none otherwise, so a
    // field holds no hidden copy of its message.
    block {
      visibility: errStandInShown
      aria-hidden: 'true'
      text(errStandIn) {
        style: errorStyle
        color: semantic.destructive
      }
    }
  }
}
