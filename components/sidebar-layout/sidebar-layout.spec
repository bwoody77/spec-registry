component SidebarLayout(
  activeRoute: string = "",
  sections: array = [],
  items: array = [],
  breadcrumbSection: text = "",
  breadcrumbTitle: text = ""
) {
  @state {
    sidebarCollapsed: false
    commandPaletteOpen: false
  }

  // One root box that fills its parent: a component-level `layout:` has no
  // height, so in a fixed-height parent the layout took its content's height
  // and spilled out of it (spec#204). The command palette is inside it too.
  block {
    width: 100%
    height: 100%
    grow: true
    min-height: 0
    layout: horizontal

    // Left sidebar
    Sidebar(sections: sections, collapsed: sidebarCollapsed, activeItem: activeRoute) {
      on select(id): { emit("navigate", id) }
      on collapse(v): { sidebarCollapsed = v }
    }

    // Content area
    block {
      grow: true
      min-width: 0
      layout: vertical

      // Header bar with breadcrumb + command palette trigger
      block {
        layout: horizontal, align: center, justify: between
        padding: spacing.3
        border-bottom: borders.default

        Breadcrumb(items: [
          {id: "home", label: t("Home")},
          {id: activeRoute, label: breadcrumbSection},
          {id: activeRoute, label: breadcrumbTitle}
        ])

        block {
          layout: horizontal, gap: spacing.2
          // Button has no @children, so the icon is its `iconOnly` and the
          // label is the accessible name (an Icon child was dropped: spec#204).
          Button(label: t("Search"), iconOnly: "search", variant: "ghost") {
            on click: { commandPaletteOpen = true }
          }
        }
      }

      // Main content
      block {
        grow: true
        min-height: 0
        overflow: auto
        padding: spacing.4
        @children
      }
    }

    // Command palette overlay
    CommandPalette(open: commandPaletteOpen, commands: items) {
      on select(id): {
        commandPaletteOpen = false
        emit("navigate", id)
      }
      on close: { commandPaletteOpen = false }
    }
  }
}
