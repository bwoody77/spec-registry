// Gantt — a task tree on the left and its bars on a day axis on the right, with
// links between bars, a baseline under a moved one, a now-line, a dated marker
// and drag.
//
// Data in, events out, like DataGrid: it computes no schedule. Pure Spec, so
// the web, iOS and Android compile the same component. Built from two grids
// Vector draws by hand: its desktop schedule grid (day columns, drag) and its
// phone timeline (one pane that scrolls both ways under a pinned column).
//
// TIME is any number that grows: epoch milliseconds, minutes, hours. The
// component never formats one, so it needs no time zone; the words (a day's
// label, a bar's `when`) come from the caller.
//
// THE AXIS IS WORKING TIME. Each day column covers that day's open hours only,
// `from` to `to`, so a job that stops at 17:00 and goes on at 08:00 is one
// unbroken bar. A `closed` day is a narrow shaded column. For a plain calendar
// Gantt, give every day its 24 hours and close none.
//
// `days`   [{ key, label, band, from, to, closed }], in order. `band` is the week
//          or month over the day ("December 14 to 20"): days side by side that
//          share one sit under one label. No day with a band, no such row.
// `rows`   a tree in display order, a parent before its children:
//          { id, parentId, num, title, start, end, state, ... }
//            state      'planned' (default) · 'done' · 'late' · 'held'
//            workedTo   the bar is darker from its start to this time
//            pinned     a solid edge at the start: it was told not to start before
//            baseStart, baseEnd   a thin bar under it: where the plan had it
//            barText    short text on the bar, dropped when the bar is too narrow
//            when       its dates in words: said after the name, on the bar and
//                       on the row (and on a summary's row, when it has one)
//            ariaLabel  the bar's whole name, when num + title + when is not enough
//            meta       the second line of a `compact` row
//            tag        a small outlined word after the title
//            fixed      this bar does not drag
//            bars       a list of bars ({ id, start, end, ... }) instead of one:
//                       a person's row holding each of their tasks. Bars that
//                       overlap split into lanes, with the overlap outlined.
//          A row other rows name as `parentId` is a summary: it folds, and its
//          bar spans its children.
// `links`  [{ from, to }] by bar id: an arrow from one's end to the next's start
// `columns` the rail's columns after the title: [{ key, label, width, align,
//          mono, tagKey }]; a row holds each text under `key`. Not in `compact`.
// `marker` { at, label }: a dotted line, such as a promised date; its label
//          gets a strip of its own under the day names
// `ghost`  { rowId, start, end }: a dashed outline, such as where a refused drop was
//
// DRAG needs `movable` (and `resizable` for the right edge). A bar moves by whole
// days and keeps its time of day; with `snap` it lands on steps that long, counted
// from the day's opening. It keeps its working length, stays on the axis, and
// emits `change`; the bar then sits where `rows` says, so a caller that refuses a
// drop changes nothing and it goes back. Without `movable` nothing drags, and
// neither does a done bar, or one that runs past the axis: its length is not known
// here.
//
// The tab stop for a task is its row; its bar is a second, pointer target,
// except on a row of many `bars`, where each bar is the only way in.
//
// Emits: select(id) · fold({ id, folded }) · change({ id, start, end })

fn gntAxis(days: any, dayWidth: number, closedWidth: number) -> list {
  let out = []
  let x = 0
  if !isList(days) { return out }
  for d in days {
    let shut = d.closed == true
    let w = shut ? closedWidth : dayWidth
    push(out, {
      key: d.key, label: shut ? '' : (d.label ?? ''), closed: shut,
      from: d.from, to: d.to, x: x, w: w,
      leftCss: x + 'px', widthCss: w + 'px'
    })
    x = x + w
  }
  return out
}

fn gntAxisWidth(axis: list) -> number {
  let w = 0
  for d in axis { w = w + d.w }
  return w
}

// The weeks or months over the days: neighbours that share a `band` are one.
fn gntBands(days: any, axis: list) -> list {
  let out = []
  if !isList(days) { return out }
  for d, i in days {
    let label = '' + (d.band ?? '')
    let n = length(out)
    let w = axis[i].w
    if n > 0 && out[n - 1].label == label {
      let was = out[n - 1].w
      out[n - 1] = { key: out[n - 1].key, label: label, w: was + w, widthCss: (was + w) + 'px' }
    } else {
      push(out, { key: 'band' + i, label: label, w: w, widthCss: w + 'px' })
    }
  }
  return out |> some(b => b.label != '') ? out : []
}

fn gntEnd(axis: list) -> number {
  return length(axis) == 0 ? 0 : axis[length(axis) - 1].to
}

// Whether any of a stretch is on the axis.
fn gntOn(axis: list, start: any, end: any) -> boolean {
  if start == null || end == null || length(axis) == 0 { return false }
  let first = axis[0].from
  let last = gntEnd(axis)
  return start < end ? end > first && start < last : start >= first && start <= last
}

// Where a time sits. Before a day opens is its left edge; after it closes is its
// right one, which is the next day's left edge.
fn gntX(axis: list, t: number) -> number {
  let x = 0
  for d in axis {
    if t <= d.from { return d.x }
    if t < d.to { return d.x + d.w * (t - d.from) / (d.to - d.from) }
    x = d.x + d.w
  }
  return x
}

// Working time from the start of the axis to `t`; closed days count nothing.
fn gntWork(axis: list, t: number) -> number {
  let sum = 0
  for d in axis {
    if d.closed != true && t > d.from { sum = sum + min(t, d.to) - d.from }
  }
  return sum
}

// The time that much working time in. On a day's boundary an end is that day's
// closing and a start is the next open day's opening.
fn gntAtWork(axis: list, work: number, isEnd: boolean) -> number {
  let left = max(0, work)
  let last = 0
  for d in axis {
    if d.closed != true {
      let span = d.to - d.from
      if left < span || (isEnd && left == span) { return d.from + left }
      left = left - span
      last = d.to
    }
  }
  return last
}

// The time under an x, on a step of `snap` from the day's opening.
fn gntTime(axis: list, x: number, snap: number, isEnd: boolean) -> number {
  let last = 0
  for d in axis {
    if d.closed != true {
      if x < d.x + d.w || (isEnd && x == d.x + d.w) {
        let off = max(0, x - d.x) / d.w * (d.to - d.from)
        let t = min(d.from + round(off / snap) * snap, d.to)
        if isEnd || t < d.to { return t }
      }
      last = d.to
    }
  }
  return last
}

// The open day nearest an x, at the time of day `t` has. `least` is the time it
// has to come after, null for none.
fn gntDayTime(axis: list, t: number, x: number, isEnd: boolean, least: any) -> number {
  let off = -1
  for d in axis {
    let inside = isEnd ? t > d.from && t <= d.to : t >= d.from && t < d.to
    if d.closed != true && inside { off = t - d.from }
  }
  let best = t
  let gap = -1
  for d in axis {
    let span = d.to - d.from
    let into = off < 0 ? (isEnd ? span : 0) : min(off, span)
    let at = d.from + into
    let away = abs(d.x + d.w * into / span - x)
    if d.closed != true && (least == null || at > least) && (gap < 0 || away < gap) {
      best = at
      gap = away
    }
  }
  return best
}

// A bar dragged `dx` px: it keeps its working length and stays on the axis.
fn gntMoved(axis: list, start: number, end: number, dx: number, snap: number) -> map {
  let x = gntX(axis, start) + dx
  let s = snap > 0 ? gntTime(axis, x, snap, false) : gntDayTime(axis, start, x, false, null)
  let len = gntWork(axis, end) - gntWork(axis, start)
  let room = gntWork(axis, gntEnd(axis)) - len
  if gntWork(axis, s) > room { s = gntAtWork(axis, room, false) }
  return { start: s, end: gntAtWork(axis, gntWork(axis, s) + len, true) }
}

// The right edge dragged `dx` px. A bar never gets shorter than one step.
fn gntResized(axis: list, start: number, end: number, dx: number, snap: number) -> map {
  let x = gntX(axis, end) + dx
  if snap <= 0 { return { start: start, end: gntDayTime(axis, end, x, true, start) } }
  let least = gntAtWork(axis, gntWork(axis, start) + snap, true)
  return { start: start, end: max(gntTime(axis, x, snap, true), least) }
}

// The rows on screen: folded branches out, each with its place and, for a
// summary, the span of its children.
fn gntRows(rows: any, folded: list, rowH: number, groupH: number) -> list {
  let out = []
  if !isList(rows) { return out }
  let parent = {}
  let isGroup = {}
  let lo = {}
  let hi = {}
  for r in rows {
    let p = '' + (r.parentId ?? '')
    parent['' + r.id] = p
    if p != '' { isGroup[p] = true }
  }
  for r in rows {
    if r.start != null && r.end != null {
      let up = parent['' + r.id] ?? ''
      for i in range(0, 12) {
        if up != '' {
          if lo[up] == null || r.start < lo[up] { lo[up] = r.start }
          if hi[up] == null || r.end > hi[up] { hi[up] = r.end }
          up = parent[up] ?? ''
        }
      }
    }
  }
  let hidden = {}
  let depth = {}
  let y = 0
  for r in rows {
    let id = '' + r.id
    let p = parent[id] ?? ''
    let group = isGroup[id] == true
    let isFolded = group && includes(folded, id)
    depth[id] = p == '' ? 0 : (depth[p] ?? 0) + 1
    hidden[id] = p != '' && (hidden[p] == true || includes(folded, p))
    if hidden[id] != true {
      let h = group ? groupH : rowH
      push(out, {
        ...r,
        id: id, group: group, open: !isFolded,
        start: group ? (lo[id] ?? r.start) : r.start,
        end: group ? (hi[id] ?? r.end) : r.end,
        indent: (depth[id] * 14) + 'px',
        y: y, h: h, yCss: y + 'px', hCss: h + 'px'
      })
      y = y + h
    }
  }
  return out
}

fn gntHeight(vis: list) -> number {
  let h = 0
  for r in vis { h = h + r.h }
  return h
}

fn gntOverlaps(a: any, b: any) -> boolean {
  return a.start < b.end && b.start < a.end
}

fn gntName(row: any, bar: any) -> string {
  let given = bar.ariaLabel ?? ''
  if given != '' { return given }
  let title = bar.title ?? (row.title ?? '')
  let num = bar.num ?? ''
  let name = num == '' ? title : num + ' ' + title
  let when = bar.when ?? ''
  return when == '' ? name : name + ', ' + when
}

// Every bar on screen, boxed.
fn gntBars(vis: list, axis: list, barH: number, selected: string) -> list {
  let out = []
  for r in vis {
    let many = isList(r.bars)
    let all = many ? r.bars : (r.group ? [] : [r])
    let items = all |> filter(b => gntOn(axis, b.start, b.end))
    // Each bar takes the first lane whose last bar has ended.
    let ends = []
    let lanes = []
    for b in items {
      let lane = -1
      for e, i in ends { if lane < 0 && e <= b.start { lane = i } }
      if lane < 0 {
        lane = length(ends)
        push(ends, b.end)
      } else {
        ends[lane] = b.end
      }
      push(lanes, lane)
    }
    let nLanes = length(ends)
    for b, i in items {
      let split = nLanes > 1 && (items |> some(o => o.id != b.id && gntOverlaps(o, b)))
      let x = gntX(axis, b.start)
      let w = max(3, gntX(axis, b.end) - x)
      let laneH = floor((r.h - 8) / max(1, nLanes))
      let h = split ? laneH - 1 : barH
      let y = split ? r.y + 4 + lanes[i] * laneH : r.y + floor((r.h - barH) / 2)
      let worked = b.workedTo == null ? 0 : min(w, max(0, gntX(axis, b.workedTo) - x))
      let done = b.state == 'done'
      let words = b.barText ?? ''
      let fits = w >= 10 + length(words) * 6.5 + (done ? 12 : 0)
      let label = words != '' && fits ? words : ''
      if done && w >= 16 { label = label == '' ? '✓' : '✓ ' + label }
      let based = gntOn(axis, b.baseStart, b.baseEnd)
      let cut = b.start < axis[0].from || b.end > gntEnd(axis)
      let bx = based ? gntX(axis, b.baseStart) : 0
      let bw = based ? max(3, gntX(axis, b.baseEnd) - bx) : 0
      push(out, {
        id: '' + b.id, key: r.id + ':' + b.id, many: many,
        start: b.start, end: b.end, fixed: b.fixed == true || done || cut,
        state: b.state ?? 'planned', pinned: b.pinned == true, clash: split,
        picked: selected != '' && ('' + b.id) == selected,
        x: x, w: w, y: y, h: h, topCss: y + 'px', heightCss: h + 'px',
        hasWorked: worked > 0, workedCss: worked + 'px',
        label: label, name: gntName(r, b),
        based: based, baseLeft: bx + 'px', baseTop: (y + h) + 'px', baseWidth: bw + 'px'
      })
    }
  }
  return out
}

// The stretch grip's touch box below md (spec#534): from 4px inside a bar's
// end to 40px past it, and 22px above and below the bar's middle. Each side
// stops short of any other bar, so a neighbour that starts close after this one
// (or runs above or below the strip) keeps its own touches whichever comes
// first in the data. It also stops at the axis's end and the body's bottom,
// where it would add scroll to the pane. Above the first row it may reach under
// the sticky day heads, which cover it and add no scroll.
fn gntGrips(bars: list, axisW: number, bodyH: number) -> list {
  let out = []
  for b in bars {
    let end = b.x + b.w
    let mid = b.y + b.h / 2
    let reach = max(0, min(40, axisW - end))
    let up = 22
    let down = max(0, min(22, bodyH - mid))
    // A bar across the strip, above or below this one: that side stops at it.
    for o in bars {
      if o.key != b.key && o.x < end && o.x + o.w > end - 4 {
        if o.y + o.h <= b.y { up = min(up, mid - (o.y + o.h)) }
        if o.y >= b.y + b.h { down = min(down, o.y - mid) }
      }
    }
    // A bar starting at or after this one's end, level with the box: it stops before it.
    for o in bars {
      if o.key != b.key && o.x >= end && o.y < mid + down && o.y + o.h > mid - up {
        reach = min(reach, o.x - end)
      }
    }
    push(out, { ...b, gripW: max(8, 4 + reach), gripUp: max(b.h / 2, up), gripDown: max(b.h / 2, down) })
  }
  return out
}

// The outlined stretch where two bars of one row run at the same time.
fn gntClashes(vis: list, axis: list) -> list {
  let out = []
  for r in vis {
    if isList(r.bars) {
      for a, i in r.bars {
        for b, j in r.bars {
          if j > i && gntOn(axis, a.start, a.end) && gntOn(axis, b.start, b.end) && gntOverlaps(a, b) {
            let x = gntX(axis, max(a.start, b.start))
            let w = gntX(axis, min(a.end, b.end)) - x
            push(out, {
              key: r.id + ':' + a.id + ':' + b.id,
              leftCss: x + 'px', widthCss: max(2, w) + 'px',
              topCss: (r.y + 3) + 'px', heightCss: (r.h - 6) + 'px'
            })
          }
        }
      }
    }
  }
  return out
}

// A summary's bracket, as polygon points.
fn gntSummaries(vis: list, axis: list) -> list {
  let out = []
  for r in vis {
    if r.group && gntOn(axis, r.start, r.end) && !isList(r.bars) {
      let a = gntX(axis, r.start)
      let b = max(a + 4, gntX(axis, r.end))
      let t = r.y + floor(r.h / 2) - 4
      let e = min(5, (b - a) / 2)
      let pts = [
        a + ',' + t, b + ',' + t, b + ',' + (t + 8),
        (b - e) + ',' + (t + 4), (a + e) + ',' + (t + 4), a + ',' + (t + 8)
      ]
      push(out, { key: r.id, points: join(pts, ' ') })
    }
  }
  return out
}

// Each link as a line and its arrowhead: down out of the first bar, across into
// the second's start. When the second starts too soon for that, the line steps
// back between the rows first.
fn gntArrows(links: any, bars: list) -> list {
  let out = []
  if !isList(links) { return out }
  let at = {}
  for b in bars { at[b.id] = b }
  for l, i in links {
    let a = at['' + l.from]
    let b = at['' + l.to]
    if a != null && b != null {
      let down = b.y >= a.y
      let x1 = max(a.x + a.w / 2, a.x + a.w - 6)
      let y1 = down ? a.y + a.h : a.y
      let x2 = b.x - 1
      let y2 = b.y + b.h / 2
      let pts = [x1 + ',' + y1]
      if x1 <= x2 - 4 {
        push(pts, x1 + ',' + y2)
      } else {
        let mid = down ? b.y - 4 : b.y + b.h + 4
        push(pts, x1 + ',' + mid)
        push(pts, (x2 - 7) + ',' + mid)
        push(pts, (x2 - 7) + ',' + y2)
      }
      push(pts, x2 + ',' + y2)
      let head = [(x2 - 5) + ',' + (y2 - 3), (x2 + 1) + ',' + y2, (x2 - 5) + ',' + (y2 + 3)]
      push(out, { key: l.from + '>' + l.to + ':' + i, points: join(pts, ' '), head: join(head, ' ') })
    }
  }
  return out
}

fn gntGhost(ghost: any, vis: list, axis: list, barH: number) -> list {
  if ghost == null { return [] }
  let r = vis |> find(v => v.id == '' + ghost.rowId)
  if r == null || !gntOn(axis, ghost.start, ghost.end) { return [] }
  let x = gntX(axis, ghost.start)
  return [{
    key: 'ghost', leftCss: x + 'px', widthCss: max(3, gntX(axis, ghost.end) - x) + 'px',
    topCss: (r.y + floor((r.h - barH) / 2)) + 'px', heightCss: barH + 'px'
  }]
}

// Where a dated line is drawn; -1 when there is none, or it is off the axis.
fn gntLineX(axis: list, t: any) -> number {
  if t == null || length(axis) == 0 { return -1 }
  if t < axis[0].from || t > gntEnd(axis) { return -1 }
  return gntX(axis, t)
}

// The left edge of the day a time falls in: where the pane opens.
fn gntDayX(axis: list, t: any) -> number {
  if t == null { return 0 }
  let x = 0
  for d in axis { if t >= d.from { x = d.x } }
  return x
}

fn gntCells(row: any, columns: list) -> list {
  let out = []
  for c in columns {
    let k = c.tagKey ?? ''
    push(out, {
      key: c.key, label: c.label ?? '', widthCss: c.width + 'px',
      text: '' + (row[c.key] ?? ''),
      tag: k == '' ? '' : '' + (row[k] ?? ''),
      justify: c.align == 'end' ? 'end' : 'start',
      family: c.mono == true ? 'mono' : 'inherit'
    })
  }
  return out
}

// What a row says: the task, its dates, then whatever its columns show.
fn gntRowName(row: any, columns: list, compact: boolean) -> string {
  let out = [gntName(row, row)]
  if (row.tag ?? '') != '' { push(out, '' + row.tag) }
  if compact {
    if (row.meta ?? '') != '' { push(out, '' + row.meta) }
  } else {
    if !row.group {
      for c in gntCells(row, columns) {
        let said = c.text + (c.tag == '' ? '' : ' ' + c.tag)
        if said != '' { push(out, (c.label == '' ? '' : c.label + ' ') + said) }
      }
    }
  }
  return join(out, ', ')
}

fn gntToggle(folded: list, id: string) -> list {
  if includes(folded, id) { return folded |> filter(f => f != id) }
  return concat(folded, [id])
}

component Gantt(
  days:        list    = [],
  rows:        list    = [],
  links:       list    = [],
  columns:     list    = [],
  // Names the chart ("Plan timeline").
  ariaLabel:   text    = "",
  // The heading over the titles.
  titleLabel:  text    = "",
  now:         any     = null,
  marker:      any     = null,
  ghost:       any     = null,
  // The time whose day the pane opens on; null opens at the first day. A later
  // change to another day scrolls the pane there.
  openAt:      any     = null,
  selected:    string  = "",
  // Ids folded when it opens.
  folded:      list    = [],
  movable:     boolean = false,
  resizable:   boolean = false,
  // A drag's step, in the unit of `days`; 0 moves by whole days.
  snap:        number  = 0,
  // The phone's shape: a narrow rail of two-line rows, tinted summaries.
  compact:     boolean = false,
  // Sizes in px. 0 takes the shape's own: day 74, row 34, summary 34, bar 18,
  // rail 408; compact 120, 52, 26, 30, 140.
  dayWidth:    number  = 0,
  closedWidth: number  = 6,
  rowHeight:   number  = 0,
  groupHeight: number  = 0,
  barHeight:   number  = 0,
  railWidth:   number  = 0,
  // '' is as tall as its rows. With a height the rows scroll under the day header.
  height:      string  = "",
  barFill:     string  = semantic.border,
  barBorder:   string  = semantic.text-tertiary,
  workedFill:  string  = semantic.text-disabled,
  summaryFill: string  = semantic.text-strong
) {
  @state {
    closedIds: folded
    // The pane's width, once it is laid out (on resize); 0 before.
    paneW: 0
  }

  @computed {
    dayW:  dayWidth > 0 ? dayWidth : (compact ? 120 : 74)
    rowH:  rowHeight > 0 ? rowHeight : (compact ? 52 : 34)
    groupH: groupHeight > 0 ? groupHeight : (compact ? 26 : 34)
    barH:  barHeight > 0 ? barHeight : (compact ? 30 : 18)
    railW: railWidth > 0 ? railWidth : (compact ? 140 : 408)
    dayH:  compact ? 24 : 32

    axis:  gntAxis(days, dayW, closedWidth)
    axisW: gntAxisWidth(axis)
    bands: gntBands(days, axis)

    // A marker's label sits in a strip of its own under the day names, so it
    // covers no day's text: the day cells grow by the strip and the label sits
    // at their foot. No label, no strip: the head keeps its height.
    markX:   marker == null ? -1 : gntLineX(axis, marker.at)
    showMark: markX >= 0
    markLeft: markX + 'px'
    markLabelLeft: (markX - 120) + 'px'
    markLabel: marker == null ? '' : '' + (marker.label ?? '')
    showMarkLabel: showMark && markLabel != ''
    stripH:  showMarkLabel ? 16 : 0

    headH: dayH + (length(bands) > 0 ? 22 : 0) + stripH
    vis:   gntRows(rows, closedIds, rowH, groupH)
    bodyH: gntHeight(vis)
    bars:  gntGrips(gntBars(vis, axis, barH, selected), axisW, bodyH)
    based: bars |> filter(b => b.based)
    summaries: compact ? [] : gntSummaries(vis, axis)
    arrows: compact ? [] : gntArrows(links, bars)
    clashes: gntClashes(vis, axis)
    ghosts: gntGhost(ghost, vis, axis, barH)

    nowX:    gntLineX(axis, now)
    showNow: nowX >= 0
    nowLeft: (nowX - 1) + 'px'
    nowDot:  (nowX - 3) + 'px'

    railCss:   railW + 'px'
    headCss:   headH + 'px'
    dayCss:    (dayH + stripH) + 'px'
    axisCss:   axisW + 'px'
    bodyCss:   bodyH + 'px'
    canvasCss: (headH + bodyH) + 'px'
    wholeCss:  (railW + axisW) + 'px'
    frame:     '0 0 ' + max(1, axisW) + ' ' + max(1, bodyH)
    rule:      '1px solid ' + semantic.border
    dotted:    '1px dashed ' + semantic.text-tertiary
    paneH:     height == '' ? 'auto' : height

    // The pane opens with `openAt`'s day against the rail. The park box starts a
    // rail's width early, under the rail, and `scroll-to` brings it into view
    // with the minimum scroll (`nearest`). A box one pane wide lands at the
    // pane's left edge from either side; a wider one that already hangs past
    // both edges does not move at all, which is how a later openAt to the
    // left of the view did nothing. So once the pane is measured the box is
    // one pane wide, cut at the end of the axis (a box past the end would
    // widen the scroll, and a short one at the end parks at the end). Before
    // that, at the first mount, the pane is at its start and a box running
    // to the end of the axis parks its left edge, as it always has.
    // `scroll-to` fires when its flag turns true or the box mounts, so the box is
    // keyed on `openX`: a new day mounts a new box, which scrolls again; the same
    // day keeps the box and does not move the pane, and none leaves it alone.
    // iOS lowers every `each` by offset (KEYED_LOOPS in ir-to-swift-ui), so
    // there the pane parks when it opens and not again. The first day parks
    // too (openX 0): a pane scrolled right comes back to it.
    openX:     gntDayX(axis, openAt)
    parks:     openAt != null
    parkLeft:  (openX - railW) + 'px'
    parkToEnd: axisW - openX + railW
    parkWidth: (paneW > 0 ? min(paneW, parkToEnd) : parkToEnd) + 'px'
    // The row holds its key alone: a keyed row is rebuilt when its item is a
    // new object, and a rebuilt box scrolls, so a box that carried its left and
    // width would jump the pane each time the axis, the rail or the pane
    // changed size.
    parkAt:    parks ? [{ key: 'park-' + openX }] : []
  }

  @actions {
    press(row) {
      if row.group {
        closedIds = gntToggle(closedIds, row.id)
        emit('fold', { id: row.id, folded: includes(closedIds, row.id) })
      } else {
        emit('select', row.id)
      }
    }
  }

  block {
    role: 'group'
    aria-label: ariaLabel
    data-gantt: 'true'
    width: 100%
    height: paneH
    background: semantic.surface
    overflow: 'auto'
    on resize(r): { paneW = r.width }
    layout: vertical, gap: 0px

    // As wide as everything: a sticky box stops at the end of its parent, so a
    // pane-wide row would let the rail scroll away after one screen.
    block {
      width: 100%
      min-width: wholeCss
      layout: horizontal, gap: 0px

      block {
        width: railCss
        min-width: railCss
        position: 'sticky'
        left: 0px
        z-index: 3
        background: semantic.surface
        border-right: rule
        layout: vertical, gap: 0px
        data-gantt-rail: 'true'

        block {
          width: 100%
          height: headCss
          position: 'sticky'
          top: 0px
          z-index: 1
          background: semantic.surface
          border-bottom: rule
          match compact {
            false -> {
              block {
                width: 100%
                height: 100%
                padding: '0 10px 6px 10px'
                layout: horizontal, gap: 0px, align: end
                block {
                  grow: true
                  min-width: 0px
                  text(titleLabel) { style: type.label-sm, color: semantic.text-muted }
                }
                each columns as c (c.key) { GanttColumnHead(col: c) }
              }
            }
            _ -> {}
          }
        }
        each vis as r (r.id) {
          GanttRailRow(row: r, columns: columns, compact: compact, picked: selected != '' && r.id == selected) {
            on press: press(r)
          }
        }
      }

      block {
        grow: true
        min-width: axisCss
        height: canvasCss
        layout: vertical, gap: 0px
        data-gantt-canvas: 'true'

        block {
          width: 100%
          height: headCss
          position: 'sticky'
          top: 0px
          z-index: 2
          background: semantic.surface
          border-bottom: rule
          layout: vertical, gap: 0px
          match length(bands) > 0 {
            true -> {
              block {
                width: 100%
                height: 22px
                border-bottom: rule
                layout: horizontal, gap: 0px
                each bands as b (b.key) { GanttBand(band: b) }
              }
            }
            _ -> {}
          }
          block {
            width: 100%
            grow: true
            layout: horizontal, gap: 0px
            each axis as d (d.key) { GanttDayHead(day: d, tall: dayCss, compact: compact) }
          }
          match showMarkLabel {
            true -> {
              block {
                position: 'absolute'
                left: markLeft
                bottom: 0px
                width: 1px
                height: 16px
                border-left: dotted
                pointer-events: 'none'
              }
              block {
                position: 'absolute'
                left: markLabelLeft
                width: 116px
                bottom: 0px
                height: 16px
                layout: horizontal, justify: end, align: center
                pointer-events: 'none'
                data-gantt-marker-label: 'true'
                text(markLabel) { style: type.label-xs, color: semantic.text-muted, white-space: 'nowrap' }
              }
            }
            _ -> {}
          }
          match showNow {
            true -> {
              block {
                position: 'absolute'
                left: nowDot
                bottom: 0px
                width: 6px
                height: 6px
                border-radius: 9999px
                background: semantic.interactive
                pointer-events: 'none'
              }
            }
            _ -> {}
          }
        }

        block {
          width: 100%
          height: bodyCss
          position: 'relative'
          layout: vertical, gap: 0px
          each vis as r (r.id) { GanttLane(row: r, compact: compact) }
          each axis as d (d.key) { GanttDayColumn(day: d) }

          block {
            position: 'absolute'
            top: 0px
            left: 0px
            width: axisCss
            height: bodyCss
            pointer-events: 'none'
            aria-hidden: 'true'
            vector(viewBox: frame, width: axisW, height: bodyH) {
              each summaries as s (s.key) {
                polygon(points: s.points, fill: summaryFill)
              }
              each arrows as a (a.key) {
                polyline(points: a.points, fill: 'none', stroke: semantic.text-tertiary, strokeWidth: 1)
                polygon(points: a.head, fill: semantic.text-tertiary)
              }
            }
          }

          match showMark {
            true -> {
              block {
                position: 'absolute'
                top: 0px
                left: markLeft
                width: 1px
                height: bodyCss
                border-left: dotted
                pointer-events: 'none'
                data-gantt-marker: 'true'
              }
            }
            _ -> {}
          }

          each based as b (b.key) { GanttBaseline(bar: b, fill: workedFill) }
          each ghosts as g (g.key) { GanttGhost(box: g) }
          each bars as b (b.key) {
            GanttBar(bar: b, axis: axis, movable: movable, resizable: resizable, snap: snap, fill: barFill, edge: barBorder, worked: workedFill) {
              on select(id): emit('select', id)
              on change(c): emit('change', c)
            }
          }
          each clashes as c (c.key) { GanttClash(box: c) }

          match showNow {
            true -> {
              block {
                position: 'absolute'
                top: 0px
                left: nowLeft
                width: 2px
                height: bodyCss
                background: semantic.interactive
                pointer-events: 'none'
                data-gantt-now: 'true'
              }
            }
            _ -> {}
          }
          each parkAt as p (p.key) {
            block {
              position: 'absolute'
              top: 0px
              left: parkLeft
              width: parkWidth
              height: 1px
              pointer-events: 'none'
              data-gantt-park: 'true'
              scroll-to: true
            }
          }
        }
      }
    }
  }
}

component GanttColumnHead(col: object = null) {
  @computed {
    w:    col.width + 'px'
    side: col.align == 'end' ? 'end' : 'start'
    pad:  col.align == 'end' ? '0 10px 0 0' : '0px'
  }
  block {
    width: w
    min-width: w
    padding: pad
    layout: horizontal, justify: side
    text(col.label ?? '') { style: type.label-sm, color: semantic.text-muted, white-space: 'nowrap' }
  }
}

// One row of the rail: a button that opens the task, or folds a summary.
component GanttRailRow(row: object = null, columns: list = [], compact: boolean = false, picked: boolean = false) {
  @computed {
    tall:  row.hCss
    fill:  picked ? semantic.interactive-bg : (compact && row.group ? semantic.surface-hover : semantic.surface)
    line:  compact ? 'none' : '1px solid ' + semantic.border
    cells: gntCells(row, columns)
    num:   '' + (row.num ?? '')
    title: '' + (row.title ?? '')
    tag:   '' + (row.tag ?? '')
    meta:  '' + (row.meta ?? '')
    both:  num == '' ? title : num + ' ' + title
    kind:  row.group ? 'group' : (compact ? 'card' : 'row')
    expanded: row.group ? (row.open ? 'true' : 'false') : null
    current: picked ? 'true' : null
    pad:   compact ? '0 6px' : '0 10px'
    inset: row.indent
    hasCells: !compact && !row.group
    said:  gntRowName(row, columns, compact)
  }
  button {
    width: 100%
    height: tall
    min-height: tall
    padding: pad
    border: 'none'
    border-bottom: line
    border-radius: 0px
    background: fill
    cursor: 'pointer'
    overflow: 'hidden'
    layout: horizontal, gap: 0px, align: center
    aria-label: said
    aria-expanded: expanded
    aria-current: current
    data-gantt-row: row.id
    on click: emit('press')

    match kind {
      'group' -> {
        block {
          grow: true
          min-width: 0px
          layout: horizontal, gap: 4px, align: center
          block {
            width: 12px
            min-width: 12px
            layout: horizontal, align: center
            match row.open {
              true -> { Icon(name: 'chevron-down', size: 12, color: semantic.text-tertiary) }
              _ -> { Icon(name: 'chevron-right', size: 12, color: semantic.text-tertiary) }
            }
          }
          text(both) { style: type.body-sm-strong, color: semantic.text-primary, text-overflow: 'ellipsis', white-space: 'nowrap', overflow: 'hidden', text-align: start }
        }
      }
      'card' -> {
        block {
          grow: true
          min-width: 0px
          layout: vertical, gap: 1px, align: start
          text(both) { style: type.label-sm-strong, color: semantic.text-primary, text-align: start, max-lines: 2 }
          text(meta) { style: type.label-xs, color: semantic.text-muted, text-align: start, max-lines: 1 }
        }
      }
      _ -> {
        block {
          grow: true
          min-width: 0px
          layout: horizontal, gap: 6px, align: baseline
          block {
            width: inset
            min-width: inset
            margin-right: -6px
          }
          block {
            visibility: num != ''
            text(num) { style: type.label-sm, font-family: 'mono', color: semantic.text-muted, white-space: 'nowrap' }
          }
          text(title) { style: type.body-sm, color: semantic.text-primary, text-overflow: 'ellipsis', white-space: 'nowrap', overflow: 'hidden', text-align: start }
          GanttTag(label: tag)
        }
      }
    }
    block {
      visibility: hasCells
      layout: horizontal, gap: 0px, align: center
      each cells as c (c.key) { GanttCell(cell: c) }
    }
  }
}

component GanttCell(cell: object = null) {
  @computed {
    w:    cell.widthCss
    side: cell.justify
    family: cell.family
    pad:  cell.justify == 'end' ? '0 10px 0 0' : '0px'
  }
  block {
    width: w
    min-width: w
    padding: pad
    overflow: 'hidden'
    layout: horizontal, gap: 4px, align: center, justify: side
    text(cell.text) { style: type.body-sm, font-family: family, color: semantic.text-secondary, white-space: 'nowrap', text-overflow: 'ellipsis', overflow: 'hidden' }
    GanttTag(label: cell.tag)
  }
}

component GanttTag(label: text = "") {
  @computed {
    shown: label != ''
    line:  '1px solid ' + semantic.border
  }
  block {
    visibility: shown
    padding: '0 4px'
    border: line
    border-radius: 4px
    text(label) { style: type.label-xs, color: semantic.text-muted, white-space: 'nowrap' }
  }
}

component GanttBand(band: object = null) {
  @computed {
    w:    band.widthCss
    line: '1px solid ' + semantic.border
  }
  block {
    width: w
    min-width: w
    height: 100%
    padding: '5px 0 0 6px'
    border-left: line
    overflow: 'hidden'
    data-gantt-band: band.label
    text(band.label) { style: type.label-sm-strong, color: semantic.text-primary, white-space: 'nowrap' }
  }
}

component GanttDayHead(day: object = null, tall: string = '', compact: boolean = false) {
  @computed {
    w:    day.widthCss
    fill: day.closed ? semantic.surface-hover : 'transparent'
    line: day.closed ? 'none' : '1px solid ' + semantic.border
    pad:  compact ? '4px 0 0 6px' : '7px 0 0 6px'
  }
  block {
    width: w
    min-width: w
    height: tall
    padding: pad
    background: fill
    border-left: line
    overflow: 'hidden'
    text(day.label) { style: type.label-sm, color: semantic.text-secondary, white-space: 'nowrap' }
  }
}

component GanttDayColumn(day: object = null) {
  @computed {
    x:    day.leftCss
    w:    day.widthCss
    fill: day.closed ? semantic.surface-hover : 'transparent'
    line: day.closed ? 'none' : '1px solid ' + semantic.border
  }
  block {
    position: 'absolute'
    top: 0px
    left: x
    width: w
    height: 100%
    background: fill
    border-left: line
    pointer-events: 'none'
    data-gantt-day: day.key
  }
}

// The ruled stripe behind a row's bars.
component GanttLane(row: object = null, compact: boolean = false) {
  @computed {
    tall: row.hCss
    fill: compact && row.group ? semantic.surface-hover : 'transparent'
    line: compact ? 'none' : '1px solid ' + semantic.border
  }
  block {
    width: 100%
    height: tall
    background: fill
    border-bottom: line
  }
}

component GanttBaseline(bar: object = null, fill: string = '') {
  @computed {
    x: bar.baseLeft
    y: bar.baseTop
    w: bar.baseWidth
  }
  block {
    position: 'absolute'
    left: x
    top: y
    width: w
    height: 4px
    border-radius: 1px
    background: fill
    pointer-events: 'none'
    data-gantt-baseline: bar.id
  }
}

component GanttGhost(box: object = null) {
  @computed {
    x: box.leftCss
    y: box.topCss
    w: box.widthCss
    h: box.heightCss
    line: '1px dashed ' + semantic.text-tertiary
  }
  block {
    position: 'absolute'
    left: x
    top: y
    width: w
    height: h
    border: line
    border-radius: 3px
    pointer-events: 'none'
    data-gantt-ghost: 'true'
  }
}

component GanttClash(box: object = null) {
  @computed {
    x: box.leftCss
    y: box.topCss
    w: box.widthCss
    h: box.heightCss
    line: '2px solid ' + semantic.destructive
  }
  block {
    position: 'absolute'
    left: x
    top: y
    width: w
    height: h
    border: line
    border-radius: 3px
    pointer-events: 'none'
    data-gantt-clash: 'true'
  }
}

component GanttBar(bar: object = null, axis: list = [], movable: boolean = false, resizable: boolean = false, snap: number = 0, fill: string = '', edge: string = '', worked: string = '') {
  @state {
    dx: 0
    dw: 0
  }
  // A mouse's width: the stretch grip is a finger's box below it (spec#534).
  @viewport { md: 768px }
  @computed {
    x: (bar.x + dx) + 'px'
    y: bar.topCss
    w: max(3, bar.w + dw) + 'px'
    h: bar.heightCss
    red:   bar.state == 'late' || bar.clash
    quiet: bar.state == 'done' || bar.state == 'held'
    paint: red ? semantic.destructive-bg : (quiet ? semantic.surface-hover : fill)
    plainEdge: red ? semantic.destructive : (quiet ? semantic.border : edge)
    stroke: bar.picked ? '2px solid ' + semantic.interactive : '1px solid ' + plainEdge
    workedPaint: red ? semantic.destructive-bg : worked
    strength: dx != 0 || dw != 0 ? 0.7 : 1
    canMove: movable && !bar.fixed
    canSize: movable && resizable && !bar.fixed
    hand: canMove ? 'grab' : 'pointer'
    // The stretch grip, from 4px inside the end. With a mouse (md and up) it is
    // 8px by the bar's height. Below md, and always on iOS and Android, a finger
    // gets `gntGrips`' box: out past the end and above and below the bar, never
    // further in, so the part of the bar that moves it is as large as ever.
    gripRight: md ? '-4px' : (4 - bar.gripW) + 'px'
    gripWide:  (md ? 8 : bar.gripW) + 'px'
    gripTop:   (md ? 0 : bar.h / 2 - bar.gripUp) + 'px'
    gripTall:  (md ? bar.h : bar.gripUp + bar.gripDown) + 'px'
  }
  @actions {
    move(d) {
      dx = abs(d.x) > 3 ? d.x : 0
    }
    drop() {
      let to = gntMoved(axis, bar.start, bar.end, dx, snap)
      let moved = dx != 0
      dx = 0
      if moved && to.start != bar.start { emit('change', { id: bar.id, start: to.start, end: to.end }) }
    }
    stretch(d) {
      dw = d.x
    }
    settle() {
      let to = gntResized(axis, bar.start, bar.end, dw, snap)
      let moved = dw != 0
      dw = 0
      if moved && to.end != bar.end { emit('change', { id: bar.id, start: to.start, end: to.end }) }
    }
  }
  block {
    position: 'absolute'
    left: x
    top: y
    width: w
    height: h
    opacity: strength
    match canMove {
      true -> {
        block {
          width: 100%
          height: 100%
          layout: vertical, gap: 0px
          on drag(d): move(d)
          on drag-end(d): drop()
          GanttBarFace(bar: bar, paint: paint, stroke: stroke, workedPaint: workedPaint, hand: hand) { on press: emit('select', bar.id) }
        }
      }
      _ -> {
        block {
          width: 100%
          height: 100%
          layout: vertical, gap: 0px
          GanttBarFace(bar: bar, paint: paint, stroke: stroke, workedPaint: workedPaint, hand: hand) { on press: emit('select', bar.id) }
        }
      }
    }
    match canSize {
      true -> {
        block {
          position: 'absolute'
          top: gripTop
          right: gripRight
          width: gripWide
          height: gripTall
          cursor: 'ew-resize'
          data-gantt-grip: bar.id
          on drag(d): stretch(d)
          on drag-end(d): settle()
        }
      }
      _ -> {}
    }
  }
}

// The bar itself: its fill, what is worked, a pin's edge and its short text.
component GanttBarFace(bar: object = null, paint: string = '', stroke: string = '', workedPaint: string = '', hand: string = 'pointer') {
  @computed {
    workedW: bar.workedCss
    // The row is the task's tab stop; a bar is one only when its row holds many.
    stop: bar.many ? '0' : '-1'
  }
  button {
    width: 100%
    height: 100%
    padding: 0px
    border: stroke
    border-radius: 3px
    background: paint
    cursor: hand
    overflow: 'hidden'
    position: 'relative'
    tabindex: stop
    aria-label: bar.name
    data-gantt-bar: bar.id
    on click: emit('press')
    block {
      visibility: bar.hasWorked
      position: 'absolute'
      left: 0px
      top: 0px
      width: workedW
      height: 100%
      background: workedPaint
      data-gantt-worked: bar.id
    }
    block {
      visibility: bar.pinned
      position: 'absolute'
      left: 0px
      top: 0px
      width: 3px
      height: 100%
      background: semantic.text-secondary
      data-gantt-pin: bar.id
    }
    block {
      position: 'relative'
      width: 100%
      height: 100%
      padding: '0 5px'
      layout: horizontal, align: center
      text(bar.label) { style: type.label-xs, font-family: 'mono', color: semantic.text-secondary, white-space: 'nowrap' }
    }
  }
}
