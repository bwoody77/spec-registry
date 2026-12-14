// RemovableChip — a compact pill holding one short token (a registration, a
// person, an ICAO code) plus a ✕ that takes it back out of whatever list it is
// in.
//
// A registry component since 2026-12-11: moved unchanged from Vector's kit
// (kit/removable-chip.spec, Vector #7023) with SendEmailDialog, which draws one
// per recipient, so Vector and cf build from one copy.
//
// This is the two-action chip, and it is a different component from `Chip`
// rather than a variant of it: `Chip` is ONE button — the whole pill is the
// hit target, so it can either select or clear, never both. A removable chip
// needs two targets side by side, and a <button> inside a <button> is invalid
// HTML, so the root has to be a plain block with two buttons in it.
//
// Defaults: `shape: 'square'` is a 6px radius, `tone: 'interactive'` the
// tinted fill, and `clickable: false` an inert label.
//
// Emits `pick` (label pressed — only when `clickable`) and `remove`, both
// carrying `value`.
//
// Every conditional style is a @computed. An inline ternary on a prop is read
// once at mount and never re-evaluated, so a chip whose tone depends on a
// signal would stick on whatever state it first rendered in — the bug
// chip.spec documents at length.
component RemovableChip(
  label:       text,
  // Payload for both emits. The caller's id, which is not always the label
  // (a chip may show a registration and remove by aircraft id).
  value:       string  = '',
  // 'square' — a 6px radius, the compact tail-pill look — or 'pill' (999px).
  shape:       string  = 'square',
  // 'interactive' — tinted fill, for a chip that represents something already
  // chosen — or 'neutral', the raised fill for one of many equal tokens.
  tone:        string  = 'interactive',
  // The fill, '' for the tone's own. An app whose neutral chips sit on a
  // sunken surface passes it (Vector: `background: semantic.surface-sunken`):
  // surface-sunken is not a platform token, so a registry component may not
  // assume it (data-grid-spec's `groupBackground` note).
  background:  string  = '',
  // The label's TYPE LEVEL (avento-apps#295): `type.body-sm` where the chip
  // stands for a value in a form. '' (the default) is label-sm-strong.
  labelLevel:  string  = '',
  // When true the label is its own button and emits `pick`. When false it is
  // inert text and the ✕ is the chip's only action.
  clickable:   boolean = false,
  // Accessible name for the label button. '' falls back to the label itself,
  // which is right when the label is the whole meaning ("KATL").
  pickLabel:   text  = '',
  // Is this the chip whose thing is currently on screen? A `tone` difference is
  // paint only: without this every chip in the row announces identically and a
  // screen reader cannot tell which one is showing — the same defect Vector's CLAUDE.md
  // documents for `Button(pressed:)` announcing a filter chip the same in both
  // positions. Stamps aria-current on the label button; false binds null, so
  // the attribute is absent entirely rather than present-and-false.
  current:     boolean = false,
  // Accessible name for the ✕. It renders as a bare glyph, so without this a
  // screen reader announces the chip's own text and then an unnamed button.
  removeLabel: text  = '',
  disabled:    boolean = false
) {
  @computed {
    chipLevel:  labelLevel != '' ? labelLevel : type.label-sm-strong
    chipRadius: shape == 'pill' ? 999px : 6px
    chipBg:     background != '' ? background : (tone == 'neutral' ? semantic.surface-raised : semantic.interactive-bg)
    chipBorder: tone == 'neutral' ? borders.default : borders.interactive
    chipFg:     tone == 'neutral' ? semantic.text-secondary : semantic.interactive-text
    // The clickable label carries its own padding, so the root gives back the
    // left inset it would otherwise double up on.
    chipPadLeft: clickable ? 4px : 9px
    labelCursor: disabled ? 'default' : 'pointer'
    // No `on hover { background: … }` anywhere in this component — see the
    // white-on-white shorthand/longhand bug documented in chip.spec. Opacity
    // has no such interaction.
    hoverOpacity: disabled ? 1.0 : 0.7
    pickAria:   pickLabel   != '' ? pickLabel   : label
    // null removes the attribute; 'true' is the token a11y APIs expect.
    currentAttr: current ? 'true' : null
    removeAria: removeLabel != '' ? removeLabel : t("Remove {label}")
  }

  block {
    padding-y: 3px
    padding-x: 4px
    padding-left: chipPadLeft
    border-radius: chipRadius
    background: chipBg
    border: chipBorder
    layout: horizontal, gap: 4px, align: center
    // Never wider than its row: a long label (an email address on a phone)
    // is cut short with "…" and the ✕ stays on screen. min-width 0 lets the
    // chip shrink below its content; the label shrinks, the ✕ does not (its
    // min-width stays auto, the icon's own size). cf#57.
    max-width: '100%'
    min-width: 0px

    // A `match`: `clickable` is a prop, fixed per call site, so only the chosen
    // label is built, with no hidden second copy of it in the DOM (#2169).
    match clickable {
      true -> {
        button {
          aria-label: pickAria
          aria-current: currentAttr
          disabled: disabled
          padding-y: 1px
          padding-x: 5px
          border-radius: 4px
          background: 'transparent'
          border: 'none'
          cursor: labelCursor
          min-width: 0px
          overflow: 'hidden'
          on click: emit("pick", value)
          on hover { opacity: hoverOpacity }
          text(label) { color: chipFg, style: chipLevel, white-space: 'nowrap', min-width: 0px, overflow: 'hidden', text-overflow: 'ellipsis' }
        }
      }
      _ -> {
        text(label) {
          color: chipFg
          style: chipLevel
          white-space: 'nowrap'
          min-width: 0px
          overflow: 'hidden'
          text-overflow: 'ellipsis'
        }
      }
    }

    Button(label: removeAria, iconOnly: 'x', variant: 'ghost', size: 'sm', disabled: disabled) {
      on click: emit("remove", value)
    }
  }
}
