component ActionSheet(
  open: boolean = false,
  title: text = "",
  actions: array = []
) {
  @state {
    showing: false
  }

  @actions {
    doOpen() {
      showing = true
      lockScroll()
    }
    doClose() {
      showing = false
      unlockScroll()
      emit("close")
    }
    selectAction(actionId) {
      emit("select", actionId)
      doClose()
    }
  }

  @watch {
    open: {
      match open {
        true -> doOpen(),
        _ -> doClose()
      }
    }
  }

  overlay(visible: showing, anchor: "screen", align: "bottom", backdrop: "scrim") {
    on dismiss: doClose()

    // The sheet. The overlay lays it out in a bottom-aligned flex row, where a
    // box with no width shrinks to its content: on a desktop window the sheet
    // was as narrow as its longest action and the title was clipped
    // (spec#202). It fills the width up to 420px, centered by the overlay.
    // Spec blocks are content-box, so the padding lives on an inner block and
    // stays inside the 100%: at 375px the sheet is the screen's width, with no
    // sideways scroll. The safe-area inset is the outer block's, below the
    // inner 8px.
    block {
      width: 100%
      max-width: 420px
      padding-bottom: "env(safe-area-inset-bottom)"

      block {
        padding: spacing.2
        layout: vertical, gap: 8px

        // Actions container
        block {
          background: semantic.surface
          border-radius: 14px
          overflow: "hidden"
          layout: vertical

          // Title. The padding is on a block: text() takes none, and the
          // compiler dropped it, so the title sat against the sheet's edge.
          block {
            visibility: title != ""
            padding: spacing.3
            layout: horizontal, justify: center
            text(title) {
              style: type.caption
              color: semantic.text-tertiary
              text-transform: "uppercase"
              letter-spacing: "0.05em"
            }
          }

          each actions as action {
            block {
              padding: spacing.3
              cursor: "pointer"
              layout: horizontal, align: center, justify: center
              border-top: borders.default
              on click: selectAction(action.id)
              on hover {
                background: semantic.surface-raised
              }

              text(action.label) {
                style: type.body-md
                color: match action.destructive {
                  true -> "rgb(239, 68, 68)",
                  _ -> semantic.accent
                }
              }
            }
          }
        }

        // Cancel button
        block {
          background: semantic.surface
          border-radius: 14px
          padding: spacing.3
          cursor: "pointer"
          layout: horizontal, align: center, justify: center
          on click: doClose()
          on hover {
            background: semantic.surface-raised
          }

          text("Cancel") {
            style: type.body-md-strong
            color: semantic.accent
          }
        }
      }
    }
  }
}
