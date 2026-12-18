// SegmentedControl — a small set of mutually exclusive choices, shown all at
// once, where a Select would hide all but one.
//
// Promoted from Vector, which had the ITEM (`ViewToggleButton`) as a component
// and hand-rolled the GROUP — the padded, bordered, rounded track — at every
// call site: schedule's Day/Week/Month, schedule's Normal/Compact, squawks'
// Board/Matrix, fleet's Table/Timeline. Four copies of the same eight lines,
// already drifting in radius and min-width. The group is the part worth owning.
//
// WHEN TO USE THIS RATHER THAN A SELECT: two to five options, all worth seeing,
// where the choice reframes what is on screen rather than filling in a value. A
// Select is right when the list is long, or when the options are data. This is
// right when they are VIEWS.
//
// AND RATHER THAN A TOGGLE: a Toggle is on/off, and it only reads clearly when
// its label states the ON condition. Two NAMED alternatives — "Hide" versus
// "Ghost", "Board" versus "Matrix" — are not on/off, and forcing them into a
// switch makes the reader work out which end is which every time.
//
// ACCESSIBILITY, which is the part Vector's version deferred. Its own comment
// said "active state is visual only (no aria-pressed yet; add when we have a
// use case that needs it)" — so a screen-reader user heard four buttons and
// could not tell which was in effect. The track is a `role="radiogroup"` with
// an accessible name and each segment a `role="radio"` carrying `aria-checked`:
// exactly one option is in effect, which is a radio group, not N toggles.
// aria-pressed (the first version's choice) announced "toggle button,
// pressed" on each, a statement about N independent switches (Vector
// I-10117, docs/claude/toggle-or-radio.md there).
//
// KEYBOARD, the radio group's half of the contract (ARIA practices, radio
// group): the group is ONE tab stop, the checked segment (the first when none
// is), and the arrow keys move the choice, Right/Down forward and Left/Up
// back, wrapping at the ends; Home and End jump to the first and the last.
// Moving selects (automatic activation): a segment switches a view or fills a
// field, which is cheap, unlike Tabs, whose panels each fetch. Focus follows
// the choice. A disabled control is out of the tab order, as its buttons are.
//
// VARIANT: 'raised' (the default) lifts the chosen segment as a surface tab on a
// tinted track. 'solid' fills it with the accent on a surface track, edge to
// edge, for a choice that has to read at a glance or in sunlight (ParFlight,
// discgolf#6).
//
// TOUCH (spec#520): `touch: true` gives each segment Button's tap box below
// 768px, at least 44px tall and as wide as its segment, so a 28px `sm` segment
// on a phone is a finger-high target and draws exactly as before. The raised
// track then stops clipping, or it would cut the box at its edge. Web only, as
// Button's is; turn it on where there is room above and below.
//
// Hover uses opacity rather than `on hover { background: … }`: setting a
// shorthand inside a hover block clobbers the longhand beneath it, which is the
// white-on-white bug chip.spec documents.

// Index of the option carrying `v`, or -1 when none does.
fn _segIndexOf(options: array, v: string) -> number {
  for opt, i in options {
    if opt.value == v { return i }
  }
  return -1
}

// Wrap around both ends, as the radio group pattern specifies.
fn _segWrap(index: number, delta: number, len: number) -> number {
  if len <= 0 { return 0 }
  return ((index + delta) % len + len) % len
}

component SegmentedControl(
  options: array = [],
  value: string = "",
  ariaLabel: text = "",
  disabled: boolean = false,
  size: string = "md",
  variant: string = "raised",
  // A 44px-tall tap box per segment below 768px (see the header).
  touch: boolean = false
) {
  @state {
    // The segment the arrows last moved to. Empty until the keyboard moves
    // into the group, so `focus:` never takes focus on mount (Tabs' contract).
    focusedValue: ''
  }

  @computed {
    // The one tab stop: the checked segment, else the first.
    stopValue: _segIndexOf(options, value) >= 0 ? value : (options.length > 0 ? options[0].value : '')
    solid: variant == "solid"
    trackPad: solid ? 0px : 4px
    // A rounded block clips by default, which would cut a solid segment's focus
    // ring, and a `touch` segment's tap box, at the track's edge. Nothing a
    // raised segment draws reaches past the track's 4px padding, so `touch`
    // leaves it unclipped and it looks the same.
    trackClip: solid || touch ? 'visible' : 'clip'
    trackBg: solid ? semantic.surface : semantic.surface-hover
    // Lengths, not bare numbers: the web drops a padding with no unit.
    padY: size == "sm" ? 4px : 6px
    padX: size == "sm" ? 10px : 14px
  }

  @actions {
    // Reads the raw `focusedValue`, so two presses before the caller has
    // passed the new `value` back still move two segments, not one.
    moveChoice(delta) {
      let n = options.length
      if n > 0 && !disabled {
        let from = _segIndexOf(options, focusedValue != '' ? focusedValue : value)
        let at = from < 0 ? (delta > 0 ? 0 : n - 1) : _segWrap(from, delta, n)
        pickSeg(options[at].value)
      }
    }
    edgeChoice(last) {
      let n = options.length
      if n > 0 && !disabled {
        pickSeg(last ? options[n - 1].value : options[0].value)
      }
    }
    pickSeg(v) {
      focusedValue = v
      emit("change", v)
    }
    // The keys it handles are prevented, so the page does not scroll under
    // them, and a host's own radiogroup keyboard backstop (Vector's
    // radiogroup-keyboard.js, which skips a handled event) stands aside.
    // Every other key, Tab and Space included, is the browser's.
    onTrackKey(event) {
      let k = event.key
      if k == 'ArrowRight' || k == 'ArrowDown' {
        event.preventDefault()
        moveChoice(1)
      }
      if k == 'ArrowLeft' || k == 'ArrowUp' {
        event.preventDefault()
        moveChoice(-1)
      }
      if k == 'Home' || k == 'End' {
        event.preventDefault()
        edgeChoice(k == 'End')
      }
    }
  }

  block {
    role: "radiogroup"
    aria-label: ariaLabel
    // Bound on the track, not each segment: the event bubbles from whichever
    // segment has focus.
    on key-down(event): onTrackKey(event)
    padding: trackPad
    border-radius: 8px
    background: trackBg
    overflow: trackClip
    border: borders.default
    layout: horizontal, gap: 0px

    each options as opt (opt.value) {
      SegmentedControlItem(
        label: opt.label,
        active: opt.value == value,
        tabStop: opt.value == stopValue,
        focused: opt.value == focusedValue,
        disabled: disabled,
        solid: solid,
        size: size,
        padY: padY,
        padX: padX,
        touch: touch
      ) {
        on click: pickSeg(opt.value)
      }
    }
  }
}

// One segment. A real <button>, so the group is reachable and operable from the
// keyboard — a clickable div would put the whole control out of reach.
component SegmentedControlItem(
  label: text,
  active: boolean = false,
  // The group's one tab stop (roving tabindex) and the segment the arrows
  // moved focus to.
  tabStop: boolean = true,
  focused: boolean = false,
  disabled: boolean = false,
  solid: boolean = false,
  size: string = "md",
  padY: string = "6px",
  padX: string = "14px",
  touch: boolean = false
) {
  // Every active-conditional style is hoisted into @computed rather than
  // written as an inline ternary on a prop — inline ternaries on props do not
  // re-evaluate reliably, which Vector's original notes as bug #0d.
  @computed {
    bg:          active ? (solid ? semantic.interactive : semantic.surface) : 'transparent'
    fg:          active ? (solid ? semantic.on-interactive : semantic.text-primary) : (solid ? semantic.text-secondary : semantic.text-tertiary)
    // The solid track has no padding, so the segments are the whole tap target.
    segY:        solid ? (size == "sm" ? 6px : 9px) : padY
    segX:        solid ? (size == "sm" ? 10px : 12px) : padX
    // 7px sits inside the track's 8px corner and its 1px border.
    corner:      solid ? 7px : 6px
    chipShadow:  active && !solid ? '0 1px 2px rgba(14,22,38,0.06), 0 0 0 1px rgba(14,22,38,0.06)' : 'none'
    itemCursor:  disabled ? 'default' : 'pointer'
    itemOpacity: disabled ? 0.5 : 1
    // The solid pick never fades: a touch browser can keep the hover on after a tap.
    hoverOpacity: solid && (active || disabled) ? itemOpacity : 0.8
    // `touch`: the tap box is placed against the segment. '' sets no style.
    touchPosition: touch ? "relative" : ""
    // No box on a disabled segment: a browser can dispatch a click from a
    // disabled button's child, and the box would carry it to the group.
    tapBox: touch && !disabled
    tabOrder: tabStop ? '0' : '-1'
  }

  button {
    disabled: disabled
    padding-y: segY
    padding-x: segX
    border-radius: corner
    background: bg
    shadow: chipShadow
    border: 'none'
    // The half Vector's version deferred: the choice is announced, not only
    // coloured. A radio, checked or not (the boolean, never a string:
    // ai-reference §31b).
    role: "radio"
    aria-checked: active
    aria-disabled: disabled
    // Roving tabindex: Tab reaches the checked segment; the arrows the rest.
    tabindex: tabOrder
    // `focus:` fires on the false→true transition, so only an arrow moves it.
    focus: focused
    position: touchPosition
    cursor: itemCursor
    opacity: itemOpacity
    layout: horizontal, align: center, justify: center
    on click(event): emit("click", event)
    on hover { opacity: hoverOpacity }

    // `touch`'s tap box, as Button's: out of the flow, centered on the segment,
    // as wide as it and at least 44px tall below 768px; at 768px and up it is
    // the segment's own box. A tap on it is a tap on this button, and it is
    // hidden from assistive tech.
    block {
      visibility: tapBox
      position: absolute
      top: 50%
      left: 50%
      width: 100%
      height: 100%
      min-height: responsive(44px, md: 0px)
      transform: "translate(-50%, -50%)"
      aria-hidden: "true"
      data-touch-target: "1"
    }

    text(label) {
      color: fg
      style: active ? type.body-sm-strong : type.body-sm
      white-space: 'nowrap'
    }
  }
}
