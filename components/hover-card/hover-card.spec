// HoverCard — hover-triggered popover that escapes overflow:auto ancestors.
//
// Purpose:
//   A trigger-anchored overlay positioned via the runtime's `positionDropdown`
//   helper (`anchor:` keyword). Because positionDropdown sets `position: fixed`
//   with viewport-relative coordinates, the card is NOT clipped by any
//   `overflow: hidden | auto` ancestor — the recurring pain point that
//   Tooltip's `position: absolute` and Popover's `overlay(anchor: "parent")`
//   both suffer from.
//
// API:
//   HoverCard(placement: 'top'|'bottom'|'left'|'right', showDelay: ms,
//             hideDelay: ms, tapAndFocus: boolean) {
//     slot("trigger") { ... }   // element the user hovers
//     slot("content") { ... }   // card body: plain content, no chrome
//   }
//
//   The card draws its own background, border, radius, shadow and padding,
//   and is at least 240px wide (or the trigger's width, if wider), so the
//   content slot should not add a background, border or padding of its own:
//   that draws a card inside the card.
//
//   placement defaults to 'top' with auto-flip to 'bottom' when there's
//   insufficient space above (handled by positionDropdown). showDelay
//   defaults to 200ms — long enough that brushing past a trigger doesn't
//   flash the card, short enough to feel responsive on deliberate hover.
//   hideDelay defaults to 80ms so the user can sweep from trigger into
//   the card without crossing a "dead zone" that closes the card mid-move.
//
//   tapAndFocus (default false) adds three trigger modes for touch and
//   keyboard reachability:
//     • keyboard focus opens the card immediately; blur closes it (via the
//       normal hideDelay so a focus→card-hover sweep doesn't flicker).
//     • click/tap toggles a STICKY open: a click while hover-open pins the
//       card instead of closing it (so a desktop click never feels like it
//       "closed" the card); a second click unpins and closes.
//     • while sticky, a fullscreen backdrop (same idiom as Popover's) closes
//       the card on outside tap — this is what makes tap-away work on touch
//       devices, where blur is unreliable. NOTE: while the backdrop is up it
//       swallows hover on other triggers; the user dismisses first, exactly
//       like Popover. The trigger's click stops propagation, so a HoverCard
//       inside a clickable row never fires the row's own click.
//   Keyboard access rides the caller's slot content: it must be natively
//   focusable (a `button {}` or Button). Tab reaches it (the wrapper, card,
//   and backdrop are all tabindex -1 — a single tab stop per trigger),
//   focusin opens the card, Enter/Space fire the button's native click
//   which bubbles here and toggles the pin, Escape dismisses.
//
// Behavior compatibility with pre-0.3 (hover-only consumers, tapAndFocus
// unset): hover open/close is unchanged; focus/click/blur handlers are
// no-ops; the trigger keeps its natural cursor and text-selection (the
// wrapper declares `cursor:` explicitly, which transfers pointer-affordance
// responsibility from the compiler's click-handler defaults to this
// component). One deliberate delta: Escape now dismisses an open card.
//
// Content constraint: the card body is intended for TEXT + read-only
// content. Focusable/interactive elements inside slot("content") are not
// part of the keyboard contract (the card is tabindex -1 and closes on the
// trigger's focus-out; a button inside the card is mouse-reachable but not
// Tab-reachable while the trigger holds focus).
//
// Caveat (web target):
//   positionDropdown anchors via `position: fixed`. If ANY ancestor of the
//   HoverCard has a non-`none` `transform`, `filter`, or `perspective` value,
//   browsers re-root fixed-positioned descendants against that ancestor (CSS
//   Transforms spec) and the card lands relative to that ancestor instead
//   of the viewport. If you hit clipping despite using HoverCard, audit
//   ancestors for `transform: translateY(...)` etc. on hover handlers.
//
//   Long-term fix: positionDropdown could physically reparent the card to
//   document.body. That's a bigger runtime change — out of scope here.

component HoverCard(
  placement: string = 'top',
  showDelay: number = 200,
  hideDelay: number = 80,
  tapAndFocus: boolean = false
) {
  @state {
    visible: false
    // Set by a click/tap (tapAndFocus mode): the card is pinned open and
    // ignores mouse-leave/blur until unpinned by a second click, a backdrop
    // tap, or Escape.
    sticky: false
  }

  @computed {
    // Pointer affordance only when the trigger is actually tappable.
    // Declaring `cursor:` explicitly also suppresses the compiler's blanket
    // click-handler cursor:pointer + user-select:none defaults, keeping the
    // trigger's text selectable and hover-only consumers visually unchanged.
    trigCursor: tapAndFocus ? 'pointer' : 'inherit'
  }

  @actions {
    showCard() {
      // clearDelay covers the "user hovers in, hovers out, hovers back in
      // within hideDelay" case — without it the hide fires after they've
      // already moved back over the trigger.
      clearDelay("hc-hide")
      delay("hc-show", showDelay) { visible = true }
    }
    hideCard() {
      clearDelay("hc-show")
      if !sticky {
        delay("hc-hide", hideDelay) { visible = false }
      }
    }
    // Called from the card's own mouse-enter so moving from trigger into
    // the card doesn't trip the trigger's mouse-leave → hideCard chain.
    keepOpen() {
      clearDelay("hc-hide")
    }

    // ── tapAndFocus mode ─────────────────────────────────────────────────
    // Keyboard focus shows immediately (no showDelay — a keyboard user has
    // already committed; the delay only exists to filter accidental hovers).
    // Bound to focus-in/focus-out (the BUBBLING variants): plain focus/blur
    // never bubble, so a wrapper listener would only fire for the wrapper
    // itself, never for the caller's button inside the slot.
    focusShow() {
      if !tapAndFocus { return }
      clearDelay("hc-hide")
      visible = true
    }
    blurHide() {
      if !tapAndFocus { return }
      clearDelay("hc-show")
      if !sticky {
        delay("hc-hide", hideDelay) { visible = false }
      }
    }
    // Click/tap sticky-toggle. stopPropagation keeps a HoverCard inside a
    // clickable row (table rows opening a detail view) from firing the row.
    // Keyboard Enter/Space arrive here as the slotted button's NATIVE click
    // (the explicit key-down handler below opts this wrapper out of the
    // compiler's kbActivate Enter/Space→click redirect, so the native
    // activation is the only firing — exactly one toggle per press).
    tapToggle(ev) {
      if !tapAndFocus { return }
      ev.stopPropagation()
      clearDelay("hc-show")
      clearDelay("hc-hide")
      if sticky {
        sticky = false
        visible = false
      } else {
        sticky = true
        visible = true
      }
    }
    // Backdrop + card clicks must NOT bubble in tapAndFocus mode: both
    // blocks are DOM descendants of the trigger's ancestors, so inside a
    // clickable row a bubbled click would fire the row's own handler
    // (navigate/open) the moment the user dismisses the card. (Popover has
    // the same structure but its consumers don't sit inside clickable rows,
    // so it never bit.) Gated on tapAndFocus so hover-only consumers keep
    // the pre-0.3 bubbling behavior.
    closeSticky(ev) {
      ev.stopPropagation()
      sticky = false
      visible = false
    }
    swallowCardTap(ev) {
      if !tapAndFocus { return }
      ev.stopPropagation()
    }
    // Escape dismisses from either the trigger (focused pill) or the card.
    // Also serves double duty: an explicit key-down handler suppresses the
    // compiler's kbActivate keydown redirect on these blocks (developer
    // takes responsibility) — without it, Enter/Space on focusable content
    // would be preventDefault-ed and re-routed to a synthetic click.
    dismissKey(event) {
      if event.key == "Escape" {
        if visible || sticky {
          event.stopPropagation()
          clearDelay("hc-show")
          clearDelay("hc-hide")
          sticky = false
          visible = false
        }
        return
      }
      if !tapAndFocus { return }
      // Keep the activation keys LOCAL. The keydown otherwise bubbles to an
      // ancestor's kbActivate listener (e.g. a clickable roster row), which
      // preventDefaults it — suppressing the trigger button's native click —
      // and fires a synthetic click on the ANCESTOR instead: Enter on the
      // pill navigated to the row's detail view instead of pinning the card.
      // stopPropagation on keydown does not affect the button's own native
      // activation (that's the un-prevented default), so exactly one
      // tapToggle still fires.
      if event.key == "Enter" || event.key == " " {
        event.stopPropagation()
      }
    }
  }

  // Outer wrap groups the trigger and card so `anchor: <placement>` on the
  // card resolves to the trigger (the previous sibling). Without this outer
  // block the two siblings would be at the component root, which the
  // compiler's emitChildren may not treat as a sibling pair for anchor
  // resolution. The outer wrap is inline-block so the component slots into
  // normal text flow next to siblings instead of stretching to its parent.
  block {
    inline: true

    // Trigger — wraps the user-supplied content with hover handlers.
    // tabindex "-1" keeps this wrapper OUT of the tab order (the caller's
    // native button is the single tab stop; without it the compiler's
    // kbActivate rule would add tabindex="0" and keyboard users would hit
    // two stops per trigger, only one of which works).
    block {
      tabindex: "-1"
      cursor: trigCursor
      on mouse-enter: showCard()
      on mouse-leave: hideCard()
      on focus-in: focusShow()
      on focus-out: blurHide()
      on click(event): tapToggle(event)
      on key-down(event): dismissKey(event)
      @slot("trigger")
    }

    // Card — `anchor: <placement>` invokes positionDropdown when visibility
    // flips true. positionDropdown sets `position: fixed`, computes top/left
    // from the previous sibling's getBoundingClientRect(), and auto-flips
    // above/below if there isn't enough space in the requested direction.
    // tabindex "-1" + explicit cursor: the card must never join the tab
    // order (tabbing into it would blur the trigger and hide the card WHILE
    // FOCUSED, dropping keyboard focus to document body), and its text must
    // stay selectable (the doc lists/details it exists to show are exactly
    // what users copy).
    block {
      visibility: visible
      anchor: placement
      tabindex: "-1"
      cursor: 'default'
      aria-live: "polite"
      on mouse-enter: keepOpen()
      on mouse-leave: hideCard()
      on click(event): swallowCardTap(event)
      on key-down(event): dismissKey(event)
      min-width: 240px
      max-width: 90vw
      padding: spacing.3
      background: semantic.surface
      border: borders.default
      border-radius: 12px
      shadow: elevation.floating
      z-index: 1000
      layout: vertical, gap: spacing.2
      @slot("content")
    }

    // Outside-tap backdrop — only while sticky (tapAndFocus mode). Same
    // idiom as Popover's: a fixed fullscreen sibling BELOW the card in
    // z-order; a click on it unpins and closes. tabindex "-1" so the
    // invisible backdrop never becomes a tab stop. Order matters: this
    // block MUST come AFTER the card so `anchor:` on the card resolves to
    // the trigger (the card's previous sibling), not to the backdrop.
    block {
      visibility: sticky
      tabindex: "-1"
      position: 'fixed'
      top: 0px
      left: 0px
      right: 0px
      bottom: 0px
      z-index: 990
      on click(event): closeSticky(event)
    }
  }
}
