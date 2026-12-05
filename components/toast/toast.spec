// Toast — a status message that dismisses itself after `duration` ms.
//
// The timer starts at mount (spec#202: it used to start only on a mouse-enter
// then mouse-leave, so a Toast nobody hovered never left) and starts over,
// with the full duration, when `message`, `severity` or `duration` changes.
// Hovering pauses it; leaving starts the full duration again. `duration: 0`
// never dismisses itself, after a hover either: only the close button (or the
// host) removes it. Each Toast keeps its own timer, and an unmounted one's
// timer is cleared with it, so a removed Toast never runs `on dismiss`.
component Toast(message: text, severity: string = "info", duration: number = 5000) {
  @state {
    hovered: false
  }

  @actions {
    startDismiss() {
      clearDelay("dismiss")
      if duration > 0 && !hovered {
        delay("dismiss", duration) { emit("dismiss") }
      }
    }
    pauseDismiss() {
      hovered = true
      clearDelay("dismiss")
    }
    resumeDismiss() {
      hovered = false
      startDismiss()
    }
  }

  @watch {
    message!: { startDismiss() }
    severity: { startDismiss() }
    duration: { startDismiss() }
  }

  block {
    layout: horizontal, gap: spacing.3, align: center
    padding: spacing.3
    border-radius: 8px
    shadow: elevation.floating
    min-width: 300px
    role: "status"
    aria-live: "polite"
    background: match severity {
      "success" -> "#f0fdf4",
      "error" -> "#fef2f2",
      "warning" -> "#fffbeb",
      _ -> "#eff6ff"
    }
    border: match severity {
      "success" -> "1px solid #bbf7d0",
      "error" -> "1px solid #fecaca",
      "warning" -> "1px solid #fde68a",
      _ -> "1px solid #bfdbfe"
    }
    on mouse-enter: pauseDismiss()
    on mouse-leave: resumeDismiss()

    // Severity icon
    text(match severity {
      "success" -> "✓",
      "error" -> "✕",
      "warning" -> "⚠",
      _ -> "ℹ"
    }) {
      style: type.label-md
      color: match severity {
        "success" -> "#16a34a",
        "error" -> "#dc2626",
        "warning" -> "#d97706",
        _ -> "#2563eb"
      }
    }

    // Message
    text(message) {
      style: type.body-md
      color: match severity {
        "success" -> "#166534",
        "error" -> "#991b1b",
        "warning" -> "#92400e",
        _ -> "#1e40af"
      }
      grow: true
    }

    // Dismiss button
    block {
      cursor: "pointer"
      padding: spacing.2
      min-width: 24px
      min-height: 24px
      layout: horizontal, justify: center, align: center
      aria-label: "Dismiss notification"
      on click: emit("dismiss")
      text("✕") {
        style: type.body-lg
        color: semantic.text-tertiary
      }
    }
  }
}

// ── ToastCard / ToastHost ───────────────────────────────────────────────────
// The fixed stack of toasts an app mounts once (spec#309). It is Vector's kit
// toast-kit, moved here so Vector and avento-apps' shell-client stop carrying
// their own copies. Its look is that kit's, unchanged, so the 69 Vector
// surfaces that mount it switch with nothing moving on screen.
//
// Unlike Toast above, the host times nothing: the app owns its list and its
// timers, and the host draws what it is given and reports what was clicked.
//
//   • pointer-events. The host is `none`; only a card opts back in, so the
//     gaps between cards and the host's own empty box never swallow a click
//     meant for the page under them.
//   • `liftAbove` raises the whole stack above a bottom-anchored bar or drawer
//     footer. DECLARED by the page, not measured: the page knows whether its
//     drawer is open, and measuring would need an @extern, which iOS lacks.
//   • `toasts` STACKS in a flex column, so a message that wraps to two lines
//     pushes the next card up instead of overlapping it.
//
// ── Two live regions instead of one conditional role ──────────────────────
// `role:` and `aria-live:` are literals (the parser puts them on the
// accessibility node), so `role: isError ? 'alert' : 'status'` cannot be
// written. Instead two announcers stay mounted with literal roles, and each
// says the first message of its channel: errors assertive (they interrupt:
// the user pressed a button and nothing happened), everything else polite. A
// live region inserted together with its text is announced unreliably; one
// that already exists and then changes is not. Never gate them with
// `visibility:`: that is `display: none`, and a hidden region says nothing.
//
// ── Saying the same words twice (repeat-announce) ─────────────────────────
// A region whose text does not change says nothing, and Spec writes the DOM
// once per frame, so a host that clears and sets in one action never shows
// the region empty. So, per region: words that arrive while it is empty, or
// within 100ms of it going empty, hold it empty first and are set 100ms
// later. Words replacing other words are set at once. Only the announcers
// wait; the cards draw at once.
//
// A HOST still has to clear first to repeat itself: a signal set to the value
// it already holds notifies nobody. Write `toastMsg = ''` on the line before
// `toastMsg = msg`. A `toasts:` host empties that slot and fills it again.

// One card. A stack renders it under `each`; the per-severity colours are
// @computed, which is per component, not per iteration, which is why this is
// a component and not a block inside the loop.
component ToastCard(
  message: text = '',
  detail: text = '',
  severity: string = 'info',
  actionLabel: text = '',
  actionIcon: string = '',
) {
  @computed {
    hasAction: actionLabel != ''
    // An optional second line ("Billed 12 memberships" / "Credit model:
    // prorated"), smaller, in the same tone.
    hasDetail: detail != ''

    // 'info' is the neutral blue with the info icon, never the success check:
    // a notice that says nothing happened must not read as an outcome.
    toneBg: match severity {
      'success' -> semantic.success-bg,
      'error'   -> semantic.destructive-bg,
      'warning' -> semantic.warning-bg,
      _ -> semantic.interactive-bg
    }
    toneBorder: match severity {
      'success' -> '1px solid #10b981',
      'error'   -> '1px solid #dc2626',
      'warning' -> borders.warning,
      _ -> '1px solid #3fa1ff'
    }
    toneFg: match severity {
      'success' -> semantic.success-text,
      'error'   -> semantic.destructive-text,
      'warning' -> semantic.warning-text,
      _ -> semantic.interactive-text
    }
    // alert-triangle, not 'x', for an error: an 'x' status icon looked like
    // the dismiss ✕ at the other end of the card, and people clicked it.
    toneIcon: match severity {
      'success' -> 'check',
      'error'   -> 'alert-triangle',
      'warning' -> 'alert-triangle',
      _ -> 'info'
    }
  }

  block {
    // Opt back in: the host is pointer-events:none.
    pointer-events: 'auto'
    data-toast: '1'
    // The tone, for a test to read: a warning and a success differ only in paint.
    data-severity: severity
    padding-y: 12px
    padding-x: 16px
    border-radius: 10px
    background: toneBg
    border: toneBorder
    shadow: '0 12px 24px rgba(14,22,38,0.16), 0 4px 8px rgba(14,22,38,0.08)'
    layout: horizontal, gap: 12px, align: center

    Icon(name: toneIcon, size: 16, color: toneFg)
    block {
      layout: vertical, gap: 2px
      grow: true
      text(message) {
        color: toneFg
        style: type.body-sm-strong
      }
      text(detail) {
        visibility: hasDetail
        color: toneFg
        style: type.label-xs
      }
    }
    block {
      visibility: hasAction
      Button(label: actionLabel, iconLeft: actionIcon, variant: 'secondary', size: 'sm') {
        on click: emit("action")
      }
    }
    Button(label: 'Dismiss', iconOnly: 'x', variant: 'ghost', size: 'sm') {
      on click: emit("dismiss")
    }
  }
}

// Pass EITHER `message` (+ detail / severity / actionLabel / actionIcon) for
// one toast at a time, OR `toasts` for a page that can show several. A single
// message becomes a one-item stack with id 'single', so there is one render
// path.
//
// `toasts` items: { id, message, detail, severity, actionLabel, actionIcon }.
// `id` keys the stack and is the payload of `dismiss` and `action`, so the
// page knows which card was hit: `on dismiss(id): …`.
//
// `anchor`: 'right' (default) | 'left' | 'wide'. 'left' is for a page whose
// bottom right is taken (a confirm popover); 'wide' is the phone treatment,
// both edges 16px in, since a 320px card pinned right looks wrong there.
// `liftAbove`: px of bottom bar to clear; the stack sits that far plus 24px up.
component ToastHost(
  message: text = '',
  detail: text = '',
  severity: string = 'info',
  toasts: array = [],
  liftAbove: number = 0,
  anchor: string = 'right',
  actionLabel: text = '',
  actionIcon: string = '',
) {
  @state {
    // What each announcer says. Reached only through the watches below.
    thAssertiveSaid: ''
    thPoliteSaid: ''
    // True for 100ms after that region went empty: the page may not have
    // drawn the empty region yet, so words arriving now wait until it has.
    thAssertiveJustEmptied: false
    thPoliteJustEmptied: false
  }

  // Immediate (`!:`), so a host mounted with a toast already set says it.
  @watch {
    assertiveText!: {
      if assertiveText == '' || thAssertiveJustEmptied {
        thAssertiveSaid = ''
        thAssertiveJustEmptied = true
        delay("toastAssertiveRefill", 100) {
          thAssertiveJustEmptied = false
          thAssertiveSaid = assertiveText
        }
      } else {
        thAssertiveSaid = assertiveText
      }
    }
    politeText!: {
      if politeText == '' || thPoliteJustEmptied {
        thPoliteSaid = ''
        thPoliteJustEmptied = true
        delay("toastPoliteRefill", 100) {
          thPoliteJustEmptied = false
          thPoliteSaid = politeText
        }
      } else {
        thPoliteSaid = politeText
      }
    }
  }

  @computed {
    items: message != ''
      ? [{ id: 'single', message: message, detail: detail, severity: severity,
           actionLabel: actionLabel, actionIcon: actionIcon }]
      : toasts

    // Announce the first of each channel.
    errorItems:  items |> filter(t => t.severity == 'error')
    politeItems: items |> filter(t => t.severity != 'error')
    assertiveText: errorItems.length  > 0 ? errorItems[0].message  : ''
    politeText:    politeItems.length > 0 ? politeItems[0].message : ''

    bottomOffset: liftAbove > 0 ? ((liftAbove + 24) + 'px') : '24px'

    // 'wide' pins both edges so the stack fills the width; the other two pin
    // one edge and let the box shrink to its widest card.
    hostRight: match anchor {
      'left' -> 'auto',
      'wide' -> '16px',
      _ -> '24px'
    }
    hostLeft: match anchor {
      'left' -> '24px',
      'wide' -> '16px',
      _ -> 'auto'
    }
  }

  block {
    data-toast-host: '1'
    position: 'fixed'
    left: hostLeft
    right: hostRight
    bottom: bottomOffset
    // A literal: `z-index:` is read at compile time, so a prop there is not a
    // style. 100 is the toast layer, above page chrome and drawers, under modals.
    z-index: 100
    // The host itself is never a click target; see pointer-events above.
    pointer-events: 'none'
    // No `align:`: it takes a literal keyword only. The anchor's left/right
    // does the work: a shrink-to-fit box for 'left'/'right', full width 'wide'.
    layout: vertical, gap: 8px

    // ── Announcers: permanently mounted, no `visibility:` on purpose ─────
    block {
      position: 'absolute'
      width: 1px
      height: 1px
      padding: 0px
      margin: -1px
      overflow: 'hidden'
      white-space: 'nowrap'
      border: 'none'
      aria-live: 'assertive'
      role: 'alert'
      text(thAssertiveSaid)
    }
    block {
      position: 'absolute'
      width: 1px
      height: 1px
      padding: 0px
      margin: -1px
      overflow: 'hidden'
      white-space: 'nowrap'
      border: 'none'
      aria-live: 'polite'
      role: 'status'
      text(thPoliteSaid)
    }

    // ── The stack ───────────────────────────────────────────────────────
    each items as t (t.id) {
      ToastCard(
        message: t.message,
        detail: t.detail,
        severity: t.severity,
        actionLabel: t.actionLabel,
        actionIcon: t.actionIcon,
      ) {
        on dismiss: emit("dismiss", t.id)
        on action:  emit("action", t.id)
      }
    }
  }
}
