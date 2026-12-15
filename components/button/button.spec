// Button — native <button> with event forwarding, or a link drawn as one.
//
// Renders the `button` primitive (compiler emits <button>), or with an `href`
// the `link` primitive (<a>; see LINK BELOW). Accepts:
//   label          text label (or aria-label when iconOnly is set)
//   variant        primary | secondary | ghost | destructive | destructive-outline
//                  | outline | primary-outline | link | warning
//   size           xs | sm | md | lg (sm: a 13px label, Vector #4714)
//   shape          rect | pill
//   disabled       disables interaction
//   loading        busy: a small spinner before the label, dimmed, disabled
//   loadingLabel   text shown when loading (falls back to label if empty)
//   pressed        the "on" position — visual by default, announced when
//                  `toggle` or `disclosure` says what it MEANS
//   toggle         opt in: announce `pressed` as aria-pressed (a toggle button)
//   disclosure     opt in: announce `pressed` as aria-expanded (show/hide)
//   iconLeft       icon name rendered before label (Icon component name)
//   iconRight      icon name rendered after label
//   iconOnly       icon name; renders square button with label as aria-label
//   ariaLabel      overrides the accessible name; the visible label is unchanged
//   truncate       opt in: a label longer than the button's column ends in "…"
//   fontSize       opt in: the label at a fixed size ('13px'), for an app whose
//                  type scale is fixed (Vector #4819); '' reads the size's level
//   touch          opt in: taps land in a box at least 44px tall centered on
//                  the button, and at least 44px wide too on an icon-only one;
//                  it draws the same (Vector #7149, spec#538). On the web below
//                  768px, on Android (spec#541) and iOS (spec#547) at every width
//   tall           opt in: the button DRAWS at least 44px tall, and at least
//                  44px wide too on an icon-only one: on the web below 768px,
//                  on Android and iOS at every width (discgolf#175)
//   href           opt in: an outside address; the Button is a link to it
//   target         where an href opens on the web ('_blank', a new tab)
//
// A LINK DRAWN AS A BUTTON (href, discgolf#176).
//   Nothing in Spec opens a URL from an action, so an app that wanted a
//   "Directions" button beside its "Report" and "Rate" wrote its own copy of
//   this file's tokens on `link()` (ParFlight's LinkButton). With a non-empty
//   `href` the root is that `link(href)`: target (default '_blank'),
//   rel="noopener", the same padding, fill, border, shadow, hover, label,
//   icons, `touch` box, `tall` floor, `ariaLabel` and `testId` as the button, and `on click`
//   still fires, before the browser follows it. On iOS (which lowers Button by
//   name) and Android a tap hands the URL to the system's handler, as a
//   `link(url)` tap does (spec#400): Safari, the maps app.
//   A link leaves out what only a button means: `disabled`, `loading` (no
//   spinner), `pressed`, `toggle` and `disclosure`. One that must not open
//   leaves `href` out, or '', and is the button again: an empty href never
//   draws a link that goes nowhere.
//   The two roots are one `match`; a root match of one element an arm still
//   dissolves the component's wrapper, so either is its caller's flex item.
//
// PRESSED IS A PAINT UNTIL YOU SAY WHAT IT MEANS.
//   `pressed` darkens the background and insets the shadow. That is all it did:
//   a screen reader announced the "Night" filter chip identically in both
//   positions, exactly the way Toggle used to (see toggle.spec's header). The
//   obvious fix — always emit `aria-pressed: pressed` — is worse than the gap,
//   because the default is `false` and every ordinary Save/Cancel/Delete button
//   in the app would then announce itself as an UNPRESSED TOGGLE BUTTON. A
//   component cannot tell "the caller passed false" from "the caller never
//   mentioned pressed", so the semantics have to be opted into:
//
//     Button(label: 'Night', pressed: isNight, toggle: true)        // aria-pressed
//     Button(label: 'Config', pressed: cfgOpen, disclosure: true)   // aria-expanded
//     Button(label: 'Save')                                         // neither attribute
//
//   A plain button emits NEITHER attribute — the bindings evaluate to `null`,
//   which removes the attribute (ai-reference.md §31b; same idiom as
//   bottom-tab-bar.spec's `aria-current: … ? "page" : null`). Absence is the
//   correct announcement for a button that is not a toggle; "false" is not.
//
//   `disclosure` wins if both are set. A show/hide button is the more specific
//   claim, and aria-pressed + aria-expanded on one control announces two
//   different state machines for a single boolean.
//
// ariaLabel exists for the case where the visible label is the right length for
// the layout but too terse for someone who cannot see the surrounding context —
// most often a button whose meaning is carried by an icon the screen reader
// ignores. `Button(label: 'Open documents', iconRight: 'external-link',
// ariaLabel: 'Open documents (opens in a new tab)')` renders the short label and
// announces the long one. Leave it empty and the accessible name is the visible
// label, exactly as before.
//
// DESTRUCTIVE-OUTLINE IS THE QUIET DESTRUCTIVE.
//   The surface fill of a `secondary`, with `semantic.destructive` on its
//   border, label and icon. It is for a row that OFFERS a destructive act
//   beside a filled primary — "Cancel reservation" next to "Open flight page".
//   Two filled buttons side by side read as two primaries, and the loud one is
//   the one you least want clicked by accident. Keep the solid `destructive`
//   for the confirm step that actually does it ("Cancel this reservation?" →
//   the button that cancels). Only default tokens are read, so it needs no
//   palette role an app might not declare.
//
// OUTLINE IS THE QUIET ACCENT.
//   The same shape in the app's tint: the surface fill of a `secondary`,
//   `borders.interactive` (the pale accent edge) and a label and icon in
//   `semantic.interactive-text`, the link's color (the bare `interactive` is
//   under 4.5:1 on white in the default palette), washing to
//   `semantic.interactive-bg` on hover and press.
//   It is for a secondary action that should still read as the one to click,
//   in the accent, without a second filled primary: Approve beside a ghost
//   Decline on an owner's work order (Vector #7122). Default tokens only, as
//   above.
//
// PRIMARY-OUTLINE IS THE PRIMARY, UNFILLED.
//   `outline` with a full-strength edge: the 1px border is
//   `semantic.interactive`, the color a primary fills with, not the pale
//   `borders.interactive`. It is for the second of two main choices side by
//   side, the same size and color as the filled primary beside it: "Join with
//   a code" beside "New round" (spec#467). Label, icon, fill and wash are
//   `outline`'s. Default tokens only, as above.
//
// Color tokens:
//   The Button reads its colors from the app's `semantic.*` palette
//   (`semantic.interactive`, `semantic.on-interactive`, `semantic.destructive`,
//   etc.) rather than from `token.btn-*`. This makes every Button automatically
//   pick up the app's configured interactive palette — primary buttons in an
//   indigo-themed app render indigo; in a blue-themed app render blue; in an
//   amber-themed dark mode render amber — with no per-app token overrides.
//   Shape tokens (radius, padding, font-weight, shadow) still come from
//   `token.btn-*` because those don't change between themes.
//
// LOADING DRAWS A SPINNER (0.11.0, Vector #2539).
//   An icon-sized ring in the label's own color (iconColor), open at the top
//   and turning with the `spin` preset, sits first in the row while `loading`
//   is true. Before 0.11.0 loading only dimmed (0.7), disabled and swapped to
//   `loadingLabel`, and ConfirmDialog's Delete gave no sign of a request in
//   flight. Bryan chose this over a ring that REPLACES the label (it would hide
//   every "Saving…" a caller wrote) and over no ring at all.
//   - Idle, the ring's box is display:none: no width, no shift.
//   - It takes the place of a left icon, and of an icon-only button's icon, so
//     those buttons keep their width. A plain label grows by the ring + gap.
//   - aria-hidden: the label swap and `disabled` already say "busy" once.
//   - It keeps turning under reduced motion: the compiler parks pulse and wave
//     there but not spin, a busy indicator (ir-to-js.ts ANIMATION_KEYFRAMES).
//   - Sized for border-box (Vector sets it globally, as Spinner assumes); a
//     content-box app draws it 4px wider.
//   - iOS lowers Button by name and does not draw it yet (Vector I-2091).
//
// Layout rules:
//   - Icons sit on the same horizontal line as the label, gap=spacing.2.
//   - iconOnly forces square padding (matches size).
//   - link variant has no padding-y (sits inline with text) and no bg/border.
component Button(
  label:        text,
  variant:      string  = "primary",
  disabled:     boolean = false,
  loading:      boolean = false,
  pressed:      boolean = false,
  toggle:       boolean = false,
  disclosure:   boolean = false,
  // "xs" | "sm" | "md" | "lg". NOTE that until xs was added, `size` only
  // ever changed PADDING — the label is type.label-md at sm, md and lg
  // alike, so a `size:"sm"` button still renders a 16px label. A dense
  // list of them therefore reads as a list of headlines. Redefining "sm"
  // would restyle every small button in every consuming app, so "xs" is a
  // new value that shrinks BOTH, and nothing existing moves.
  size:         string  = "md",
  shape:        string  = "rect",
  iconLeft:     string  = "",
  iconRight:    string  = "",
  iconOnly:     string  = "",
  loadingLabel: text  = "",
  ariaLabel:    text  = "",
  // Where the content sits along the button's own main axis:
  // "start" | "center" | "end" | "between" | "around" | "evenly". Defaults to
  // "center", which is what every Button rendered before this prop existed, so
  // a call site that never mentions it does not move.
  //
  // It exists because a Button is not always the width of its label. The
  // compiler dissolves a component root that wraps a single inert child to
  // `display: contents`, and Button's root IS one `button {}` — so inside a
  // `layout: vertical` block the <button> becomes the column's flex item and
  // stretches to the container's full width. `justify: center` then parks the
  // label dead centre of whatever width it got. That is right for a full-width
  // CTA in a phone sheet and wrong for a dropdown menu, where four ghost
  // buttons stacked in a 200px panel each centre their label and the menu
  // stops reading as a list.
  //
  // The call site could not reach this. Spec has no style override on a
  // component invocation, so the only escape was to wrap the Button in
  // `block { layout: horizontal }` — which sizes the item to its label,
  // correcting the alignment but also throwing away the full-width row, so a
  // menu item ends up clickable only across its text. `justify: "start"` keeps
  // the row and moves the label:
  //
  //     Button(label: 'Alert config', variant: 'ghost', justify: 'start')
  //
  // Named `justify`, not `align`, deliberately. It sets the MAIN axis of a
  // horizontal row; `align:` is Spec's cross-axis word and still means what it
  // always did. Stat carried an `align: string` prop that silently did nothing
  // for exactly this class of confusion (see stat.spec's header) — that one
  // also predated the compiler accepting an expression here at all.
  justify:      string  = "center",
  // Fill the column the button sits in. On the web a stacked Button already
  // does (its root is the column's flex item), so this is the explicit form
  // for a button inside a ROW or a `display: block` wrapper. On iOS it is the
  // only way a button fills its width at all: the SwiftUI label is sized to
  // its text, so every pinned action in Vector's phone apps was label-width
  // until 2026-10-15 — measured on the simulator, five screens in a row. The
  // iOS emitter also fills a Button that is a direct child of a `layout:
  // vertical` block with no cross-axis pin, matching what the web does there.
  fullWidth:    bool    = false,
  // Cut a label too long for the button's column with an ellipsis. The label
  // never wraps (see `white-space` below), and by default it never shrinks
  // either: a link Button under an item name in a 150px table column, labelled
  // with a user-typed reference ("Notes · C90 MM 32-40-00 Rev 12 section 4"),
  // ran 175px out of its column and over the two columns beside it (Vector
  // I-1275). Nothing at the call site could stop it: the label's own box is
  // inside this component.
  //
  // `truncate: true` lets the button shrink to its container's width and the
  // label, not the icons, give way. Opt in, because the default is the other
  // half of the nowrap rule — a button squeezed by a sibling keeps its whole
  // label and the sibling reflows — and every existing call site relies on
  // it. Off, nothing below emits a style. The full label is gone from sight
  // when it is cut, so pass it (or what it stands for) as `ariaLabel`.
  //
  // Web only for now, and it is all `overflow:` on purpose. A flex item with
  // overflow hidden may shrink below its content, which is all the button and
  // the label box need, and the iOS emitter emits nothing for a BOUND
  // overflow, so every Button's Swift is what it was. 0.10.0 capped the
  // button with a bound `max-width:` instead, which iOS lowers to
  // `.frame(maxWidth: specMaxPx(…))`, and specMaxPx("") is .infinity: every
  // Button in every phone app would have filled its row. An iOS label keeps
  // its natural width, as it always has.
  truncate:     boolean = false,
  // `data-testid` on the root element, for an end-to-end test to find this
  // one control by (Vector #24). Empty, the default, emits no attribute, so
  // every caller that never passed one renders exactly as before.
  testId:       string  = "",
  // `fontSize` (Vector #4819): the label at a fixed size, for an app whose
  // type scale is FIXED (Vector's shop phone app draws every text at a
  // literal, ForeFlight style, so a 14.9px sm label sat beside its 13px row
  // text). '' (the default) draws the size's level exactly as before. A size
  // keeps the level's weight and line height and replaces only its size; on
  // iOS it lowers to `.font(.system(size:))`, which Dynamic Type leaves alone.
  // The label is two arms of a `match` (see labelArm), not one bound
  // `font-size:`, because a `font-size:` bound to '' clears the level's size.
  fontSize:     string  = "",
  // `touch` (Vector #7149): the button takes taps in a box at least 44px
  // tall, centered on it, so an sm button in a phone toolbar is a finger-high
  // target while it draws exactly as before. On the web the box applies below
  // 768px; on Android (spec#541) and iOS (spec#547) it applies at every
  // width, at least 44dp / 44pt each way. On the web a transparent, aria-hidden child carries it; a tap
  // on it is a tap on the button. On a labeled button that child is as wide
  // as the button. On an icon-only one (spec#538) it is at least 44px wide
  // too, since an xs or sm icon button is far narrower than a finger: that box
  // reaches past the button's sides and takes taps off a neighbor closer than
  // about 12px for an xs one, about 9px for sm (each side reaches out half of
  // what the button lacks of 44px). At 768px and up, on the web, the child is exactly the button.
  // Off by default: the caller turns it on where the room around it can take
  // it (a list toolbar's padding above and below, and on an icon-only button
  // room at the sides). It does not reach past a `truncate` button, whose
  // overflow clips it.
  touch:        boolean = false,
  // `tall` (discgolf#175): the button is DRAWN at the 44px phone tap size,
  // not only tapped there. `touch` leaves an md button drawn about 36px tall
  // (an outline adds 2px), which reads as small beside a finger on a page
  // whose main buttons are tapped one-handed. On, the button is at least
  // 44px tall, and an icon-only one at least 44px wide too; the label and
  // icon keep their size and sit centered. On the web it applies below
  // 768px (the threshold `touch` uses) and draws exactly as without it at
  // 768px and up; on Android and iOS it applies at every width. Off by
  // default, so every existing button draws as before. It does not imply
  // `touch`: a tall button is already a finger high, and a labeled one is as
  // wide as its label.
  tall:         boolean = false,
  // `href` (discgolf#176): an outside address, and the Button is a link to it.
  // Non-empty, the root is Spec's `link()` (an <a>) instead of a `button`, with
  // the same look from the same props, so "Directions" beside "Report" reads as
  // one of a row of buttons. On iOS and Android a tap hands the URL to the
  // system (Safari, the maps app; spec#400). '' (the default) is the button it
  // always was. See the header for what a link leaves out.
  href:         string  = "",
  // Where the link opens: a new tab by default, always with rel="noopener".
  // Only read with an `href`; the phones always hand the URL to the system.
  target:       string  = "_blank"
) {
  // `touch`'s threshold for the icon-only width floor: the 768px its
  // `responsive(44px, md: 0px)` height floor turns off at. One MediaQueryList
  // is shared by every component asking it (breakpoints.ts).
  @viewport { md: 768px }

  @computed {
    isIconOnly: iconOnly != ""
    // `touch`'s tap box is at least 44px wide too on an icon-only button
    // below 768px (spec#538). A `responsive()` cannot sit in a ternary, so
    // the floor is read off `@viewport`. A labeled button's box keeps its
    // own width.
    touchMinWidth: isIconOnly && !md ? '44px' : '0px'
    // `tall`'s drawn floors. '' sets no style, so a button without it, or
    // at 768px and up, renders exactly what it did before the prop.
    tallMinHeight: tall && !md ? '44px' : ''
    tallMinWidth: tall && isIconOnly && !md ? '44px' : ''
    hasIconLeft: iconLeft != ""
    hasIconRight: iconRight != ""
    effectiveLabel: loading && loadingLabel != "" ? loadingLabel : label

    // Always a non-empty string. `aria-label=""` is not "no override" — the
    // accname spec tells browsers to ignore an empty one and fall back to
    // content, so emitting it conditionally would mean two different code
    // paths for the same outcome. Falling back to the visible label keeps
    // every existing caller's accessible name byte-identical.
    accessibleName: ariaLabel != "" ? ariaLabel : effectiveLabel

    // null (not false) is what an ordinary button emits — see the header. The
    // value is the BOOLEAN, never a string: a binding removes the attribute
    // only on null, so `false` sets "false", which is what ARIA wants for a
    // toggle that is currently up (ai-reference.md §31b).
    ariaPressed: (toggle && !disclosure) ? pressed : null
    ariaExpanded: disclosure ? pressed : null

    // xs takes 12px beside its 11.5px label; it fell to md's 16 when only sm
    // and lg were named, so an xs icon was bigger than an sm one (Vector #4714).
    iconSize: size == "xs" ? 12 : (size == "sm" ? 14 : (size == "lg" ? 20 : 16))

    iconColor:
      variant == "primary"     ? semantic.on-interactive :
      variant == "secondary"   ? semantic.text-primary :
      variant == "ghost"       ? semantic.text-secondary :
      variant == "destructive" ? semantic.on-destructive :
      variant == "destructive-outline" ? semantic.destructive :
      variant == "outline"     ? semantic.interactive-text :
      variant == "primary-outline" ? semantic.interactive-text :
      variant == "warning"     ? semantic.warning-text :
      variant == "link"        ? semantic.interactive-text :
      semantic.on-interactive

    // The loading ring (see the header): an icon's size, in an icon's color.
    spinnerPx: "{iconSize}px"
    spinnerBorder: "2px solid " + iconColor

    isInactive: disabled || loading

    radius: shape == "pill" ? 999px : token.btn-radius

    padX:
      variant == "link" ? 0 :
      (isIconOnly ? (size == "xs" ? spacing.1 : (size == "sm" ? spacing.1 : (size == "lg" ? spacing.3 : spacing.2))) :
       (size == "xs" ? spacing.1 : (size == "sm" ? 10px : (size == "lg" ? spacing.6 : token.btn-paddingH))))

    padY:
      variant == "link" ? 0 :
      (size == "xs" ? spacing.1 : (size == "sm" ? spacing.1 : (size == "lg" ? spacing.3 : token.btn-paddingV)))

    // The full-strength outline borders — built here because a `match` arm takes a
    // value, and this one is a concatenation (same shape as tabs.spec's
    // `'1px solid ' + semantic.border`).
    outlineBorder: "1px solid " + semantic.destructive
    primaryOutlineBorder: "1px solid " + semantic.interactive

    // The label style. md and lg read type.label-md, xs type.label-sm. sm reads
    // the Button-only type.button-sm (13px on a 14px base, weight 500, line
    // height 1.4; Vector #4714): at label-md its 14px label was LARGER than
    // the 13px row text and toolbar controls it sits beside. With the 10px
    // side padding above it draws about 26px tall (28px with an outline).
    labelStyle: size == "xs" ? type.label-sm : (size == "sm" ? type.button-sm : type.label-md)

    // `fontSize`'s arm. It never changes at a call site, so one arm mounts.
    labelArm: fontSize != "" ? "fixed" : "level"
    // The label's color, one value for both arms.
    labelColor: match variant {
      "primary" -> semantic.on-interactive,
      "secondary" -> semantic.text-primary,
      "ghost" -> semantic.text-secondary,
      "destructive" -> semantic.on-destructive,
      "destructive-outline" -> semantic.destructive,
      "outline" -> semantic.interactive-text,
      "primary-outline" -> semantic.interactive-text,
      "warning" -> semantic.warning-text,
      "link" -> semantic.interactive-text,
      _ -> semantic.on-interactive
    }

    btnWidth: fullWidth ? "100%" : "auto"

    // `truncate`. '' sets no style at all, so an untouched call site renders
    // exactly what it did before the prop. On: the button and the label box
    // may shrink below their content (a flex item will not by default; one
    // with overflow hidden will), and the text clips with an ellipsis. One
    // value serves all three overflows. No width or min-width here: see the
    // prop's note on iOS.
    clipOverflow: truncate ? "hidden" : ""
    labelEllipsis: truncate ? "ellipsis" : ""

    // null removes the attribute; "" would set data-testid="".
    testIdAttr: testId != "" ? testId : null

    // `touch`: the tap box is placed against the button. '' sets no style.
    touchPosition: touch ? "relative" : ""

    // `href` (see the prop): which root draws. Both read the paint below, so a
    // link and a button with the same props look the same.
    isLink: href != ""
    // The variant's resting fill and shadow, and its hover fill; a pressed
    // button swaps in its own (a link is never pressed).
    restBackground: match variant {
      "primary" -> semantic.interactive,
      "secondary" -> semantic.surface,
      "ghost" -> "transparent",
      "destructive" -> semantic.destructive,
      "destructive-outline" -> semantic.surface,
      "outline" -> semantic.surface,
      "primary-outline" -> semantic.surface,
      "warning" -> semantic.warning-bg,
      "link" -> "transparent",
      _ -> semantic.interactive
    }
    // warning is a TINT under a dark label, so it presses and hovers to a
    // deeper tint (warning-bg-strong), the way destructive-outline steps to
    // destructive-bg. It used warning-hover, the shade a SOLID warning fill
    // darkens to: the brown label on dark amber read at ~1.4:1.
    hoverBackground: match variant {
      "primary" -> semantic.interactive-hover,
      "secondary" -> semantic.surface-hover,
      "ghost" -> semantic.surface-hover,
      "destructive" -> semantic.destructive-hover,
      "destructive-outline" -> semantic.destructive-bg,
      "outline" -> semantic.interactive-bg,
      "primary-outline" -> semantic.interactive-bg,
      "warning" -> semantic.warning-bg-strong,
      "link" -> "transparent",
      _ -> semantic.interactive-hover
    }
    rootBackground: pressed ? hoverBackground : restBackground
    restShadow: variant == "link" ? "none" : token.btn-shadow
    rootShadow: pressed ? "inset 0 1px 3px rgba(0,0,0,0.2)" : restShadow
    rootBorder: match variant {
      "secondary" -> borders.default,
      "destructive-outline" -> outlineBorder,
      "outline"   -> borders.interactive,
      "primary-outline" -> primaryOutlineBorder,
      "warning"   -> borders.warning,
      _ -> "none"
    }
  }

  // NOTE: Conditional rendering uses `visibility:` on always-emitted nodes
  // rather than `if isIconOnly { ... } else { ... }`. The `if` construct is
  // only valid inside `@actions` bodies — at the surface/component-body level
  // the parser rejects it.
  //
  // CRITICAL: `visibility:` MUST be on a `block { }` wrapper, NOT directly on
  // a Component call (e.g., `Icon(...) { visibility: X }`). Putting visibility
  // on a Component invocation compiles to `lazyMount(parent, signal, ...)` —
  // and `lazyMount` toggles the PARENT's `display` based on the signal. With
  // multiple conditionally-mounted Component children of the same parent, the
  // last lazyMount's false condition wins and hides the entire parent. The
  // block-wrapper form compiles to `bindVisibility(wrapperDiv, signal)` which
  // correctly affects only the wrapper. Empty `Icon(name: "")` calls (when
  // iconLeft/Right are not set) are tolerated by the Icon component (renders
  // a decorative aria-hidden SVG with no path).
  // The root is one of two, by `href` (see the prop). A root `match` of one
  // element an arm still dissolves to `display: contents`, as one element
  // does, so either is its caller's flex item (ir-to-js.ts).
  match isLink {
    true -> {
      // A link (see `href`): the button's look on Spec's `link()`, so the
      // browser opens it, and on iOS and Android the system's handler (spec#400).
      // No disabled, loading, pressed, toggle or disclosure: a link that must not
      // open leaves its href out and is a button again.
      link(href) {
        target: target
        rel: 'noopener'
        aria-label: accessibleName
        data-testid: testIdAttr
        position: touchPosition
        layout: horizontal, align: center, justify: justify, gap: spacing.2
        padding-x: padX
        padding-y: padY
        width: btnWidth
        min-height: tallMinHeight
        min-width: tallMinWidth
        overflow: clipOverflow
        border-radius: radius
        shadow: restShadow
        font-weight: token.btn-fontWeight
        text-transform: token.btn-textTransform
        letter-spacing: token.btn-letterSpacing
        transition: transition.interactive-full
        text-decoration: 'none'
        color: labelColor
        cursor: 'pointer'
        background: restBackground
        border: rootBorder

        on hover {
          background: hoverBackground
        }

        on active {
          transform: "scale(.97)"
        }

        // The browser follows the href once this has run, as it does for any link.
        on click(event): emit("click", event)

        // `touch`'s tap box, as the button's.
        block {
          visibility: touch
          position: absolute
          top: 50%
          left: 50%
          width: 100%
          height: 100%
          min-width: touchMinWidth
          min-height: responsive(44px, md: 0px)
          transform: "translate(-50%, -50%)"
          aria-hidden: "true"
          data-touch-target: "1"
        }

        block {
          visibility: isIconOnly
          layout: horizontal, align: center, justify: center
          Icon(name: iconOnly, size: iconSize, color: iconColor, label: label)
        }

        block {
          visibility: !isIconOnly && hasIconLeft
          layout: horizontal, align: center, justify: center
          Icon(name: iconLeft, size: iconSize, color: iconColor)
        }

        match labelArm {
          "fixed" -> {
            block {
              visibility: !isIconOnly
              layout: horizontal, align: center, justify: center
              overflow: clipOverflow

              text(label) {
                style: labelStyle
                font-size: fontSize
                font-weight: token.btn-fontWeight
                overflow: clipOverflow
                text-overflow: labelEllipsis
                white-space: 'nowrap'
                color: labelColor
              }
            }
          },
          _ -> {
            block {
              visibility: !isIconOnly
              layout: horizontal, align: center, justify: center
              overflow: clipOverflow

              text(label) {
                style: labelStyle
                font-weight: token.btn-fontWeight
                overflow: clipOverflow
                text-overflow: labelEllipsis
                white-space: 'nowrap'
                color: labelColor
              }
            }
          }
        }

        block {
          visibility: !isIconOnly && hasIconRight
          layout: horizontal, align: center, justify: center
          Icon(name: iconRight, size: iconSize, color: iconColor)
        }
      }
    },
    _ -> {
      button {
        disabled: disabled || loading
        // Dynamic `aria-label:` compiles to a reactive bindAttr (ai-reference.md
        // rule 31), so this tracks `loading` flipping the label the same way the
        // visible text does.
        aria-label: accessibleName
        aria-pressed: ariaPressed
        aria-expanded: ariaExpanded
        data-testid: testIdAttr
        position: touchPosition
        // `justify:` takes an expression (ast-to-ir.ts `buildMappedAlignment`),
        // which lowers to a bindStyle carrying Spec's word→CSS table inline — so
        // "start" reaches the element as `flex-start` and "between" as
        // `space-between`, matching what a literal keyword emits. `align:` stays
        // the static `center`: the cross axis of a one-line row has nothing to
        // decide.
        layout: horizontal, align: center, justify: justify, gap: spacing.2
        padding-x: padX
        padding-y: padY
        width: btnWidth
        min-height: tallMinHeight
        min-width: tallMinWidth
        overflow: clipOverflow
        border-radius: radius
        shadow: rootShadow
        font-weight: token.btn-fontWeight
        text-transform: token.btn-textTransform
        letter-spacing: token.btn-letterSpacing
        transition: transition.interactive-full
        cursor: match isInactive {
          true -> "default",
          _ -> "pointer"
        }
        opacity: match loading {
          true -> 0.7,
          _ -> match disabled {
            true -> 0.5,
            _ -> 1
          }
        }
        background: rootBackground
        border: rootBorder

        on hover {
          background: hoverBackground
        }

        on active {
          transform: "scale(.97)"
        }

        // Forward the DOM event as the payload. Consumers that need it write
        // `on click(event): { event.stopPropagation() ... }`; without a payload
        // their `event` is undefined and the handler throws on first use, killing
        // every statement after it. Handlers that declare no parameter simply
        // ignore the extra argument.
        on click(event): emit("click", event)

        // `touch`'s tap box (see the prop): out of the flow, so the row lays out
        // as before, and only built where a caller turned it on.
        block {
          visibility: touch
          position: absolute
          top: 50%
          left: 50%
          width: 100%
          height: 100%
          min-width: touchMinWidth
          min-height: responsive(44px, md: 0px)
          transform: "translate(-50%, -50%)"
          aria-hidden: "true"
          data-touch-target: "1"
        }

        // The loading ring, first in the row (see the header). Its box is
        // display:none while idle; the two icon blocks below step aside for it.
        block {
          visibility: loading
          aria-hidden: "true"
          layout: horizontal, align: center, justify: center
          block {
            width: spinnerPx
            height: spinnerPx
            border: spinnerBorder
            border-top: "2px solid transparent"
            border-radius: 9999px
            animation: "spin"
          }
        }

        // Icon-only mode
        block {
          visibility: isIconOnly && !loading
          layout: horizontal, align: center, justify: center
          Icon(name: iconOnly, size: iconSize, color: iconColor, label: label)
        }

        // Label mode: optional left icon + text + optional right icon
        block {
          visibility: !isIconOnly && hasIconLeft && !loading
          layout: horizontal, align: center, justify: center
          Icon(name: iconLeft, size: iconSize, color: iconColor)
        }

        // The label box, in two arms, one per `fontSize` (see the prop): a fixed
        // size is a literal over the level, '' the level alone. The match wraps
        // the whole box, so the label's parent is still the box that clips it
        // (button-truncate.test.ts), and the arm's `display: contents` host keeps
        // the box a flex item of the button.
        match labelArm {
          "fixed" -> {
            block {
              visibility: !isIconOnly
              layout: horizontal, align: center, justify: center
              overflow: clipOverflow

              text(effectiveLabel) {
                style: labelStyle
                font-size: fontSize
                font-weight: token.btn-fontWeight
                overflow: clipOverflow
                text-overflow: labelEllipsis
                white-space: 'nowrap'
                color: labelColor
              }
            }
          },
          _ -> {
            block {
              visibility: !isIconOnly
              layout: horizontal, align: center, justify: center
              overflow: clipOverflow

              text(effectiveLabel) {
                style: labelStyle
                font-weight: token.btn-fontWeight
                overflow: clipOverflow
                text-overflow: labelEllipsis
                // Button labels must never wrap to a second line — a button squeezed
                // by a flex sibling should keep its width and let the sibling reflow,
                // not break "Reload saved" across two lines.
                white-space: 'nowrap'
                color: labelColor
              }
            }
          }
        }

        block {
          visibility: !isIconOnly && hasIconRight
          layout: horizontal, align: center, justify: center
          Icon(name: iconRight, size: iconSize, color: iconColor)
        }
      }
    }
  }
}
