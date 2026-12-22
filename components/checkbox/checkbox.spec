// Checkbox — custom visual checkbox with event forwarding
//
// Renders a <button role="checkbox"> carrying aria-checked, so assistive tech
// announces both the control AND its state. Before aria-* state attributes
// existed this was a plain <button> whose accessible name was just the label:
// a screen-reader user was told "Share as house preset, button" with no way to
// know whether it was ticked. Hand-rolled copies in apps had started adding
// role="checkbox" themselves precisely because this component lacked it.
//
// `size` exists so dense contexts (filter bars, compact panels) can adopt this
// component without their label text growing. Vector had ~50 hand-rolled
// checkboxes, nearly all of them a body-sm label beside a 15-16px box; forcing
// them all up to body-md on adoption would have reflowed real layouts. Default
// stays "md" so existing call sites are untouched.
//
// `ariaLabel` is for the case this component had no answer for at all: a
// checkbox with NO visible label. In a dense grid the row already says what the
// box selects, so repeating "Annual inspection" beside every tick is noise —
// and callers wrote `label: ""`, which left a role="checkbox" with an EMPTY
// ACCESSIBLE NAME. Vector's shop worklist shipped eight of those per expanded
// card, every one announcing as an unnamed checkbox, while passing an
// `ariaLabel` the compiler warned about and dropped on the floor.
//
// Same shape and same default as Button's: empty means the accessible name is
// the visible label, so every existing caller is byte-identical.
component Checkbox(
  label: text,
  checked: boolean = false,
  disabled: boolean = false,
  size: string = "md",
  ariaLabel: text = "",
  // `data-testid` on the root element, for an end-to-end test to find this
  // one control by (Vector #24). Empty, the default, emits no attribute, so
  // every caller that never passed one renders exactly as before.
  testId: string = "",
  // `touch` (0.8.0, Vector #7463): Button's `touch`. The checkbox and its
  // label take taps in a box at least 44px tall and wide, centered on them,
  // while they draw and lay out exactly as before. On the web the box applies
  // below 768px; on Android it applies at every width, at least 44dp each way
  // (spec#541), and on iOS at every width, at least 44pt each way (spec#547).
  // On the web a transparent,
  // aria-hidden child carries it; at 768px and up, on the web, the child is the
  // control's own box. Off by default: turn it on where there is room, about 12px above
  // and below (and at the sides of one with no label), since the box takes
  // taps off whatever sits closer.
  touch: boolean = false,
  // `mixed` (0.9.0, Vector #7864): some but not all of what this box stands
  // for is ticked, as on a list's "every row" tick. The box is filled like a
  // ticked one with a dash in place of the check, `aria-checked` is "mixed",
  // and a click emits change(true). It wins over `checked`.
  mixed: boolean = false
) {
  // `touch`'s threshold on the web, the 768px Button's turns off at; Android's
  // tap box does not read it.
  @viewport { md: 768px }

  @computed {
    isSm:      size == "sm"
    boxSize:   isSm ? 16px : 18px
    iconSize:  isSm ? "12px" : "14px"
    dashWidth: isSm ? 8px : 10px
    filled:    checked == true || mixed == true
    ariaState: mixed == true ? "mixed" : checked
    labelType: isSm ? type.body-sm : type.body-md
    rowGap:    isSm ? 8px : 10px

    // Resolved to one string rather than emitted conditionally. `aria-label=""`
    // is not "no override" — the accname spec tells browsers to ignore an empty
    // one and fall back to content — so the two forms reach the same outcome
    // and one of them is two code paths. A caller with neither still gets the
    // empty name it gets today; naming it is the caller's job, and this is the
    // prop that finally lets them.
    accessibleName: ariaLabel != "" ? ariaLabel : label
    // null removes the attribute; "" would set data-testid="".
    testIdAttr: testId != "" ? testId : null
    // `touch`: the tap box is placed against the button. '' sets no style.
    touchPosition: touch ? "relative" : ""
    touchMin: md ? "0px" : "44px"
  }
  button {
    disabled: disabled
    border: "none"
    background: "transparent"
    padding: 0
    position: touchPosition
    role: "checkbox"
    aria-label: accessibleName
    aria-checked: ariaState
    aria-disabled: disabled
    data-testid: testIdAttr
    layout: horizontal, gap: rowGap, align: center
    opacity: match disabled {
      true -> 0.5,
      _ -> 1
    }
    cursor: match disabled {
      true -> "default",
      _ -> "pointer"
    }

    on click: emit("change", mixed == true || checked == false)

    // Single box — always present, style changes based on checked
    block {
      width: boxSize
      // A flex item shrinks by default, and an empty box's min-content is 0,
      // so beside a label long enough to wrap the row squeezed the box a few
      // pixels narrower than its height: an oval, not a square (Vector
      // I-3850). Spec has no flex-shrink; a min-width equal to the width is
      // the same guarantee, and only the label gives way.
      min-width: boxSize
      height: boxSize
      border-radius: token.checkbox-radius
      // checkbox-border is a COLOUR; compose it into a full shorthand, the way
      // date-picker and multi-select already do with input-border.
      //
      // The bare form also worked: for a runtime token lookup the compiler
      // wraps border values in a guard that turns a space-less value into
      // "1px solid " + value. But that guard is only emitted on the runtime
      // path — with no @theme in the program the token resolves statically to
      // a bare "#d1d5db", which CSS reads as colour-only and renders NO border
      // at all. Being explicit does not depend on which path a consumer hits.
      border: match filled { true -> "none", _ -> "1px solid " + token.checkbox-border }
      background: match filled { true -> token.checkbox-checkedBg, _ -> "transparent" }
      layout: horizontal, align: center, justify: center

      // Check icon only visible when checked
      block {
        visibility: checked == true && mixed != true
        Icon(name: "check", size: iconSize, color: "#ffffff")
      }
      // The dash of `mixed`
      block {
        visibility: mixed == true
        width: dashWidth
        height: 2px
        border-radius: 1px
        background: "#ffffff"
        data-checkbox-dash: "1"
      }
    }

    // `text-align: start` is load-bearing, and its absence was invisible for
    // the life of this component.
    //
    // The root is a <button>, and the UA stylesheet gives every button
    // `text-align: center`. That inherits down into this label. While the
    // button shrink-wraps its two children the box hugs the glyphs, so there
    // is no room to center in and nothing looks wrong — which is why ~44 call
    // sites shipped without noticing.
    //
    // It appears the moment the label box is WIDER than the text: a checkbox
    // stretched by a `layout: vertical` parent, or — the common one — a label
    // long enough to WRAP. Measured in Vector at 390px on a two-line label:
    // line 1 inset 30px on both sides of a 257px box, line 2 ("closeout")
    // 60px wide with 98px on each side, dead center under the first. A form
    // control whose text drifts to the middle reads as a rendering fault.
    //
    // The property cannot go on the `button` itself — Spec rejects it there —
    // and only logical values are accepted, so `left` is an error. Vector's
    // ToggleRow carries the identical two lines for the identical reason.
    text(label) {
      style: labelType
      color: semantic.text-secondary
      text-align: start
    }

    // `touch`'s tap box (see the prop), out of the flow: the row lays out as
    // before.
    block {
      visibility: touch
      position: absolute
      top: 50%
      left: 50%
      width: 100%
      height: 100%
      min-width: touchMin
      min-height: touchMin
      transform: "translate(-50%, -50%)"
      aria-hidden: "true"
      data-touch-target: "1"
    }
  }
}
