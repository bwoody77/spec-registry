component Table(columns: array, rows: array, striped: boolean = false) {
  block {
    overflow: "auto"
    border: borders.default
    border-radius: 8px

    // Header
    block {
      layout: horizontal
      background: semantic.surface-raised
      border-bottom: borders.default

      each columns as col {
        // A column's `width` (a CSS length, "80px") pins its header and body
        // cells to that width: no grow, and the width is also the floor so a
        // tight row cannot shrink it. A column with no width keeps the 120px
        // floor and grows (spec#415). Header and body read the same fields,
        // so the two rows cannot drift apart.
        //
        // The sizing box carries no padding; the inner block does. A Spec
        // block is content-box on the web, so padding beside the width is
        // ADDED to it (an 80px column drew 104px), while iOS and Android
        // draw padding inside the frame. DataGrid keeps the same rule (its
        // "padding invariant").
        block {
          grow: col.width == null
          width: col.width ?? "auto"
          min-width: col.width ?? "120px"
          block {
            padding: spacing.3
            text(col.header) {
              style: type.label-sm-strong
              color: semantic.text-secondary
              text-transform: "uppercase"
              letter-spacing: "0.05em"
            }
          }
        }
      }
    }

    // Body rows
    each rows as row, rowIndex {
      block {
        layout: horizontal
        border-bottom: borders.default
        // Not surface-raised: that is the page's own white, so neither the
        // stripe nor the hover could be seen (spec#204).
        background: match striped {
          true -> match rowIndex % 2 {
            0 -> "transparent",
            _ -> semantic.surface-hover
          },
          _ -> "transparent"
        }
        on hover { background: semantic.interactive-bg }

        each columns as col {
          // Sized exactly as the header cell above.
          block {
            grow: col.width == null
            width: col.width ?? "auto"
            min-width: col.width ?? "120px"
            block {
              padding: spacing.3
              @slot("cell", col, row)
              text(row[col.key]) {
                style: type.body-md
                color: semantic.text-primary
              }
            }
          }
        }
      }
    }
  }
}
