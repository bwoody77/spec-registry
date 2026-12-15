@extern { _registerChart } from "@spec/components/chart-utils.js"

fn _defaultColor(i: number) -> string {
  let colors = ['#6366f1', '#10b981', '#f59e0b', '#ef4444', '#3b82f6', '#8b5cf6', '#ec4899', '#14b8a6', '#f97316', '#84cc16']
  return colors[i % length(colors)]
}

fn resolveSeries(type: string, series: list, yKey: string, color: string, colors: list) -> list {
  if type == 'pie' || type == 'donut' { return [] }
  if series != null && length(series) > 0 {
    return series |> map((s, i) => {
      return {
        key: s.key,
        label: s.label ?? s.key,
        color: s.color ?? (colors?.[i] ?? _defaultColor(i)),
        dashed: s.dashed ?? false
      }
    })
  }
  let k = yKey ?? 'y'
  // Blank, not only null: the `color` prop's default is '', and a line with a
  // blank stroke is not drawn at all (spec#484).
  let c = color != null && color != '' ? color : _defaultColor(0)
  return [{ key: k, label: k, color: c, dashed: false }]
}

// The legend's color for slice i, and it MUST agree with the arc.
//
// This is the Spec-side twin of sliceColor() in chart-utils.ts; the precedence
// is stated there at length (colorKey, then a series color, then the
// positional palette, then the default — each falling through on a blank
// rather than painting a transparent wedge). A pie resolves no series, so the
// series step is the one rung this copy leaves out.
//
// It is a copy because a `fn` here cannot call the extern, and the two are
// held together by chart-slice-color.test.ts, which asserts this file's chain
// matches the TS one.
fn _sliceColor(d: object, i: number, colors: list, colorKey: string) -> string {
  if colorKey != null && colorKey != '' {
    let fromDatum = d[colorKey]
    if fromDatum != null && toString(fromDatum) != '' { return toString(fromDatum) }
  }
  return colors?.[i] ?? _defaultColor(i)
}

fn resolveSegmentMeta(data: list, colors: list, labelKey: string, colorKey: string) -> list {
  return data |> map((d, i) => {
    return {
      label: toString(d[labelKey] ?? i),
      color: _sliceColor(d, i, colors, colorKey)
    }
  })
}

component Chart(
  type: string = "line",
  data: array = [],
  series: array = [],
  xKey: string = "x",
  yKey: string = "y",
  labelKey: string = "label",
  valueKey: string = "value",
  color: string = "",
  colors: array = [],
  height: string = "300px",
  title: text = "",
  showLegend: boolean = true,
  showGrid: boolean = true,
  // `false` takes away the axis labels, the baseline and the grid lines, and
  // the margins that held them, so the line fills the box. With `showDots:
  // false` too, a line chart is a bare sparkline (spec#467).
  showAxes: boolean = true,
  // `false` takes the point dots off a line or area.
  showDots: boolean = true,
  showValues: boolean = false,
  yMin: number = null,
  yMax: number = null,
  connectNulls: boolean = false,
  colorKey: string = "",
  formatX: string = "",
  formatY: string = "",
  // N > 0 names exactly rows 0, N, 2N…, however close they sit (1 names every
  // bar; 6 of 24 hours names 12a 6a 12p 6p). 0 thins them to fit, as before.
  xLabelEvery: number = 0,
  // "ends" labels and rules only the bottom and the top of the y axis; "" the five
  // even steps, as before.
  yTicks: string = ""
) {
  @computed {
    isEmpty: data == null || data.length == 0
    isPie: type == "pie" || type == "donut"
    resolvedSeries: resolveSeries(type, series, yKey, color, colors)
    legendItems: isPie ? resolveSegmentMeta(data, colors, labelKey, colorKey) : resolvedSeries
    showLegendBar: showLegend && (isPie || resolvedSeries.length > 1)
    // The frame's colors, from the theme, so a dark theme draws dark grid
    // lines and labels (bwoody77/cf#303). The renderer draws the grid in the
    // border color at half strength, and keeps its old light grays for any
    // color it is not handed.
    ink: {
      grid: semantic.border,
      axis: semantic.border,
      label: semantic.text-muted,
      total: semantic.text-secondary,
      caption: semantic.text-tertiary,
      surface: semantic.surface
    }
  }

  block {
    layout: vertical, gap: spacing.2
    width: "100%"
    height: height

    // Title
    block {
      visibility: title != ""
      layout: horizontal, justify: center
      padding-bottom: spacing.1
      text(title) { style: type.label-md, color: semantic.text-primary }
    }

    // SVG canvas via mount factory
    block {
      grow: true
      visibility: isEmpty == false
      mount("ChartSVG") {
        type: type
        data: data
        series: resolvedSeries
        xKey: xKey
        labelKey: labelKey
        valueKey: valueKey
        showGrid: showGrid
        showAxes: showAxes
        showDots: showDots
        showValues: showValues
        yMin: yMin
        yMax: yMax
        connectNulls: connectNulls
        colorKey: colorKey
        // `colors` was NOT passed here, and that alone made the prop inert for
        // pie and donut however the renderer behaved: it had no way to see the
        // palette. Cartesian charts still fold `colors` into resolvedSeries
        // above and ignore this.
        colors: colors
        formatX: formatX
        formatY: formatY
        xLabelEvery: xLabelEvery
        yTicks: yTicks
        ink: ink
      }
    }

    // Empty state
    block {
      visibility: isEmpty
      grow: true
      layout: horizontal, justify: center, align: center
      text("No data") { style: type.body-md, color: semantic.text-tertiary }
    }

    // Legend
    block {
      visibility: showLegendBar
      layout: horizontal, justify: center, gap: spacing.3
      each legendItems as item {
        block {
          layout: horizontal, align: center, gap: spacing.1
          block {
            width: "10px"
            height: "10px"
            border-radius: radius.sm
            background: item.color
          }
          text(item.label) { style: type.caption, color: semantic.text-secondary }
        }
      }
    }
  }
}
