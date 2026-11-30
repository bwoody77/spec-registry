component TabLayout(
  activeRoute: string = "",
  items: array = []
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

    // Content (takes most of the space)
    block {
      grow: true
      min-height: 0
      overflow: auto
      @children
    }

    // Bottom tab bar
    block {
      layout: horizontal, justify: around, align: center
      padding: spacing.2
      padding-bottom: spacing.3
      background: semantic.surface
      border-top: borders.default

      each items as item {
        block {
          layout: vertical, align: center, gap: spacing.1
          on click: { emit("navigate", item.id) }

          Icon(name: item.icon, size: icon.md, color: activeRoute == item.id ? semantic.interactive : semantic.text-secondary)
          text(item.label) {
            style: type.caption
            color: activeRoute == item.id ? semantic.interactive : semantic.text-secondary
          }
        }
      }
    }
  }
}
