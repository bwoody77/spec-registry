component Stack(direction: string = "vertical", gap: string = "0", align: string = "stretch", justify: string = "start", wrap: boolean = false) {
  // `gap:`, `align:` and `justify:` take expressions, but `wrap` is only a
  // bare flag in the `layout:` list, so each direction has a wrapping and a
  // non-wrapping arm. Every arm carries the same gap, align and justify, so a
  // change of direction or wrap keeps them (spec#204: all four props were
  // declared and never applied).

  // Vertical layout
  block {
    visibility: direction == "vertical" && wrap == false
    layout: vertical, gap: gap, align: align, justify: justify
    @children
  }
  block {
    visibility: direction == "vertical" && wrap == true
    layout: vertical, gap: gap, align: align, justify: justify, wrap
    @children
  }

  // Horizontal layout
  block {
    visibility: direction == "horizontal" && wrap == false
    layout: horizontal, gap: gap, align: align, justify: justify
    @children
  }
  block {
    visibility: direction == "horizontal" && wrap == true
    layout: horizontal, gap: gap, align: align, justify: justify, wrap
    @children
  }
}
