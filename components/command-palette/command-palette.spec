// CommandPalette — a searchable list of commands in a centered overlay.
//
// The host opens it (`open`) and closes it on `on close`; there is no global
// key binding (a `shortcut` is a label only). Focus lands in the search field,
// which filters by a case-insensitive match on the label.
//
// Keys (spec#202), read from TextInput's `keydown`: ArrowDown / ArrowUp move
// the highlight one row, stopping at the first and last rows; Enter runs
// `on select(id)` with the highlighted command. Escape is the overlay's own
// `on dismiss`. Only the three keys it consumes cancel their default.
//
// Groups: a command's `group` puts it under a header. Commands with no group
// come first with no header, then each group in the order of its first
// command in `commands`, so a list that mixes groups still shows one header
// per group. `rows` is that order, and the highlight, `maxResults` and Enter
// all count in it; a header is part of its row, never a row of its own.
component CommandPalette(commands: array = [], open: boolean = false, placeholder: text = "Type a command...", maxResults: number = 50) {
  @state {
    query: ""
    highlightIndex: 0
  }

  @computed {
    filtered: query != "" ? commands.filter(c => c.label.toLowerCase().includes(query.toLowerCase())) : commands
    // Rank: -1 for no group, else the index of the group's first command in
    // `commands`. The position breaks ties, so the order holds without
    // leaning on a stable sort.
    ranked: filtered |> map((c, i) => {
      cmd: c,
      rank: c.group == null || c.group == "" ? -1 : commands.findIndex(d => d.group == c.group),
      pos: i
    }) |> sort((a, b) => a.rank != b.rank ? a.rank - b.rank : a.pos - b.pos)
    shown: ranked.length > maxResults ? ranked.slice(0, maxResults) : ranked
    rows: shown |> map((r, i) => {
      cmd: r.cmd,
      header: r.rank >= 0 && (i == 0 || shown[i - 1].rank != r.rank)
    })
    hasResults: rows.length > 0
  }

  @actions {
    setQuery(v) {
      query = v
      highlightIndex = 0
    }
    // TextInput's `keydown` is a component event, and the compiler adds its
    // automatic preventDefault only to a DOM `key-down` handler, so each key
    // this consumes cancels its own default: the caret jumping to an end of
    // the search text, and Enter submitting a form around the palette. Every
    // other key (Escape included, for the overlay) is left alone.
    onKey(e) {
      if e.key == "ArrowDown" {
        e.preventDefault()
        moveHighlight(1)
      } else if e.key == "ArrowUp" {
        e.preventDefault()
        moveHighlight(-1)
      } else if e.key == "Enter" {
        e.preventDefault()
        selectHighlighted()
      }
    }
    // Stops at the ends: no wrap, unlike Autocomplete's list.
    moveHighlight(delta) {
      let last = rows.length - 1
      let next = highlightIndex + delta
      highlightIndex = next < 0 || last < 0 ? 0 : (next > last ? last : next)
    }
    selectHighlighted() {
      if !hasResults { return }
      let i = highlightIndex > rows.length - 1 ? rows.length - 1 : highlightIndex
      selectItem(rows[i].cmd.id)
    }
    selectItem(id) {
      emit("select", id)
      query = ""
      highlightIndex = 0
    }
    dismiss() {
      emit("close")
      query = ""
      highlightIndex = 0
    }
  }

  // A host that closes the palette itself (not through Escape or a pick)
  // still gets an empty search and the first row on the next open.
  @watch {
    open: {
      if open {
        query = ""
        highlightIndex = 0
      }
    }
  }

  overlay(visible: open, anchor: "screen", align: "center", backdrop: "scrim") {
    on dismiss: dismiss()

    // Dialog panel
    block {
      width: 560px
      max-width: 90vw
      max-height: 480px
      background: semantic.surface
      border: borders.default
      border-radius: 12px
      shadow: elevation.floating
      overflow: hidden
      layout: vertical

      // Search input
      block {
        padding: spacing.3
        border-bottom: borders.default

        TextInput(placeholder: placeholder, ariaLabel: "Search", value: query) {
          on change(v): setQuery(v)
          on keydown(e): onKey(e)
        }
      }

      // Results list
      block {
        overflow: auto
        max-height: 360px
        layout: vertical

        block {
          visibility: hasResults
          layout: vertical

          each rows as row, idx {
            // Group header: drawn above the first row of each group, inside
            // the row's own iteration, so it is never a row of its own.
            block {
              visibility: row.header
              padding: spacing.2
              padding-left: spacing.3
              text(row.header ? row.cmd.group : "") {
                style: type.label-sm-strong
                color: semantic.text-tertiary
                letter-spacing: '0.06em'
              }
            }

            block {
              layout: horizontal, justify: between, align: center
              padding: spacing.3
              cursor: "pointer"
              // surface-hover, not surface-raised: raised is #fff on the
              // panel's #f8fafc, a highlight nobody could see.
              background: idx == highlightIndex ? semantic.surface-hover : "transparent"
              scroll-to: idx == highlightIndex
              on hover { background: semantic.surface-hover }
              on click: selectItem(row.cmd.id)

              block {
                layout: vertical, gap: spacing.1
                text(row.cmd.label) { style: type.body-md, color: semantic.text-primary }
                block {
                  visibility: row.cmd.description != null && row.cmd.description != ""
                  text(row.cmd.description) { style: type.caption, color: semantic.text-tertiary }
                }
              }

              // Shortcut badge: a label only, no key binding.
              block {
                visibility: row.cmd.shortcut != null && row.cmd.shortcut != ""
                padding: spacing.1
                background: semantic.surface-raised
                border: borders.default
                border-radius: radius.sm
                text(row.cmd.shortcut) { style: type.caption, color: semantic.text-secondary }
              }
            }
          }
        }

        // Empty state
        block {
          visibility: hasResults == false && query != ""
          padding: spacing.4
          layout: horizontal, justify: center
          text("No matching commands") { style: type.body-md, color: semantic.text-tertiary }
        }
      }
    }
  }
}
