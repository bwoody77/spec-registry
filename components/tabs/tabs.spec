// Tabs — a bar-only tab strip. Renders the tab buttons and emits "change"
// with the clicked tab's id. The consumer owns the content (e.g. match on
// the active id), so each tab can have its own data source and side effects.
//
//   Tabs(tabs: myTabs, activeTab: active, variant: 'pill', overflow: 'wrap') {
//     on change(id): setActive(id)
//   }
//
// tabs:     array of { id: string, label: string, icon?: string, count?: number }
// variant:  'pill' (filled chip, carded strip) | 'underline' (2px indicator)
//           | 'segmented' (the iOS segmented control: a recessed track with the
//             active segment raised on a surface chip — for a strip that
//             switches views of ONE thing, like a leg's Preflight / Times /
//             Receipts, where it is what an iOS build draws natively)
// overflow: 'wrap' (grid auto-fit) | 'scroll' (single row, auto-scroll)
//           | 'grow' (equal-width columns filling the row)
//           | 'more' (single row of the tabs that fit, the rest in a More menu)
//
// 'more' (Vector I-7150) is the answer for a mouse. A 'scroll' strip hides its
// bar (see `scrollbar: none` below), so a mouse reaches the tabs past the edge
// only with Shift+wheel, and a touch laptop cannot be told from a mouse. Under
// 'more' the row holds as many tabs as fit, in order, and a "More ▾" button at
// its end opens a menu of the rest, each with its count. Widening the strip
// moves tabs back out of the menu; when every tab fits, More is not drawn.
//
//   Tabs(tabs: views, activeTab: view, variant: 'underline', overflow: 'more',
//        ariaLabel: 'Crew views') {
//     on change(id): setView(id)
//   }
//
//   - The ACTIVE tab never hides. When it would not fit, it takes the row's
//     last place and the tab(s) it displaces move into the menu (GitHub's
//     UnderlineNav does the same), so More never has to say which tab is on.
//   - The strip keeps its height: More is drawn with a tab's padding and line.
//   - Each tab is measured where it stands (`on resize`), and `_tabsMoreSplit`
//     picks the row from those widths. A tab that has never been laid out has
//     no width yet, and then every tab is shown for that one layout, which
//     measures it; a hidden tab keeps the width it last had.
//   - Keyboard: the row is the tablist (arrows move between ITS tabs, as in the
//     other modes); More is its own Tab stop, a menu button. Enter, Space or ↓
//     opens the menu on its first row (↑ on its last); ↑ ↓ Home End move; Enter
//     picks (the tab, now in the row, takes focus); Escape closes it and puts
//     focus back on More; Tab closes it and moves on.
//   - `moreLabel` (default "More") is the button's word; its accessible name is
//     "<moreLabel> tabs". On iOS Tabs is the native control and ignores
//     `overflow`; Android draws this component, menu included.
//
// 'wrap' gives every tab a 110px minimum so the wrapped rows line up as a
// grid. When a strip has MANY tabs of uneven length that floor stops paying
// for itself — see `PackedTabs` further down this file, which sizes each tab
// to its own label and separates them with a rule instead.
//
// A STRIP HOLDS ITS HEIGHT. Under `overflow: 'scroll'` every column is
// `max-content`, so a label has no width to break against and a second line is
// always a bug rather than a fit — the strip is declared to scroll, and that is
// where the overflow belongs. Those labels are therefore `white-space: nowrap`,
// structurally. 'wrap' (a 110px column floor) and 'grow' (1fr columns) DO
// constrain a label's width, so they are left alone: forcing nowrap there would
// push text out of its own column.
//
// This replaces a `labelWrap` prop that did the opposite. It let cf's deal strip
// spend height to save width, and the trade was bad in both directions: the
// strip went 49px -> 66px, and it wrapped at 1440px too, where it had 100px of
// room to spare.
//
// labelScale: '' (default, nothing declared) | a ratio like '0.8em' — steps
//           every label in the strip down one size, so a tight strip narrows by
//           shrinking its TYPE instead of growing a second row. A RATIO, not a
//           size: the label carries no font-size of its own (see `TabsItem`),
//           so there is no absolute value to step down from, and `em` resolves
//           against whatever this strip actually inherits in any theme at any
//           base size. Only the caller knows its own width budget. Also on
//           `PackedTabs`.
// countTone: how a tab's `count` badge is coloured.
//           'state'  (default) — tinted with the tab's own active/inactive
//                    state, so the count reads as part of that tab.
//           'strong' — one fixed solid fill in both states, from the
//                    `tab-countStrongBg` / `tab-countStrongColor` tokens. For a
//                    strip of QUEUES, where a busy tab must pull the eye
//                    whether or not it is the one you are standing on.
//           A tab with no `count` renders no badge under either tone, so a
//           caller showing outstanding work should pass `count: null` at zero
//           rather than 0 — an empty queue should not wear a badge.
//
// Optional slot `tabAdornment`, invoked once per tab with that tab, so a
// caller can render something (a chip naming what was drilled into, say)
// immediately after ONE tab instead of at the end of the strip:
//
//   Tabs(tabs: myTabs, activeTab: active) {
//     on change(id): setActive(id)
//     slot("tabAdornment") { |tab|
//       block { visibility: tab.id == 'documents' && openDoc != null
//         Badge(text: openDoc)
//       }
//     }
//   }
//
// Providing it wraps each tab in a presentational cell (see below). NOT
// providing it renders exactly what this component rendered without it.
@extern { menuFocusLeft, menuFocusTrigger } from "@spec/components/anchored-menu.js"

// Index of the tab carrying `id`, or 0 when it isn't in the list (an activeTab
// pointing at a removed tab must not strand the arrow keys).
fn _tabIndexOfId(items: array, id: string) -> number {
  for item, i in items {
    if item.id == id { return i }
  }
  return 0
}

// Wrap around both ends — ArrowRight on the last tab lands on the first, which
// is what the ARIA tabs pattern specifies.
fn _tabWrap(index: number, delta: number, len: number) -> number {
  if len <= 0 { return 0 }
  return ((index + delta) % len + len) % len
}

// ── overflow: 'more' ────────────────────────────────────────────────────
//
// Whether a tab carrying `id` is in `items`.
fn _tabsHasId(items: array, id: string) -> boolean {
  for item in items {
    if item.id == id { return true }
  }
  return false
}

// A tab's measured width from `widths` ([{ id, w }]), or -1 when it has never
// been laid out.
fn _tabsWidthOf(widths: array, id: string) -> number {
  for m in widths {
    if m.id == id { return m.w }
  }
  return -1
}

// Which tabs stand in the row and which go into More, as { shown, hidden },
// both in the strip's order.
//
// `avail` is the strip's content width, `moreW` the More button's (an estimate
// until it has been drawn once), `gap` the space between two items.
//
// Everything shows when it all fits, when the strip has not been measured yet
// (avail 0), or when some tab has no width yet: showing it is what measures
// it, and the next pass splits with every width known.
//
// Otherwise the active tab's width is set aside first, so it can never be the
// one that falls out, and the other tabs are taken in order while they fit
// beside it and More. The first that does not fit ends the run: a later,
// narrower tab is NOT pulled forward, so the row always reads as the strip's
// own order with the active tab standing in for what it displaced.
fn _tabsMoreSplit(items: array, widths: array, avail: number, moreW: number, gap: number, activeId: string) -> object {
  if avail <= 0 { return { shown: items, hidden: [] } }
  let total = 0
  let known = true
  for item, i in items {
    let w = _tabsWidthOf(widths, item.id)
    if w < 0 { known = false }
    total = total + max(w, 0) + (i > 0 ? gap : 0)
  }
  if known == false || total <= avail { return { shown: items, hidden: [] } }

  let budget = avail - moreW - gap
  let hasActive = _tabsHasId(items, activeId)
  let used = hasActive ? _tabsWidthOf(widths, activeId) : 0
  let count = hasActive ? 1 : 0
  let open = true
  let keep = []
  for item in items {
    if item.id != activeId && open {
      let w = _tabsWidthOf(widths, item.id)
      let need = count > 0 ? w + gap : w
      if used + need <= budget {
        used = used + need
        count = count + 1
        push(keep, item.id)
      } else {
        open = false
      }
    }
  }
  let shown = items |> filter(t => t.id == activeId || (keep |> some(k => k == t.id)))
  let hidden = items |> filter(t => t.id != activeId && !(keep |> some(k => k == t.id)))
  return { shown: shown, hidden: hidden }
}

// The strip's CELLS — one grid column each.
//
// A run of ADJACENT tabs carrying the same non-null `group` collapses into one
// cell, so they can share a single enclosure. Every other tab is a cell of one,
// which is what keeps `repeat(N, …)` correct for every existing caller: no
// `group` anywhere means cells.length == tabs.length, exactly as before.
//
// ADJACENCY, not a tag: two tabs sharing a group value with another tab between
// them stay separate. The enclosure describes a position in the strip, and
// pulling them together would silently reorder tabs the caller placed
// deliberately. So the run breaks the moment the value changes.
//
// Each cell is `{ key, grouped, tabs }`. `grouped` is false for a run of one —
// a box drawn around a single tab would be a lie about the hierarchy — and
// `key` is the first tab's id, which is unique across the strip.
//
// On the accumulator shape: the run is built in its OWN local and the finished
// cell is pushed whole, then `run` is REBOUND (`run = [item]`) rather than
// emptied in place. `push` into a receiver two or more levels inside a local —
// `out[i].tabs` — is mutated in place on JS but COPIED on Swift, losing the
// mutation (fn-reference §Array). Rebinding is well-defined on every target.
fn _tabCells(items: array) -> array {
  let out = []
  let run = []
  let runKey = null
  for item in items {
    let g = item.group ?? null
    if g != null && g == runKey && length(run) > 0 {
      push(run, item)
    } else {
      if length(run) > 0 {
        push(out, { key: run[0].id, grouped: length(run) > 1, tabs: run })
      }
      run = [item]
      runKey = g
    }
  }
  if length(run) > 0 {
    push(out, { key: run[0].id, grouped: length(run) > 1, tabs: run })
  }
  return out
}

// size — "md" (default, unchanged) or "sm", which tightens the per-item padding.
//
// A tab strip that IS the page's navigation wants presence. A strip used as a
// SEGMENT CONTROL inside a toolbar is one control among several, and at the
// default padding it stands 39px tall beside 32px dropdowns — measured on cf's
// deals toolbar against its own mockup, which draws the segment at 28px. Same
// prop, same two values, as Select and Button.
//
// ariaLabel — the tablist's accessible name, e.g. Vector's Scan a Record names
// its one-tab-per-piece strip "Documents in this scan" (bwoody77/vector#3602).
// Empty (the default) writes no aria-label at all, so a strip that passes none
// renders exactly as before.
component Tabs(tabs: array, activeTab: string = "", variant: string = "pill", overflow: string = "wrap",
               countTone: string = "state", size: string = "md", labelScale: string = "",
               ariaLabel: text = "", moreLabel: text = "More") {
  // `web` is true in a browser; see phoneRule below.
  @viewport {
    md: 768px
    web: 1px
  }

  @state {
    // Which tab currently holds DOM focus. Empty until the user actually moves
    // focus into the strip — otherwise `focus:` would steal focus on mount.
    focusedId: ''

    // overflow: 'more' only. The strip's content width, the More button's
    // width (0 until it has been drawn once), each tab's width as last laid
    // out ([{ id, w }]), whether the menu is open, and which menu row holds
    // focus ('' while closed, so reopening is a false→true `focus:` again),
    // and whether the keyboard drives the open menu: its focused row draws the
    // focus ring only then (I-7192). A mouse open focuses the first row too,
    // and a ring there would read as a selection.
    stripW: 0
    moreW: 0
    tabWidths: []
    menuOpen: false
    menuFocusId: ''
    menuKeyed: false
  }

  @computed {
    isMore: overflow == 'more'
    // Which tabs stand in the row and which are under More. Off the 'more'
    // path every tab is "shown" and nothing below reads these.
    // 80px stands in for More until it has been drawn: "More" plus its
    // chevron at the default padding is 78-84px in the system faces.
    moreSplit: isMore ? _tabsMoreSplit(tabs, tabWidths, stripW, moreW > 0 ? moreW : 80, 4, activeTab) : null
    shownTabs: isMore ? moreSplit.shown : tabs
    hiddenTabs: isMore ? moreSplit.hidden : []
    hasHidden: hiddenTabs.length > 0
    menuShown: menuOpen && hasHidden
    // The arrow keys walk the tabs a user can SEE: under 'more', the row.
    navTabs: shownTabs
    moreName: t("{moreLabel} tabs")

    // One column per CELL, not per tab — a grouped run occupies a single
    // column. With no `group` anywhere, cells.length == tabs.length and every
    // template below is byte-for-byte what it always was.
    cells: _tabCells(tabs)

    // Overflow is expressed entirely through the grid column template.
    //
    // 'wrap' is auto-FIT, not auto-fill (Vector #2613). auto-fill keeps its
    // empty tracks at the 110px floor, and they take width from the real ones:
    // a two-tab strip with 870px to fill laid out seven tracks, so the second
    // tab lost 2.3px of its label and "Aircraft Type Defaults" broke onto two
    // centered lines. auto-fit collapses the empty tracks to 0. A strip with
    // more tabs than fit on a row fills every track either way, so it wraps
    // exactly as before.
    gridColumns: overflow == 'grow'
                   ? ('repeat(' + (cells.length + '') + ', 1fr)')
                   : (overflow == 'scroll'
                       ? ('repeat(' + (cells.length + '') + ', max-content)')
                       : 'repeat(auto-fit, minmax(110px, max-content))')
    scrollMode:  overflow == 'scroll' ? 'auto' : 'visible'
    // A scrolling strip is a scroll container, and a scroll container's
    // automatic minimum size is 0: as a direct item of a height-bound flex
    // column it shrank to 15px with its 44px tabs clipped (Vector #2613, the
    // settings page body). `min-content` floors it at its own height and
    // leaves sideways scrolling alone. Not `flex-shrink: 0`, which would also
    // stop the strip narrowing in a flex ROW, the way a toolbar strip scrolls.
    // Empty off the scroll path, so that strip declares nothing (its visible
    // overflow already keeps its content height).
    stripMinHeight: overflow == 'scroll' ? 'min-content' : ''
    // The same test that picks the column template decides whether a label may
    // wrap, because it is the same fact: `max-content` columns give a label
    // nothing to break against, so a break there is never a fit. The other two
    // templates DO bound a column, so their labels keep the default.
    noWrapLabels: overflow == 'scroll'
    // Strip chrome differs by variant.
    stripBg:        variant == 'pill' ? semantic.surface : (variant == 'segmented' ? token.tab-segmentTrack : 'transparent')
    // Below 768px an underline strip is its 44px tab and nothing more (Vector
    // I-10969): its two 1px borders made it 46px, past the 44px a phone page
    // head gets. The bottom rule is an inset shadow there, which takes no room;
    // the active tab's 2px indicator is drawn over it.
    // KNOWN GAP: iOS draws no `inset` layer and Android draws one as an
    // elevation, so a native strip keeps its borders (46px). `web` tells them
    // apart: a native threshold reads false, except on an iOS host that opts
    // into .specTracksViewport(), whose phone strip would draw no rule.
    phoneRule:      variant == 'underline' && web && !md
    stripBorder:    variant == 'pill' ? borders.default : (variant == 'segmented' || phoneRule ? 'none' : '1px solid transparent')
    stripBorderBot: variant == 'pill' ? borders.default : (variant == 'segmented' || phoneRule ? 'none' : ('1px solid ' + semantic.border))
    stripShadow:    phoneRule ? ('inset 0 -1px 0 ' + semantic.border) : ''
    stripRadius:    variant == 'pill' ? 12px : (variant == 'segmented' ? 9px : 0px)
    stripPad:       variant == 'pill' ? 6px : (variant == 'segmented' ? 2px : 0px)

    // The grouped cell's fill, which has to differ by variant because the PILL
    // variant already spends `semantic.interactive-bg` on its active chip
    // (itemBg in TabsItem). Tinting the enclosure the same colour would make
    // the active tab inside a group vanish into it — the one tab that must
    // stay legible. `surface-hover` is the recessed tone against a pill strip's
    // own `surface`, and leaves the active chip's interactive-bg distinct.
    //
    // Underline strips paint no tab background at all, so there is nothing to
    // collide with and the interactive tint reads as intended there.
    groupBg:     variant == 'pill' ? semantic.surface-hover : semantic.interactive-bg

    // Roving tabindex: exactly ONE tab is in the page tab order, so Tab moves
    // past the whole strip to the panel instead of stepping through every tab.
    // That stop is the focused tab once the user has arrowed into the strip,
    // and the selected one otherwise. Under 'more' a focused tab that has
    // since moved into the menu is no stop, so the row falls back to the
    // selected tab rather than leaving no stop at all.
    tabStopId: (focusedId != '' && (isMore == false || _tabsHasId(shownTabs, focusedId))) ? focusedId : activeTab
    tabCount:  navTabs.length

    // The `tabAdornment` branch, expressed as two complementary lists rather
    // than two `visibility:` arms. `visibility:` emits `display: none`, it does
    // not omit the node — two arms would leave an un-adorned caller with a
    // wrapper element inside its `role=tablist` forever, and `Tabs` ships to
    // several apps. Exactly one of these lists is ever non-empty, so the
    // un-adorned caller runs the original loop below, byte-for-byte unchanged.
    // (An `each` still creates its own list container, so the unused loop costs
    // one EMPTY `display: contents` div: no box, no grid item, nothing painted.)
    //
    // Grouping joins the same branch: an enclosure needs a wrapper to paint on,
    // so a strip with a real run takes the cell arm even with no slot supplied.
    // The condition is `cells.length != tabs.length`, which is true exactly when
    // some run has two or more tabs in it — so a caller whose `group` values
    // happen to form NO adjacent pair still renders through the original flat
    // path, wrapper-free and byte-identical to before.
    //
    // Both arms read `cells.length` rather than a `hasGroups` computed derived
    // from it: one extra level of cascade is one more position that can go stale
    // for a tick, and this comparison is a single integer test.
    unadornedTabs: (hasSlot("tabAdornment") || cells.length != tabs.length) ? [] : tabs
    cellList:      (hasSlot("tabAdornment") || cells.length != tabs.length) ? cells : []
  }

  @actions {
    // MANUAL activation: the arrows move FOCUS only; Enter/Space (native button
    // behaviour) selects. The ARIA practices allow either, and prefer automatic
    // selection only when panels appear without noticeable latency — Vector's
    // tabs each own their own @source and fetch on mount, so arrowing across a
    // five-tab strip under automatic activation would fire five loads. Focus
    // moves, selection waits for a deliberate keypress.
    moveFocus(delta) {
      if tabCount > 0 {
        // Read the raw `focusedId` state, NOT the tabStopId @computed derived
        // from it: two arrow presses in quick succession would both see the
        // pre-first-press computed and the second press would go nowhere.
        let currentId = focusedId != '' ? focusedId : activeTab
        let from = _tabIndexOfId(navTabs, currentId)
        focusedId = navTabs[_tabWrap(from, delta, tabCount)].id
      }
    }
    focusEdge(last) {
      if tabCount > 0 {
        focusedId = last ? navTabs[tabCount - 1].id : navTabs[0].id
      }
    }
    // Picking a tab makes it the tab stop again, so a later Tab-away/Tab-back
    // returns to the tab the user actually chose.
    pickTab(id) {
      focusedId = id
      emit("change", id)
    }

    // ── overflow: 'more' ──
    setStripW(w) { stripW = w }
    // A tab inside a hidden cell reports 0: keep the width it last had, which
    // is what decides whether it can come back.
    measureTab(id, w) {
      if w > 0 && _tabsWidthOf(tabWidths, id) != w {
        let next = tabWidths |> filter(m => m.id != id)
        push(next, { id: id, w: w })
        tabWidths = next
      }
    }
    setMoreW(w) {
      if w > 0 { moreW = w }
    }
    // Opening moves focus into the menu (the ARIA menu button pattern):
    // its first row, or its last when opened with ↑.
    openMenu(first) {
      let n = hiddenTabs.length
      if n > 0 {
        menuOpen = true
        menuFocusId = first ? hiddenTabs[0].id : hiddenTabs[n - 1].id
      }
    }
    closeMenu() {
      menuOpen = false
      menuFocusId = ''
      menuKeyed = false
    }
    toggleMenu() {
      if menuOpen { closeMenu() } else { openMenu(true) }
    }
    moveMenu(key) {
      let n = hiddenTabs.length
      if n > 0 {
        let from = _tabIndexOfId(hiddenTabs, menuFocusId)
        let to = key == 'Home' ? 0 : (key == 'End' ? n - 1 : _tabWrap(from, key == 'ArrowDown' ? 1 : -1, n))
        menuFocusId = hiddenTabs[to].id
      }
    }
    // A pick from the menu: the tab becomes active (the caller's handler),
    // which brings it into the row, and focus goes to it there. `focus:` runs
    // after the frame's writes, so the tab is shown by then.
    pickFromMenu(id) {
      closeMenu()
      focusedId = id
      emit("change", id)
    }
    // Keys on More and its menu. Enter and Space are the button's own click
    // (toggle) and a row's own click (pick), so only these are handled here.
    onMoreKey(event) {
      let k = event.key
      // Enter and Space fire their click after this keydown, so a menu they
      // open is keyboard-driven from its first frame.
      if k == 'Enter' || k == ' ' { menuKeyed = true }
      if k == 'Escape' {
        if menuOpen {
          event.stopPropagation()
          closeMenu()
          menuFocusTrigger(event)
        }
        return
      }
      if k == 'ArrowDown' || k == 'ArrowUp' {
        event.preventDefault()
        menuKeyed = true
        if menuOpen { moveMenu(k) } else { openMenu(k == 'ArrowDown') }
        return
      }
      if (k == 'Home' || k == 'End') && menuOpen {
        event.preventDefault()
        menuKeyed = true
        moveMenu(k)
      }
    }
    // Tab past the open menu closes it (the backdrop only hears the mouse).
    onMoreFocusOut(event) {
      if menuOpen && menuFocusLeft(event) { closeMenu() }
    }
  }

  // Two shapes, one per arm: 'more' needs a row of tabs AND a More button
  // beside it, and the button cannot sit inside role=tablist (a tablist owns
  // tabs only). Every other overflow is the strip it always was, in the `_`
  // arm, unchanged: `tabs-adornment.test.ts` still holds it to the frozen
  // copy. A match arm mounts once, so a strip that never says 'more' never
  // builds the More arm at all.
  match isMore {
    true -> {
      // The strip. Its content width is what the row has to fit in, so it
      // fills its container (`width: 100%`) and may shrink in a flex row
      // (`min-width: 0`) instead of growing to its tabs.
      block {
        data-tabs-overflow: 'more'
        layout: horizontal, gap: 4px, align: center
        width: 100%
        min-width: 0
        background: stripBg
        border: stripBorder
        border-bottom: stripBorderBot
        shadow: stripShadow
        border-radius: stripRadius
        padding: stripPad
        on resize(r): setStripW(r.width)

        // The row: the tablist. Every tab keeps its cell, hidden or not, so a
        // tab moving in or out of the menu is a display change, never a
        // remount (its `focus:` and hover state survive), and each cell
        // reports its own width as it is laid out.
        block {
          role: "tablist"
          aria-label: ariaLabel != "" ? ariaLabel : null
          on key-down(event): match event.key {
            "ArrowRight" -> moveFocus(1),
            "ArrowLeft"  -> moveFocus(-1),
            "Home"       -> focusEdge(false),
            "End"        -> focusEdge(true),
            _ -> {}
          }
          layout: horizontal, gap: 4px, align: center
          min-width: 0
          each tabs as tab (tab.id) {
            block {
              role: 'presentation'
              visibility: _tabsHasId(shownTabs, tab.id)
              layout: horizontal
              on resize(r): measureTab(tab.id, r.width)
              TabsItem(
                tab: tab
                active: tab.id == activeTab
                variant: variant
                tabStop: tab.id == tabStopId
                focused: tab.id == focusedId
                countTone: countTone
                size: size
                labelScale: labelScale
                // A row of content-sized tabs, as in PackedTabs: no column to
                // fill, and a label that broke would make the strip taller.
                labelNoWrap: true
                fillColumn: false
              ) {
                on change(id): pickTab(id)
              }
            }
          }
        }

        // More: a menu button, its menu and the outside-click backdrop, in
        // Popover's shape (anchored-menu.js for Escape and Tab-away). Drawn
        // only while a tab is hidden.
        block {
          visibility: hasHidden
          layout: horizontal, align: center
          on key-down(event): onMoreKey(event)
          on focus-out(event): onMoreFocusOut(event)

          block {
            data-menu-trigger: 'true'
            layout: horizontal
            on resize(r): setMoreW(r.width)
            TabsMoreButton(label: moreLabel, name: moreName, open: menuShown, variant: variant, size: size, labelScale: labelScale) {
              on toggle: toggleMenu()
            }
          }

          // `bottom-end`: the menu's right edge on More's, so it opens into
          // the page rather than past the strip's end.
          block {
            visibility: menuShown
            anchor: 'bottom-end'
            role: 'menu'
            aria-label: moreName
            data-tabs-more-menu: 'true'
            min-width: 200px
            max-width: 90vw
            padding: 4px
            background: semantic.surface
            border: borders.default
            border-radius: 10px
            shadow: elevation.floating
            z-index: 200
            layout: vertical, gap: 1px
            each hiddenTabs as tab (tab.id) {
              TabsMenuRow(tab: tab, focused: tab.id == menuFocusId, ring: menuKeyed, countTone: countTone) {
                on pick(id): pickFromMenu(id)
              }
            }
          }

          block {
            visibility: menuShown
            position: 'fixed'
            top: 0px
            left: 0px
            right: 0px
            bottom: 0px
            z-index: 190
            tabindex: "-1"
            cursor: 'default'
            on click: closeMenu()
          }
        }
      }
    }
    _ -> {
      block {
        // role=tablist pairs with role=tab on each item, so assistive tech
        // announces "tab 2 of 5" instead of reading five unrelated buttons.
        role: "tablist"
        aria-label: ariaLabel != "" ? ariaLabel : null
        // Keydown is bound on the STRIP, not each tab — the event bubbles from
        // whichever tab has focus, so one handler covers them all. `match event.key`
        // also makes the compiler preventDefault the matched keys, which stops
        // ArrowLeft/Right and Home/End from scrolling the page underneath.
        on key-down(event): match event.key {
          "ArrowRight" -> moveFocus(1),
          "ArrowLeft"  -> moveFocus(-1),
          "Home"       -> focusEdge(false),
          "End"        -> focusEdge(true),
          _ -> {}
        }
        layout: grid, columns: gridColumns, gap: 4px, align: center
        overflow: scrollMode
        min-height: stripMinHeight
        // The strip scrolls, and it does NOT draw a bar to do it.
        //
        // The active tab is marked with a 2px bottom border, and a phone draws its
        // overlay scrollbar inside this box — directly on top of that border. So on
        // a handset the one cue telling the reader which tab they are on was
        // covered by a bar they had no way to dismiss. Reported against Vector's
        // /my-profile credentials strip.
        //
        // Unconditional rather than gated on `overflow == 'scroll'`: the property
        // is inert on a box that does not scroll, and a conditional here would have
        // to be an expression, which `scrollbar:` deliberately does not take (part
        // of its output is a ::-webkit-scrollbar rule — see ai-reference §styles).
        //
        // The strip stays fully scrollable by wheel, touch and keyboard, and the
        // tablist's own ArrowLeft/ArrowRight handling above is unaffected — which
        // is what keeps hiding the bar a cosmetic change rather than a trap.
        scrollbar: none
        background: stripBg
        border: stripBorder
        border-bottom: stripBorderBot
        shadow: stripShadow
        border-radius: stripRadius
        padding: stripPad

        // No `tabAdornment` slot — EXACTLY what this component rendered before the
        // slot existed. TabsItem is the grid cell, one per column, and nothing
        // stands between it and the tablist that did not stand there before.
        // `tabs-adornment.test.ts` compares this against a frozen copy of the
        // pre-slot component and fails on any difference.
        each unadornedTabs as tab (tab.id) {
          TabsItem(
            tab: tab
            active: tab.id == activeTab
            variant: variant
            tabStop: tab.id == tabStopId
            focused: tab.id == focusedId
            countTone: countTone
            size: size
            labelScale: labelScale
            labelNoWrap: noWrapLabels
          ) {
            on change(id): pickTab(id)
          }
        }

        // Adorned — one wrapper cell per tab, so the strip still has exactly one
        // grid item per column. Emitting the adornment as a SIBLING of TabsItem
        // would put 2N children into the N-column template and wrap them onto
        // implicit rows.
        //
        // role=presentation keeps the wrapper out of the accessibility tree, so
        // the tab buttons remain the tablist's semantic children even though this
        // arm nests them one element deeper than the un-adorned arm.
        each cellList as cell (cell.key) {
          block {
            role: 'presentation'
            layout: horizontal, align: center, gap: 6px

            // The enclosure. Drawn on the CELL, so it spans the whole run and no
            // grid gap cuts through it — the reason grouping had to land here
            // rather than in a consumer: an app cannot style a cell it does not
            // emit, and two half-enclosures either side of the tablist's 4px gap
            // leave a transparent slit down the middle of the tint.
            //
            // A run of one paints nothing at all. `data-tab-group` is bound to null
            // there, and a binding REMOVES an attribute when its value is null
            // (ai-reference §31b), so a lone cell carries no marker and no styling
            // — which is what keeps an adorned-but-ungrouped strip looking exactly
            // as it did before this existed.
            //
            // Tokens, not literals: `semantic.interactive-bg` and
            // `borders.interactive` both exist in the compiler's own visual-system
            // defaults, so this renders in every app and adapts per theme. A NEW
            // token would have been the risk here — an unresolved one emits
            // nothing, with no error and no warning.
            data-tab-group: cell.grouped ? 'true' : null
            background:     cell.grouped ? groupBg : 'transparent'
            // `none`, not a transparent 1px: an ungrouped cell must not gain a
            // border box at all. A 1px transparent border would widen every tab in
            // every adorned strip by 2px — a silent layout change shipped to every
            // app on the registry for no visual gain.
            border:         cell.grouped ? borders.interactive : 'none'
            // Open at the bottom, so the enclosure reads as a tray opening out of
            // the strip rather than a closed box floating on it. A literal, not a
            // ternary: a REACTIVE border shorthand clobbers the longhand written
            // below it, and this has to survive that.
            border-bottom:  'none'
            border-radius:  cell.grouped ? '8px 8px 0 0' : 0px
            padding-x:      cell.grouped ? 4px : 0px
            // Sit the enclosure's open bottom edge ON the strip's own rule, so it
            // reads as a tray opening out of the strip rather than a floating box.
            margin-bottom:  cell.grouped ? -1px : 0px

            each cell.tabs as tab (tab.id) {
              TabsItem(
                tab: tab
                active: tab.id == activeTab
                variant: variant
                tabStop: tab.id == tabStopId
                focused: tab.id == focusedId
                countTone: countTone
                size: size
                labelScale: labelScale
                labelNoWrap: noWrapLabels
                // A GROUPED cell is a flex row, not a grid column, so the tabs in
                // it must not claim `width: 100%`. Two flex children each demanding
                // the whole wrapper get shrunk below their own content, and the
                // longer label breaks onto a second line with free space beside it
                // — measured on cf's drilled-into checklist item: the drill tab sat
                // at 178x71 inside a 1094px track holding 987px of tabs, and its
                // parent was padded out to match. `fillColumn: false` is the prop
                // PackedTabs already uses for exactly this, for exactly this reason.
                //
                // An UNGROUPED cell keeps the default: it holds one tab beside its
                // adornment, and callers place that adornment against a tab that
                // fills the column.
                fillColumn: !cell.grouped
                // On the interactive tint in an underline strip, so the active
                // label reads interactive-text (spec#244).
                grouped: cell.grouped
              ) {
                on change(id): pickTab(id)
              }
              // Invoked once per tab, with that tab — a caller can render for one
              // tab only: `slot("tabAdornment") { |tab| … }`.
              @slot("tabAdornment", tab)
            }
          }
        }
      }
    }
  }
}

// PackedTabs — the same tab strip, sized to its labels.
//
//   PackedTabs(tabs: myTabs, activeTab: active) {
//     on change(id): setActive(id)
//   }
//
// `Tabs(overflow: 'wrap')` lays the strip out as a grid of
// `minmax(110px, max-content)` columns. Uniform columns are what make a
// wrapped strip read as a grid rather than a ragged run of chips, and the
// price is that EVERY tab pays the floor: measured on Vector's aircraft page
// at a 1224px strip, Oil needed 68px, W&B 81px, Rates 83px and Meters 92px,
// and all four were drawn 110px wide. Thirteen tabs then needed three lines
// with roughly 300px of the strip spent on nothing.
//
// PackedTabs is the other answer: each tab is exactly as wide as its own
// label, tabs are separated by a 1px rule instead of a 4px gap, and a tab that
// does not fit moves to the next line whole. Same page, same width: eleven
// tabs on the first line, two on the second, every label on one line, and the
// strip 96px tall against 117px.
//
// It is a SEPARATE component rather than another `overflow` mode because the
// two need different CSS display modes, and `layout:` is static in the
// compiler — `columns:` takes a binding, `display` does not (ir-to-js emits it
// from `layout.mode` as a literal). Free flow is flex-wrap and there is no
// grid template that reproduces it: `minmax(0, max-content)` gives natural
// widths but shrinks them to fit ONE row instead of wrapping, and every
// intrinsic minimum (`min-content`, bare `max-content`) is invalid under
// `auto-fill`. Both were measured in a browser before this component existed.
//
// Which to reach for: `Tabs` when the strip is short enough that uniform
// columns cost nothing, or when the tab labels are of similar length.
// PackedTabs when there are MANY tabs of uneven length — the case where the
// floor stops being alignment and starts being wasted row.
//
// Not supported here, deliberately: `overflow` (a packed strip always wraps —
// use Tabs for a scrolling or an equal-width strip), the `tabAdornment` slot
// and `group`. Those exist to structure a GRID of tabs; a packed strip has no
// columns for them to line up with. They can be added if a caller needs them.
component PackedTabs(tabs: array, activeTab: string = "", variant: string = "pill",
                     countTone: string = "state", size: string = "md", labelScale: string = "") {
  @viewport {
    md: 768px
    web: 1px
  }

  @state {
    // Which tab currently holds DOM focus — empty until the user arrows into
    // the strip, so `focus:` never steals focus on mount. Same contract as Tabs.
    focusedId: ''
  }

  @computed {
    // Strip chrome, identical to Tabs so the two are interchangeable at a
    // glance: only what is INSIDE the strip differs.
    stripBg:        variant == 'pill' ? semantic.surface : 'transparent'
    // phoneRule: Tabs' own, for the same 44px (and the same native gap).
    phoneRule:      variant == 'underline' && web && !md
    stripBorder:    variant == 'pill' ? borders.default : (phoneRule ? 'none' : '1px solid transparent')
    stripBorderBot: variant == 'pill' ? borders.default : (phoneRule ? 'none' : ('1px solid ' + semantic.border))
    stripShadow:    phoneRule ? ('inset 0 -1px 0 ' + semantic.border) : ''
    stripRadius:    variant == 'pill' ? 12px : 0px
    stripPad:       variant == 'pill' ? 6px : 0px

    // Roving tabindex — one tab in the page tab order, the rest on the arrows.
    tabStopId: focusedId != '' ? focusedId : activeTab
    tabCount:  tabs.length

    // The last tab wears no rule: a trailing divider at the end of the strip
    // draws a line against the strip's own padding and reads as an empty
    // fourteenth tab. A rule at a WRAP boundary is left in place on purpose —
    // it is the only thing marking where the row ended.
    lastId: tabCount > 0 ? tabs[tabCount - 1].id : ''
  }

  @actions {
    // MANUAL activation, exactly as in Tabs: the arrows move focus, Enter and
    // Space select. Vector's tabs each own a @source and fetch on mount, so
    // automatic activation would fire a load per tab arrowed past.
    moveFocus(delta) {
      if tabCount > 0 {
        let currentId = focusedId != '' ? focusedId : activeTab
        let from = _tabIndexOfId(tabs, currentId)
        focusedId = tabs[_tabWrap(from, delta, tabCount)].id
      }
    }
    focusEdge(last) {
      if tabCount > 0 {
        focusedId = last ? tabs[tabCount - 1].id : tabs[0].id
      }
    }
    pickTab(id) {
      focusedId = id
      emit("change", id)
    }
  }

  block {
    role: "tablist"
    on key-down(event): match event.key {
      "ArrowRight" -> moveFocus(1),
      "ArrowLeft"  -> moveFocus(-1),
      "Home"       -> focusEdge(false),
      "End"        -> focusEdge(true),
      _ -> {}
    }
    // The whole difference from Tabs is this line. `wrap` is the bare layout
    // flag (not `wrap: true`, which does not parse), and `gap: 0px` is what
    // lets the per-tab rule below be the separator — a gap plus a rule would
    // leave the line floating between two tabs instead of dividing them.
    layout: horizontal, gap: 0px, align: center, wrap
    background: stripBg
    border: stripBorder
    border-bottom: stripBorderBot
    shadow: stripShadow
    border-radius: stripRadius
    padding: stripPad

    each tabs as tab (tab.id) {
      TabsItem(
        tab: tab
        active: tab.id == activeTab
        variant: variant
        tabStop: tab.id == tabStopId
        focused: tab.id == focusedId
        countTone: countTone
        size: size
        labelScale: labelScale
        // Unconditional, with no `overflow` to consult: a packed strip is a
        // flex row of content-sized tabs, so every tab IS max-content and the
        // rule that holds for `Tabs(overflow: 'scroll')` holds here always.
        labelNoWrap: true
        fillColumn: false
        divider: tab.id != lastId
      ) {
        on change(id): pickTab(id)
      }
    }
  }
}

// One tab button. Styling that depends on `active` (which changes at runtime)
// lives in @computed so it re-evaluates reactively — inline ternaries on a
// changing prop get stuck stale (see pilot-detail.spec PilotTab note).
//
// Renders a real <button role="tab"> carrying aria-selected. It was a
// `block { on click }` — a <div> — until 0.4.0: not focusable, not
// keyboard-activatable, and announced as nothing, so a tab strip built on this
// component could not be operated without a mouse. The button primitive needs
// its browser chrome zeroed (border/background/padding) to keep the previous
// visual output byte-for-byte; the compiler already emits
// `style.fontFamily = 'inherit'` for buttons, so typography is unaffected.
component TabsItem(tab: object, active: boolean = false, variant: string = "pill",
                   tabStop: boolean = true, focused: boolean = false,
                   countTone: string = "state", size: string = "md",
                   fillColumn: boolean = true, divider: boolean = false,
                   labelScale: string = "", labelNoWrap: boolean = false,
                   grouped: boolean = false) {
  // Below 768px an underline tab is a 44px touch target (Vector I-10127), the
  // floor Button's `touch` gives (spec#538). The strip is drawn as before at
  // 768px and up; a phone's tab row is 44px tall, its type unchanged. Pill and
  // segmented strips are left alone: a segmented strip sits in a toolbar row
  // beside 32px controls.
  @viewport { md: 768px }

  @computed {
    touchMinHeight: variant == 'underline' && !md ? '44px' : ''
    // The ONLY thing size changes. The radius, the borders and the count badge
    // are untouched, so a small strip is the same control drawn tighter rather
    // than a second design.
    // A segmented item at sm is 1px: its 24px line and 1px borders make a
    // 28px segment, so the 2px track stands 32px beside a small Select or
    // Button. Before (Vector I-5991) it kept 6px at sm too, and the track was
    // 42px, the very height `size` exists to bring down.
    padY:        variant == 'segmented' ? (size == 'sm' ? 1px : 6px) : (size == 'sm' ? (variant == 'pill' ? 4px : 5px) : (variant == 'pill' ? 9px : 10px))
    padX:        variant == 'segmented' ? 12px : (size == 'sm' ? (variant == 'pill' ? 10px : 12px) : (variant == 'pill' ? 12px : 16px))
    itemRadius:  variant == 'pill' ? 8px : (variant == 'segmented' ? 7px : 0px)
    // pill: filled chip when active. underline: no chip. segmented: the
    // active segment is a raised SURFACE chip on the sunken track — neutral,
    // not the accent, the way the native control draws it; the accent stays
    // for things that act.
    itemBg:      (variant == 'pill' && active) ? semantic.interactive-bg
                   : ((variant == 'segmented' && active) ? semantic.surface : 'transparent')
    itemShadow:  (variant == 'segmented' && active) ? '0 1px 3px rgba(0,0,0,0.12), 0 0 0 0.5px rgba(0,0,0,0.04)' : 'none'
    // The chip's edge is the theme's interactive edge (the Alert's and the
    // grouped cell's), not a literal pale blue that outlined every themed chip
    // in blue (spec#244).
    itemBorder:  (variant == 'pill' && active) ? borders.interactive : '1px solid transparent'
    // underline: 2px indicator on the bottom. pill: keep bottom consistent
    // with the other three sides so the chip border is uniform.
    itemBorderBot: variant == 'underline'
                     ? (active ? ('2px solid ' + semantic.interactive) : '2px solid transparent')
                     : ((variant == 'pill' && active) ? borders.interactive : '1px solid transparent')
    hoverBg:     active ? (variant == 'pill' ? semantic.interactive-bg : (variant == 'segmented' ? semantic.surface : 'transparent'))
                   : (variant == 'segmented' ? 'transparent' : semantic.surface-hover)
    // The active label on the interactive tint (the pill's chip, or an
    // underline grouped cell, whose fill is interactive-bg) is
    // interactive-text, the shade a theme derives to read at 4.5:1 on that
    // tint (spec#244). interactive-hover, kept for an underline tab on the
    // bare strip, sat under 2:1 there in dark and bright-accent themes.
    // `grouped` is passed by Tabs: `fillColumn: false` alone cannot say it,
    // since PackedTabs passes that too.
    onTint:      active && (variant == 'pill' || (variant == 'underline' && grouped))
    activeFg:    variant == 'segmented' ? semantic.text-primary : (onTint ? semantic.interactive-text : semantic.interactive-hover)
    fg:          active ? activeFg : semantic.text-secondary
    iconFg:      active ? activeFg : semantic.text-tertiary
    // Count badge. toString guards a null (the badge is hidden then anyway, but
    // the computed still evaluates).
    countText: tab.count != null ? toString(tab.count) : ''
    // Two tones, because a count means two different things depending on the
    // strip:
    //
    //   'state'  (default) — tinted with the TAB's own state, so it reads as
    //            part of the tab. Right when the count is a property of the
    //            thing you are looking at ("Documents 12"): the number is
    //            context for the tab you are on, and the tabs you are not on
    //            should recede.
    //
    //   'strong' — one fixed solid fill in BOTH states. Right when the strip is
    //            a set of QUEUES and the count is the work outstanding: under
    //            'state' a busy queue you are not standing on renders in the
    //            quietest colour on the strip, which is backwards — the whole
    //            reason to show the number is that it should pull you to a tab
    //            you are NOT on.
    //
    // The strong fill is tokenised rather than hard-coded because it has to
    // carry contrast against BOTH the active pill and the bare strip, in every
    // theme an app ships — one literal cannot do that. Apps override
    // `tab.countStrongBg` / `tab.countStrongColor`; the defaults are neutral
    // slate so they sit correctly under any accent hue.
    countBg:   countTone == 'strong'
                 ? token.tab-countStrongBg
                 : (active ? semantic.interactive-bg : semantic.surface-hover)
    countFg:   countTone == 'strong'
                 ? token.tab-countStrongColor
                 : (active ? semantic.interactive-text : semantic.text-tertiary)
    // Conditional attribute values must be named computeds, not inline
    // ternaries at the property.
    tabStopOrder: tabStop ? '0' : '-1'

    // ── label fit: a strip holds its HEIGHT ───────────────────────────
    //
    // Two knobs, and neither of them wraps anything.
    //
    // `labelNoWrap` is set by a caller whose columns are `max-content` —
    // `Tabs(overflow: 'scroll')` and every PackedTabs. There the column is
    // defined as "as wide as the content", so the label has nothing to break
    // against and a second line is a bug rather than a fit: it is what a
    // squeezed flex parent produces, and it silently makes the whole strip
    // taller, since the strip is as tall as its tallest tab. Declaring nowrap
    // turns that from unlikely into impossible. A 'wrap' or 'grow' strip does
    // bound its columns, so it keeps the default and may still break a label.
    //
    // `labelScale` is how a tight strip gets narrower instead: it steps the
    // type down. A RATIO, not a size — the label carries no font-size of its
    // own (the static `style: type.body-sm` contributes weight and
    // line-height, and the size is inherited through the button, which is
    // `font-size: inherit`), so there is no absolute value here to step down
    // FROM. A px token would REPLACE an inherited size rather than reduce it,
    // and could just as easily grow the label: measured, `token.tab-fontSize`
    // rendered at 14px against the 11.2px it inherited. `em` resolves against
    // the parent's computed size, so one ratio is one step down in any theme
    // at any base size.
    //
    // THE OFF ARM IS THE EMPTY STRING, not 'normal' / 'inherit' / 'initial'.
    // `bindStyle` assigns straight onto the CSSOM (`node.style[prop] = v`),
    // and assigning '' REMOVES the declaration — so a caller that names
    // neither prop emits no style at all and its label markup is byte-for-byte
    // what it was. That is not a nicety: every un-adorned caller of Tabs on
    // the registry is frozen against a baseline in tabs-adornment.test.ts, and
    // a CSS-default-but-present declaration would fail it while changing
    // nothing visually. `labelScale` is already a string, so its own off arm
    // is the default — no ternary needed.
    //
    // NO text-align here, and not by preference: `text-align` is an ENUM
    // property taking a LITERAL, so it cannot be bound to a computed at all
    // (`text-align expects one of: ...`).
    labelWhiteSpace: labelNoWrap ? 'nowrap' : ''
    labelFontSize:   labelScale

    // `width: 100%` is what makes a tab fill its grid column — a <button> does
    // not stretch on its own. In a PACKED strip there is no column to fill:
    // the tab IS its label, and 100% would resolve against the flex container
    // and hand every tab the whole row. Defaults true, so Tabs is unchanged.
    itemWidth: fillColumn ? '100%' : 'auto'

    // The packed strip separates tabs with a rule instead of a gap. Written as
    // a full border shorthand rather than a colour, because `none` has to be
    // expressible: a transparent 1px would still widen every tab in every
    // existing strip by 1px, which is exactly the silent reflow the fillColumn
    // default above is avoiding. Declared AFTER `border` / `border-bottom`
    // below — a reactive border shorthand clobbers longhands written under it.
    itemBorderRight: divider ? ('1px solid ' + semantic.border) : 'none'
  }

  button {
    role: "tab"
    // Pass the boolean, not a 'true'/'false' string — a binding only removes an
    // attribute when the value is null, so false correctly sets "false"
    // (ai-reference §31b). Reactive, so it re-announces on every switch.
    aria-selected: active
    // Roving tabindex — only the strip's single tab stop is reachable by Tab;
    // the rest are reached with the arrow keys.
    tabindex: tabStopOrder
    // Moves DOM focus here when the arrows select this tab. `focus:` fires on
    // the false→true transition, so it never grabs focus on mount (focusedId
    // starts empty and no tab is `focused`).
    focus: focused
    layout: horizontal, gap: 8px, align: center, justify: center
    cursor: 'pointer'
    // The button's own chrome, zeroed so the styling below is the only thing
    // that paints. width:100% keeps a grid item filling its column exactly as
    // the div did (a button does not stretch on its own) — see itemWidth.
    width: itemWidth
    padding-y: padY
    padding-x: padX
    border-radius: itemRadius
    background: itemBg
    border: itemBorder
    border-bottom: itemBorderBot
    border-right: itemBorderRight
    shadow: itemShadow
    min-height: touchMinHeight
    on click: emit("change", tab.id)
    on hover {
      background: hoverBg
    }

    // Icon is optional — wrapped so a missing icon claims no space.
    block {
      visibility: tab.icon != null
      Icon(name: tab.icon, size: 14, color: iconFg)
    }
    text(tab.label) {
      style: variant == 'segmented' ? (active ? type.body-sm-strong : type.body-sm) : type.body-sm-strong
      color: fg
      // Both are empty unless the caller asked for them — see the computeds.
      // No `max-width`: a cap is what made a label wrap in the first place, and
      // nothing here wants that any more.
      font-size: labelFontSize
      white-space: labelWhiteSpace
    }
    // Optional count badge ("Documents 12"). Absent unless a tab supplies
    // `count`, so every existing caller renders byte-for-byte as before.
    //
    // The height is FIXED rather than left to the badge's padding. A padded
    // badge is taller than the bare label, and this row is align:center, so a
    // strip mixing counted and uncounted tabs would centre their labels on two
    // different baselines — the counted ones sitting a few px higher. Pinning
    // the badge to the label's own line box keeps every label on one baseline
    // whether or not it has a count.
    //
    // The count is centred inside that fixed height with `layout: … align:
    // center`, NOT a line-height. `line-height` is not a Spec property — it
    // comes from the `style:` type token — so `line-height: 18px` here was a
    // parse error, which made resolveSpecComponents drop this whole file and
    // silently omit Tabs from every consumer's bundle.
    block {
      visibility: tab.count != null
      layout: horizontal, align: center, justify: center
      padding-x: 6px
      height: 18px
      border-radius: '9px'
      background: countBg
      text(countText) {
        style: type.label-xs-strong
        color: countFg
      }
    }
  }
}

// More, the button at the end of a `Tabs(overflow: 'more')` row. Drawn with
// TabsItem's padding, edges and type for the same variant and size, so the
// strip is exactly as tall with it as without it, and it reads as one more
// tab rather than a toolbar button. Never active: the active tab always stands
// in the row. `open` gives it the hover tint while its menu is open.
//
// A menu button: aria-haspopup="menu" and aria-expanded. `name` is its
// accessible name ("More tabs"); the visible word is `label`.
component TabsMoreButton(label: text = "More", name: text = "", open: boolean = false,
                         variant: string = "pill", size: string = "md", labelScale: string = "") {
  @viewport { md: 768px }

  @computed {
    // TabsItem's own formulas, so the two stay the same height.
    touchMinHeight: variant == 'underline' && !md ? '44px' : ''
    padY:       variant == 'segmented' ? (size == 'sm' ? 1px : 6px) : (size == 'sm' ? (variant == 'pill' ? 4px : 5px) : (variant == 'pill' ? 9px : 10px))
    padX:       variant == 'segmented' ? 12px : (size == 'sm' ? (variant == 'pill' ? 10px : 12px) : (variant == 'pill' ? 12px : 16px))
    itemRadius: variant == 'pill' ? 8px : (variant == 'segmented' ? 7px : 0px)
    // An underline tab's 2px indicator line, kept transparent.
    itemBorderBot: variant == 'underline' ? '2px solid transparent' : '1px solid transparent'
    // Open: the hover tint, rounded at the top on an underline strip so it
    // reads as a tab lifted off the line.
    openRadius: variant == 'underline' ? '6px 6px 0 0' : itemRadius
    bg:         open ? semantic.surface-hover : 'transparent'
    fg:         open ? semantic.text-primary : semantic.text-secondary
    labelFontSize: labelScale
    ariaName:   name != '' ? name : null
  }

  button {
    aria-haspopup: 'menu'
    aria-expanded: open
    aria-label: ariaName
    data-tabs-more: 'true'
    layout: horizontal, gap: 6px, align: center, justify: center
    cursor: 'pointer'
    padding-y: padY
    padding-x: padX
    border-radius: openRadius
    background: bg
    border: '1px solid transparent'
    border-bottom: itemBorderBot
    min-height: touchMinHeight
    on click: emit("toggle")
    on hover {
      background: semantic.surface-hover
    }
    text(label) {
      style: type.body-sm-strong
      color: fg
      font-size: labelFontSize
      white-space: 'nowrap'
    }
    Icon(name: 'chevron-down', size: 14, color: semantic.text-tertiary)
  }
}

// One row of a More menu: a hidden tab's icon, label and count, as the row
// would have drawn them. A menuitem, reached by the menu's arrow keys
// (`focused`), never by Tab (tabindex -1). Emits pick(id).
// The focused row draws the approved mockup's keyboard ring (I-7192): 2px of
// the interactive blue inside the row's corners, in place of the browser's
// dark outline, which no row draws. `ring` is off while the mouse opened the
// menu, so a mouse user sees only the hover tint.
component TabsMenuRow(tab: object, focused: boolean = false, ring: boolean = false, countTone: string = "state") {
  @computed {
    countText: tab.count != null ? toString(tab.count) : ''
    // The inactive tab's badge, as TabsItem draws it, or the strip's strong
    // fill when it asked for one.
    countBg: countTone == 'strong' ? token.tab-countStrongBg : semantic.surface-hover
    countFg: countTone == 'strong' ? token.tab-countStrongColor : semantic.text-tertiary
    // A border, not an inset shadow: Android draws `inset` as an elevation.
    // Always 2px wide (transparent off the ring), inside 2px less padding, so
    // the ring never moves the row's content.
    ringBorder: '2px solid ' + (focused && ring ? semantic.interactive : 'transparent')
  }

  button {
    role: 'menuitem'
    tabindex: '-1'
    focus: focused
    data-tab-id: tab.id
    width: 100%
    layout: horizontal, gap: 12px, align: center
    padding: 5px 8px
    border: ringBorder
    border-radius: 6px
    background: 'transparent'
    outline: 'none'
    cursor: 'pointer'
    on hover { background: semantic.surface-hover }
    on click: emit("pick", tab.id)

    block {
      visibility: tab.icon != null
      Icon(name: tab.icon, size: 14, color: semantic.text-tertiary)
    }
    text(tab.label) {
      style: type.body-sm
      color: semantic.text-primary
      grow: true
      text-align: start
      white-space: 'nowrap'
    }
    block {
      visibility: tab.count != null
      layout: horizontal, align: center, justify: center
      padding-x: 6px
      height: 18px
      border-radius: '9px'
      background: countBg
      text(countText) {
        style: type.label-xs-strong
        color: countFg
      }
    }
  }
}
