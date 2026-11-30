// Progress — bar progress indicator with expression-based width.
//
// `label` is the bar's accessible name (aria-label), never drawn: a caller
// that wants visible text puts it beside the bar. The value is a percentage,
// clamped to 0-100 for both the fill and aria-valuenow (spec#203).
fn _progressPct(v: number) -> number {
  if v == null || isNaN(v) { return 0 }
  return min(max(v, 0), 100)
}

component Progress(value: number = 0, label: text = "") {
  @computed {
    pct: _progressPct(value)
  }

  block {
    height: 8px
    background: token.progress-trackBg
    border-radius: 4px
    overflow: hidden
    role: "progressbar"
    aria-label: label != "" ? label : null
    aria-valuemin: 0
    aria-valuemax: 100
    aria-valuenow: pct

    // Fill bar — width bound to the clamped value
    block {
      height: 8px
      width: "{pct}%"
      background: token.progress-fillBg
      border-radius: 4px
      transition: transition.fill
    }
  }
}
