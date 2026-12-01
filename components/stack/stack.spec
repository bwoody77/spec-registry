component Stack(direction: string = "vertical", gap: string = "0", align: string = "stretch", justify: string = "start", wrap: boolean = false) {
  // One block, so the caller's children mount once and a change of any prop
  // restyles the same element (spec#214). It used to be four visibility-gated
  // arms, one per direction and wrap, because `wrap` was only a bare flag and
  // the direction only a keyword; every arm mounted the children, so each
  // Stack carried three hidden copies of its inputs and ids.
  // "horizontal" is a row; any other direction is a column.
  block {
    layout: (direction), gap: gap, align: align, justify: justify, wrap: wrap
    @children
  }
}
