component ConfirmDialog(open: boolean = false, title: text = "Confirm", message: text = "", confirmLabel: text = "Confirm", cancelLabel: text = "Cancel", destructive: boolean = false, loading: boolean = false, loadingLabel: text = "", ariaLabel: text = "", largeButtons: boolean = false) {
  @state {
    showing: false
  }

  @computed {
    // The accessible name. A fixed "Confirm dialog" told a screen-reader user
    // nothing about what this one asks, so prefer the caller's label, then the
    // visible title (Vector I-2852, as Modal does).
    label: ariaLabel != "" ? ariaLabel : (title != "" ? title : t("Confirm"))
    // While `loading`, both buttons are disabled, so the focus trap holds focus
    // on this panel (Vector I-2859) and a screen reader announces it by name;
    // aria-busy makes that announcement say a request is running. Absent, not
    // "false", when idle (Button's aria-pressed idiom).
    busy: loading ? true : null
    // `largeButtons` (I-9542): Cancel and the confirm share the row in two
    // equal halves, each an lg Button that fills its half and, below 768px,
    // takes taps in a 44px-tall box (Button's `touch`). Off, the row is the
    // two md buttons at the right it has always been.
    rowJustify: largeButtons ? "start" : "end"
    buttonSize: largeButtons ? "lg" : "md"
    // The large row's edges are the title's and message's (only its top
    // margin stays); the small row keeps spacing.2 on every side.
    rowSide: largeButtons ? "0px" : spacing.2
  }

  @actions {
    doOpen() {
      if showing { return }
      showing = true
      lockScroll()
      trapFocus()
    }
    doClose() {
      if !showing { return }
      showing = false
      unlockScroll()
      releaseFocus()
    }
    // While `loading`, the caller owns the close: it sets loading in its
    // `on confirm` handler and closes the dialog through `open` when its
    // request ends. Without loading the dialog closes itself, as it always has.
    confirm() {
      if loading { return }
      emit("confirm")
      if loading { return }
      doClose()
    }
    cancel() {
      if loading { return }
      emit("cancel")
      doClose()
    }
  }

  // IMMEDIATE (`open!:`): it must also run at construction with the value the
  // caller passed. A plain watch fires on a CHANGE, so a dialog built with
  // `open` already true (inside a `match` arm or a `visibility:` gate, or by a
  // deep link) never opened, and its trigger then did nothing (spec#468).
  // modal.spec and drawer.spec carry the same watch.
  @watch {
    open!: {
      match open {
        true -> doOpen()
        _ -> doClose()
      }
    }
  }

  overlay(visible: showing, anchor: "screen", align: "center", backdrop: "scrim") {
    on dismiss: cancel()

    // The padding is on a box inside the panel, so `max-width: 95vw` holds
    // the whole panel in an app without a global `box-sizing: border-box`
    // (ParFlight, I-9542): with the padding on the panel itself, a phone's
    // panel was 95vw plus its padding, edge to edge on a 390px screen. Under
    // border-box (Vector, the showcase) it draws exactly as before.
    block {
      width: 440px
      max-width: 95vw
      background: semantic.surface
      border-radius: 12px
      shadow: elevation.floating
      role: "dialog"
      aria-label: label
      aria-busy: busy

      block {
        padding: spacing.5
        layout: vertical, gap: spacing.3

        // Title
        text(title) {
          style: type.heading-xs
          color: semantic.text-primary
        }

        // Message
        text(message) {
          style: type.body-md
          color: semantic.text-secondary
        }

        // Actions. Each button sits in a box that grows to an equal share of
        // the row when `largeButtons` is on; off, the boxes are as wide as
        // their buttons and the row packs them at the right.
        block {
          layout: horizontal, justify: rowJustify, gap: spacing.2
          margin: spacing.2
          margin-left: rowSide
          margin-right: rowSide
          margin-bottom: rowSide

          block {
            grow: largeButtons
            Button(label: cancelLabel, variant: "secondary", disabled: loading, size: buttonSize, fullWidth: largeButtons, touch: largeButtons) {
              on click: cancel()
            }
          }

          // Non-destructive confirm
          block {
            visibility: destructive == false
            grow: largeButtons
            Button(label: confirmLabel, variant: "primary", loading: loading, loadingLabel: loadingLabel, size: buttonSize, fullWidth: largeButtons, touch: largeButtons) {
              on click: confirm()
            }
          }

          // Destructive confirm
          block {
            visibility: destructive == true
            grow: largeButtons
            Button(label: confirmLabel, variant: "destructive", loading: loading, loadingLabel: loadingLabel, size: buttonSize, fullWidth: largeButtons, touch: largeButtons) {
              on click: confirm()
            }
          }
        }
      }
    }
  }
}
