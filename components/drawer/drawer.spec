// A centred panel that slides in over a scrim. NOT an edge-anchored drawer,
// despite the name — the overlay is align:center, so the panel sits in the
// middle of the viewport at its natural height.
//
// The `side` prop was removed. It read as "which edge does this attach to",
// and it never did that: both `side` branches rendered a centred panel of
// identical geometry. All it actually chose was the direction the panel slid
// in from, which is not worth a prop that misdescribes the component. Slide-in
// is now fixed to `translateX(100%)` — the direction five of the six known call
// sites already had, all of which passed `side: "right"` expecting a right-hand
// drawer they were never getting.
//
// If an edge-anchored drawer is wanted, that is a different component (or an
// `align` on the overlay plus a full-height panel), not this prop.
//
// ON A PHONE (under 640px) THE PANEL IS THE WHOLE SCREEN (Vector I-7198). A
// 90vw x 90dvh box floating over a scrim is a smaller window onto the same
// scrolling, with a strip of dimmed page around it that nobody can use. Below
// `sm` the panel is 100vw x 100dvh, with no shadow (nothing to fall on at the
// screen edge), and the header stays at the top so Close is always in reach.
// It still slides in from the right, which on a phone reads as a page push.
// `phoneCard: true` keeps the floating card on a phone. Modal's `fullBleed` is
// the same geometry, chosen by the caller; here it follows the window, so a
// window resized across 640px switches in place without closing.
//
// THE PANEL IS NAMED BY ITS CALLER (Vector I-7226): `ariaLabel`, else `title`.
// Every panel used to be announced "Drawer", so a screen-reader user could not
// tell the approvals drawer from the profile one. There is no generic fallback
// any more (rule 59, spec#395): "Drawer" names nothing, so a call with neither
// is a defect, and `scripts/check-spec-accessible-names.mjs` fails it rather
// than this component papering over it. Set `ariaLabel` when the title is empty
// or says less than the drawer holds.
component Drawer(open: boolean = false, title: text = "", width: string = "280px", phoneCard: boolean = false, ariaLabel: text = "") {
  @state {
    showing: false
  }

  // `sm` is the standard 640px (the compiler accepts `sm` only at that width).
  // On iOS and Android every threshold is a constant false, so `full` is true
  // there; both draw Drawer natively and ignore the panel geometry.
  @viewport { sm: 640px }

  @computed {
    // The panel's accessible name. Hoisted for the reason below: an inline
    // ternary on a prop is evaluated once at mount and never re-read.
    label: ariaLabel != "" ? ariaLabel : title
    full: !sm && !phoneCard
    // Hoisted for the reason modal.spec gives: an inline ternary on a prop is
    // evaluated once at mount and never re-read.
    panelWidth: full ? "100vw" : width
    panelMaxWidth: full ? "100vw" : "90vw"
    // min + max rather than `height`, as in modal.spec: jsdom drops a `dvh`
    // height, so only this form can be asserted.
    panelMinHeight: full ? "100dvh" : "0px"
    panelMaxHeight: full ? "100dvh" : "90dvh"
    panelShadow: full ? "none" : elevation.floating
    // The notch and the home bar. A full-screen panel's header and last rows
    // sit exactly where they are, so it reserves the insets with two spacers
    // rather than padding: Spec blocks are content-box outside an app that
    // sets border-box, and padding on a 100dvh box would push it past the
    // screen by the insets. `0px` off a phone, and wherever there are none.
    insetTop: full ? "env(safe-area-inset-top)" : "0px"
    insetBottom: full ? "env(safe-area-inset-bottom)" : "0px"

    // The open value is `none`, NOT `translateX(0)`. Any transform other than
    // none — including an identity one — makes the panel the containing block
    // for position:fixed descendants, which silently breaks positionDropdown:
    // an anchored popup (Select, DatePicker, Autocomplete, Tooltip, HoverCard)
    // inside the drawer would land offset by the panel's origin and re-enter
    // the panel's scrollable overflow — measured at several hundred pixels off
    // its trigger for a centred panel. Same bug modal.spec had via
    // backdrop-filter.
    //
    // Transitioning TO `none` still animates: transitions interpolate through
    // the identity matrix and then settle on the specified value, so the slide
    // is unchanged and the containing block is released once open. (An
    // `animation` with fill-forwards does NOT work here — it retains the
    // interpolated matrix and the containing block survives. Measured.)
    panelTransform: match showing {
      true -> "none",
      _ -> "translateX(100%)"
    }
  }

  @actions {
    // Both guards are load-bearing because the watch below is IMMEDIATE: it
    // runs once at construction, so whichever arm matches must be a no-op when
    // the drawer is already in that state. Same shape as modal.spec.
    doOpen() {
      if showing { return }
      showing = true
      lockScroll()
      trapFocus()
    }
    doClose() {
      // Without this, a drawer constructed CLOSED would run the `_` arm at
      // mount: one phantom `close` emitted to a caller that wired real work to
      // it (Vector's insurance-reporter clears `?tab=` on close), and an
      // `unlockScroll()` that releases the lock a DIFFERENT, genuinely open
      // dialog is holding. It also stops the second `close` a caller's own
      // `open = false` used to trigger after the close button or the scrim
      // had already closed the drawer.
      if !showing { return }
      showing = false
      unlockScroll()
      releaseFocus()
      emit("close")
    }
  }

  // IMMEDIATE (`open!:`): it must also run at construction with the value the
  // caller passed, not only on later changes. A drawer born with `open ==
  // true` (a `visibility:`-gated subtree, which compiles to a lazyMount, or a
  // page whose deep link sets the flag before the drawer is built) never ran
  // doOpen under a plain watch: `showing` stayed false, the panel never drew,
  // and its trigger did nothing for the rest of the visit, since setting a
  // flag that is already true is no change (Vector I-5507, after #5294 found
  // it on insurance-reporter `?tab=periods`). Modal had the same bug (Vector
  // #646) and the same fix.
  @watch {
    open!: {
      match open {
        true -> doOpen()
        _ -> doClose()
      }
    }
  }

  overlay(visible: showing, anchor: "screen", backdrop: "scrim") {
    on dismiss: doClose()

    // ONE panel, deliberately.
    //
    // This used to be two byte-identical blocks gated on `side == "left"` and
    // `side == "right"`. Nothing in either block depended on `side` — the slide
    // direction comes from panelTransform — so the pair rendered identically and
    // the gate only chose which copy was display:none.
    //
    // That cost real money. `visibility:` compiles to display:none, not removal,
    // so BOTH copies mounted, and each held `@children`: every Drawer in the app
    // mounted the caller's entire content twice. Measured on Vector's
    // /approvals drawer: 293 elements in each panel, two live FlightDetailPanel
    // instances, two "Close drawer" buttons — duplicate fetches, duplicate
    // subscriptions, duplicate ids, and the whole panel announced twice to a
    // screen reader. modal.spec carries a comment warning about exactly this
    // ("Two visibility-gated blocks each holding @children would render the
    // caller's content twice"); Drawer had the bug that comment describes.
    //
    // Collapsing is behaviour-preserving for what was VISIBLE: the surviving
    // block is identical to both originals, and exactly one was ever shown.
    block {
      width: panelWidth
      max-width: panelMaxWidth
      min-height: panelMinHeight
      // The overlay is `align: center`, and centring neither stretches a flex
      // child nor clamps it — so without this the panel sized to its CONTENT
      // and grew past the top and bottom of the window. `lockBodyScroll()`
      // holds the page still while it is open, which turned the overflow from
      // ugly into unreachable: the bottom of a tall drawer could not be
      // scrolled to by any means. Reported on Vector's Hours Recon, whose
      // flight-detail drawer is the tallest caller.
      //
      // The `overflow: "auto"` below could not have saved it on its own; a box
      // with no height constraint never overflows. Same for the body slot's
      // `grow: true` + `overflow: auto`, since `flex: 1` against an indefinite
      // height resolves to auto. A cap is what makes both of them work.
      //
      // 90dvh, not 90vh, and not a `height`: `dvh` because on a phone `vh` is
      // the tallest the viewport ever gets, so the browser chrome eats the
      // last rows (modal.spec's dialogMaxHeight carries the same note); a
      // ceiling rather than a height because a drawer holding three rows must
      // still be three rows tall.
      max-height: panelMaxHeight
      background: semantic.surface
      shadow: panelShadow
      overflow: "auto"
      transition: transition.expand
      transform: panelTransform
      role: "dialog"
      aria-label: label

      layout: vertical

      // Safe-area spacer (top). Zero height off a full-screen phone panel.
      block { min-height: insetTop }

      // Header
      block {
        layout: horizontal, justify: between, align: center
        padding: spacing.4
        border-bottom: borders.default

        text(title) {
          visibility: title != ""
          style: type.heading-sm
          color: semantic.text-primary
        }

        // Close — a real button, so it is keyboard reachable and announced as
        // a control. A `block { on click }` renders a <div>: not tabbable, not
        // in the a11y tree as a control, and invisible to a screen reader. This
        // is the drawer's ONLY close affordance besides backdrop dismiss, so as
        // a div it left keyboard users no way out of an open drawer. `border`
        // and `background` are reset because the button primitive brings the
        // browser's default chrome. Matches modal.spec's close button.
        button {
          width: 32px
          height: 32px
          border-radius: 8px
          border: "none"
          background: "transparent"
          cursor: "pointer"
          aria-label: "Close drawer"
          layout: horizontal, align: center, justify: center
          on click: doClose()
          on hover {
            background: semantic.surface-raised
          }

          text("\u00D7") {
            style: type.heading-sm
            color: semantic.text-tertiary
          }
        }
      }

      // Body
      block {
        padding: spacing.4
        grow: true
        overflow: "auto"
        @children
      }

      // Safe-area spacer (bottom), under the scrolling body.
      block { min-height: insetBottom }
    }
  }
}
