component Snackbar(
  open: boolean = false,
  message: text = "",
  duration: number = 4000,
  actionLabel: text = "",
  // false: no ×, for a bar that only its action or its timer ends.
  dismissible: boolean = true,
  // "start" | "center": where the bar sits on a screen wider than its 560px.
  align: string = "start",
  // Pixels to leave free under the bar's usual place: the height of an app's own
  // tab bar, so the bar shows over the page and the tabs stay in reach.
  above: number = 0
) {
  @state {
    showing: false
  }

  @computed {
    hasAction: actionLabel != ""
    // A button's touch box reaches past its glyph, so the bar's end padding is
    // smaller beside one: the × keeps its place, 16px from the edge.
    endPadding: dismissible || hasAction ? "6px" : "16px"
    place: align == "center" ? "center" : "start"
    edge: "{16 + above}px"
  }

  @actions {
    doOpen() {
      showing = true
      if duration > 0 {
        delay("auto-close", duration) { doClose() }
      }
    }
    doClose() {
      showing = false
      emit("close")
    }
    doAction() {
      emit("action")
      doClose()
    }
  }

  @watch {
    open: {
      match open {
        true -> doOpen()
        _ -> doClose()
      }
    }
  }

  // The live region is always there and empty while the bar is hidden: one that
  // appears together with its text is announced unreliably.
  block {
    role: "status"
    aria-live: "polite"
    position: "fixed"
    bottom: edge
    left: 16px
    right: 16px
    z-index: 1100

    block {
      visibility: showing == true
      padding-bottom: env(safe-area-inset-bottom)
      layout: horizontal, justify: place

      // 2px around the 44px touch boxes: the bar is the 48px high it would be
      // around its text, and the message carries its own 12px.
      block {
        grow: true
        min-width: 0px
        max-width: 560px
        min-height: 48px
        padding-left: spacing.4
        padding-right: endPadding
        padding-y: 2px
        background: "rgb(30, 30, 30)"
        border-radius: 8px
        shadow: elevation.floating
        layout: horizontal, align: center, gap: 4px
        on swipe-right: doClose()

        block {
          grow: true
          min-width: 0px
          padding-y: 10px
          text(message) {
            color: "white"
            style: type.body-sm
          }
        }

        // White, not the theme's accent: the ground is this dark in every theme.
        // The 44px button is the touch box and stays transparent; the block
        // inside it draws the outline, 32px high, so the bar keeps space above
        // and below it and the label reads as a button (spec#550).
        button {
          visibility: hasAction
          type: "button"
          min-width: 44px
          min-height: 44px
          padding: 0px
          border: "none"
          background: "transparent"
          cursor: "pointer"
          layout: horizontal, align: center, justify: center
          on click: doAction()

          block {
            min-height: 32px
            padding-x: 12px
            border: "1px solid rgba(255, 255, 255, 0.5)"
            border-radius: 8px
            layout: horizontal, align: center, justify: center
            on hover {
              background: "rgba(255, 255, 255, 0.1)"
            }

            text(actionLabel) {
              color: "white"
              style: type.label-md-strong
            }
          }
        }

        button {
          visibility: dismissible
          type: "button"
          aria-label: "Close"
          min-width: 44px
          min-height: 44px
          padding: 0px
          border: "none"
          border-radius: 22px
          background: "transparent"
          cursor: "pointer"
          layout: horizontal, align: center, justify: center
          on click: doClose()
          on hover {
            background: "rgba(255, 255, 255, 0.1)"
          }

          text("\u00D7") {
            color: "rgba(255, 255, 255, 0.7)"
          }
        }
      }
    }
  }
}
