component HeaderLayout(
  activeRoute: string = "",
  sections: array = [],
  // Brand text at the left of the bar; nothing shows when it is empty.
  title: text = ""
) {
  // One root box that fills its parent: a component-level `layout:` has no
  // height, so in a fixed-height parent the layout took its content's height
  // and spilled out of it (spec#204).
  block {
    width: 100%
    height: 100%
    grow: true
    min-height: 0
    layout: vertical

    // Top header bar
    block {
      layout: horizontal, align: center, justify: between
      padding: spacing.3
      padding-left: spacing.4
      padding-right: spacing.4
      background: semantic.surface
      border-bottom: borders.default

      // Brand: the caller's title, nothing when it has none
      block {
        visibility: title != ""
        layout: horizontal, align: center, gap: spacing.3
        text(title) { style: type.heading-md }
      }

      // Nav items (horizontal) — show first-level sections as tabs
      block {
        layout: horizontal, gap: spacing.2
        each sections as section {
          block {
            layout: horizontal, gap: spacing.1
            each section.items as item {
              Button(label: item.label, variant: activeRoute == item.id ? "primary" : "ghost") {
                on click: { emit("navigate", item.id) }
              }
            }
          }
        }
      }
    }

    // Content
    block {
      grow: true
      min-height: 0
      overflow: auto
      padding: spacing.4
      @children
    }
  }
}
