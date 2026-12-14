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
// could not tell which was in effect. Here the track is a `role="group"` with
// an accessible name and each item carries `aria-pressed`, so the state is
// announced rather than merely coloured.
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
  @computed {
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

  block {
    role: "group"
    aria-label: ariaLabel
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
        disabled: disabled,
        solid: solid,
        size: size,
        padY: padY,
        padX: padX,
        touch: touch
      ) {
        on click: emit("change", opt.value)
      }
    }
  }
}

// One segment. A real <button>, so the group is reachable and operable from the
// keyboard — a clickable div would put the whole control out of reach.
component SegmentedControlItem(
  label: text,
  active: boolean = false,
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
  }

  button {
    disabled: disabled
    padding-y: segY
    padding-x: segX
    border-radius: corner
    background: bg
    shadow: chipShadow
    border: 'none'
    // The half Vector's version deferred: the pressed state is announced, not
    // only coloured.
    aria-pressed: active
    aria-disabled: disabled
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
