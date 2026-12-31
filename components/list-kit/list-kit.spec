// The list card kit: one toolbar for a list in a card (moved from Vector's
// web-spec/src/components/kit/list-kit.spec, I-7039 / I-7064, so another app
// and the phone emitters reuse it instead of copying it).
//
// A list sits in a card whose top bar is ONE toolbar:
//
//   [Search] [Show ▾] [Filters]  ·····  [Sort ▾] [Columns] [⋯] [Main action]
//   (chips of what is applied, and Clear all, only while something is)
//
// A page leaves out a slot it has nothing for; it never moves a control
// somewhere else. On a phone: Search · Show ▾ · Filters · ⋯, Sort and
// Columns inside ⋯.
//
// The pieces:
//   ListToolbar     the bar: a search box, then `start` and `end` slots
//   ListToolButton  a toolbar button; `set` fills it (a non-default pick)
//   ListPickMenu    Show ▾ and Sort ▾: one of N, counts in the menu
//   ListPanel       a desktop panel under its trigger (Filters, Columns),
//                   with a title, a scrolling body and a fixed foot
//   ListSheet       the same on a phone, a bottom sheet
//   AppliedFilters  the chips row with Clear all
//   ColumnsList     grouped column switches, for a Columns panel or sheet
//   ListColumnsFoot a Columns panel's foot: whose columns, Reset, a hint, Done
//
// ListPickRow, ListFilterChip and ListEyebrow are this file's own parts. The
// last two draw exactly what Vector's RemovableChip (shape 'pill') and
// SectionEyebrow (size 'label-xs') drew, so the move changes no pixel.

@extern { menuFocusTrigger } from "@spec/components/anchored-menu.js"

// A pick menu's rows (Show, Sort): each item as given, marked `on` when it is
// the picked one. A heading row (`heading: true`) is a label, never a pick.
fn listKitPickRows(items, value) {
  return items |> map(i => ({
    key: i.key,
    label: i.label,
    heading: i.heading == true,
    count: i.count != null && i.count >= 0 ? "{i.count}" : '',
    on: i.heading != true && i.key == value
  }))
}

// The item a menu stands on, else null.
fn listKitPicked(items, value) {
  return items |> find(i => i.heading != true && i.key == value)
}

// The first pickable key: the menu's default ("All", "Last Name").
fn listKitFirstKey(items) {
  let picks = items |> filter(i => i.heading != true)
  return length(picks) > 0 ? picks[0].key : ''
}

// The bar. `query` is the search box's text (the page owns it, so a tab
// change can keep or clear it); every keystroke emits `search`. `compact`
// is the phone: the box takes what the buttons leave, and the spacer between
// `start` and `end` goes. `touch` is TextInput's: below 768px the search box
// is drawn 44px tall, a finger-high target on a phone (menu#8); off, and from
// 768px up, nothing changes. `wrap` lets the controls run onto a second line
// when the bar is too narrow for them, for a bar of wide pickers.
//
// The bar is slim (spec#594, from Vector's I-10905). From 768px up it is 43px
// tall while its controls fit on one line, its bottom rule included (in an app
// whose boxes are `border-box`, as `spec dev`'s are; Spec cannot set
// box-sizing). On a phone it has no floor: 6px above the controls keeps a
// 32px button's 44px tap area clear of the card's clipped top edge.
component ListToolbar(query: string = '', searchLabel: text = 'Search', searchName: text = '', searchable: boolean = true, compact: boolean = false, touch: boolean = false, wrap: boolean = false) {
  @computed {
    name: searchName != '' ? searchName : searchLabel
    boxWidth: compact ? '100%' : '220px'
    boxMin: compact ? '0px' : '140px'
  }
  block {
    layout: horizontal, gap: 8px, align: center, wrap: wrap
    padding-x: 10px
    padding-top: responsive(6px, md: 2px)
    padding-bottom: responsive(4px, md: 2px)
    min-height: responsive(0px, md: 43px)
    border-bottom: borders.default
    data-list-toolbar: '1'
    block {
      visibility: searchable
      width: boxWidth
      min-width: boxMin
      TextInput(type: 'search', icon: 'search', size: 'sm', value: query, placeholder: searchLabel, ariaLabel: name, touch: touch) {
        on change(v): emit("search", v)
      }
    }
    @slot("start")
    block {
      visibility: !compact
      grow: true
    }
    @slot("end")
  }
}

// One toolbar button. `set` fills it in the interactive tint: Show on a pick
// other than its first, Filters with a filter applied, a panel that is open.
// `count` follows the label in the button's own color (Show's "Needs
// attention 4"); `badge` is a filled count (Filters 2). Emits `press`; inside
// a Popover's trigger the Popover opens it and `press` is ignored.
//
// Below 768px its tap area is at least 44px tall, and 44px wide when it is
// icon-only (the ⋯), while the drawn box stays 32px (Vector #7149: mechanics
// with dirty hands in the hangar). A transparent, aria-hidden box centered on
// the button and at least 44 x 44 takes the taps around it; a tap on it is a
// tap on the button. It reaches 6px past the button above and below: the
// toolbar's 6px top padding holds it above, and below, past the 4px padding,
// its last 2px lie over the bar's rule and the first row. The 8px gap holds
// the 5px beside the ⋯. At 768px and up it is exactly the drawn box, so the
// clickable area is what you see.
component ListToolButton(label: text, icon: string = '', chevron: boolean = false, set: boolean = false, count: string = '', badge: string = '', ariaLabel: text = '', iconOnly: boolean = false, haspopup: string = 'dialog', expanded: boolean = false) {
  @computed {
    bg: set ? semantic.interactive-bg : semantic.surface
    hoverBg: set ? semantic.interactive-bg-strong : semantic.surface-hover
    fg: set ? semantic.interactive-text : semantic.text-primary
    ring: set ? borders.interactive : borders.strong
    countColor: set ? semantic.interactive-text : semantic.text-tertiary
    name: ariaLabel != '' ? ariaLabel : label
    hasCount: count != ''
    hasBadge: badge != ''
    hasIcon: icon != ''
    showLabel: !iconOnly
    padX: iconOnly ? '8px' : '11px'
  }
  button {
    position: relative
    height: 32px
    padding-y: 0
    padding-x: padX
    border: ring
    border-radius: 8px
    // A literal radius makes the compiler clip the box's children
    // (`overflow: clip`), which would cut the phone's tap area back to the
    // drawn box. Nothing inside reaches the corners, so nothing needs it.
    overflow: 'visible'
    background: bg
    cursor: 'pointer'
    layout: horizontal, gap: 6px, align: center
    aria-label: name
    aria-haspopup: haspopup
    aria-expanded: expanded
    on hover { background: hoverBg }
    on click: emit("press")
    // The phone's tap area (see the header).
    block {
      position: absolute
      top: 50%
      left: 50%
      width: 100%
      height: 100%
      min-width: responsive(44px, md: 0px)
      min-height: responsive(44px, md: 0px)
      transform: 'translate(-50%, -50%)'
      aria-hidden: 'true'
      data-touch-target: '1'
    }
    block {
      visibility: hasIcon
      layout: horizontal, align: center
      Icon(name: icon, size: 16, color: fg)
    }
    text(label) { visibility: showLabel, color: fg, style: type.body-md, white-space: 'nowrap' }
    text(count) { visibility: hasCount, color: countColor, style: type.body-md, white-space: 'nowrap' }
    block {
      visibility: hasBadge
      layout: horizontal, align: center
      padding: 0 6px
      border-radius: 999px
      background: semantic.interactive
      text(badge) { color: semantic.on-interactive, style: type.label-xs }
    }
    block {
      visibility: chevron
      layout: horizontal, align: center
      Icon(name: 'chevron-down', size: 14, color: fg)
    }
  }
}

// Show ▾ and Sort ▾. `items` is [{ key, label, count?, heading? }]; a heading
// is a small label between picks ("Seat"). The trigger reads
// "<prefix>: <picked label>" (just the prefix when `compact`); with `tint`
// a pick other than the first fills it and carries its count. Emits
// pick(key). The menu is one of N, so its rows are menuitemradio.
component ListPickMenu(items: list = [], value: string = '', prefix: text = '', compact: boolean = false, tint: boolean = true) {
  @computed {
    rows: listKitPickRows(items, value)
    picked: listKitPicked(items, value)
    pickedLabel: picked != null ? picked.label : ''
    isSet: tint && value != listKitFirstKey(items)
    triggerLabel: compact ? prefix : prefix + ': ' + pickedLabel
    pickedCount: picked != null && picked.count != null && picked.count >= 0 ? "{picked.count}" : ''
    countText: isSet && !compact ? pickedCount : ''
    name: prefix + ': ' + pickedLabel
  }
  Popover(placement: 'bottom', closeOnContentClick: true, lazy: true) {
    slot("trigger") {
      ListToolButton(label: triggerLabel, chevron: true, set: isSet, count: countText, ariaLabel: name, haspopup: 'menu')
    }
    slot("content") {
      block {
        layout: vertical, gap: 1px
        min-width: 200px
        role: 'menu'
        aria-label: prefix
        data-list-pick-menu: '1'
        each rows as m (m.key) {
          block {
            visibility: m.heading
            padding: 8px 10px 2px
            ListEyebrow(label: m.label)
          }
          block {
            visibility: !m.heading
            layout: vertical
            ListPickRow(row: m) {
              on pick(k): emit("pick", k)
            }
          }
        }
      }
    }
  }
}

// One pick in a ListPickMenu: its label and count, tinted when picked.
component ListPickRow(row: object) {
  @computed {
    bg: row.on ? semantic.interactive-bg : 'transparent'
    fg: row.on ? semantic.interactive-text : semantic.text-primary
    countFg: row.on ? semantic.interactive-text : semantic.text-tertiary
  }
  button {
    width: 100%
    layout: horizontal, gap: 16px, align: center
    padding: 7px 10px
    border: 'none'
    border-radius: 6px
    background: bg
    cursor: 'pointer'
    role: 'menuitemradio'
    aria-checked: row.on
    data-list-pick: row.key
    on hover { background: semantic.surface-hover }
    on click: emit("pick", row.key)
    text(row.label) { color: fg, style: type.body-sm, grow: true, text-align: start }
    text(row.count) { color: countFg, style: type.mono-sm }
  }
}

// A desktop panel under its trigger (Filters, Columns): the caller owns
// `open` (so Done can close it) and puts the trigger in slot "trigger", the
// body in its children and the buttons in slot "foot". The body scrolls
// inside `maxHeight`; the title and the foot stay put. A click outside or
// Escape emits `close` (Escape puts focus back on the trigger).
// `placement` is the panel's `anchor:`: 'bottom' (the default) starts it at
// the trigger's left edge; 'bottom-end' lines its right edge up with the
// trigger's, for a trigger at the right end of the toolbar (Vector Crew's
// Columns, I-7062).
component ListPanel(open: boolean = false, title: text = '', width: string = '320px', maxHeight: string = 'min(560px, calc(100dvh - 120px))', placement: string = 'bottom') {
  @actions {
    onKey(event) {
      if event.key != 'Escape' || open == false { return }
      event.stopPropagation()
      emit("close")
      menuFocusTrigger(event)
    }
  }
  block {
    inline: true
    on key-down(event): onKey(event)
    block {
      data-menu-trigger: 'true'
      @slot("trigger")
    }
    block {
      visibility: open
      anchor: placement
      width: width
      max-height: maxHeight
      background: semantic.surface
      border: borders.default
      border-radius: 10px
      shadow: elevation.floating
      z-index: 200
      layout: vertical
      role: 'dialog'
      aria-label: title
      data-list-panel: title
      block {
        padding: 12px 12px 4px
        text(title) { color: semantic.text-tertiary, style: type.label-sm }
      }
      block {
        layout: vertical
        grow: true
        min-height: 0
        overflow: auto
        padding: 0 12px
        @children
      }
      block {
        visibility: hasSlot("foot")
        layout: vertical, gap: 6px
        border-top: borders.default
        padding: 8px 12px 10px
        @slot("foot")
      }
    }
    block {
      visibility: open
      position: 'fixed'
      top: 0px
      left: 0px
      right: 0px
      bottom: 0px
      z-index: 190
      tabindex: "-1"
      cursor: 'default'
      on click: emit("close")
    }
  }
}

// The phone's panel: a bottom sheet with the title, a scrolling body and a
// fixed foot. Emits `close` (a swipe down or the scrim).
component ListSheet(open: boolean = false, title: text = '') {
  BottomSheet(open: open, fitContent: true, showHandle: false, ariaLabel: title) {
    on close: emit("close")
    block {
      layout: vertical
      max-height: '85dvh'
      data-list-sheet: title
      block {
        padding: 14px 16px 6px
        text(title) { color: semantic.text-primary, style: type.body-md-strong }
      }
      block {
        layout: vertical
        grow: true
        min-height: 0
        overflow: auto
        padding: 0 16px
        @children
      }
      block {
        visibility: hasSlot("foot")
        layout: vertical, gap: 8px
        border-top: borders.default
        padding: 10px 16px 18px
        @slot("foot")
      }
    }
  }
}

// What is applied, as chips under the toolbar, each with its ✕, then Clear
// all. Takes no room while `chips` is empty. `chips` is [{ key, label }];
// emits remove(key) and clearAll.
component AppliedFilters(chips: list = []) {
  @computed {
    any: length(chips) > 0
  }
  block {
    visibility: any
    layout: horizontal, gap: 6px, align: center, wrap
    padding: 7px 10px
    border-bottom: borders.subtle
    role: 'group'
    aria-label: 'Applied filters'
    data-applied-filters: '1'
    each chips as c (c.key) {
      ListFilterChip(label: c.label, value: c.key) {
        on remove(v): emit("remove", v)
      }
    }
    Button(label: 'Clear All', variant: 'link', size: 'sm') { on click: emit("clearAll") }
  }
}

// A Columns panel's body: the grid's headings, each with its columns, a
// switch per column. `groups` is [{ key, label, rows: [{ key, label, name,
// shown }] }]; `label` is the column's heading words, `name` what it is
// written out. Emits toggle({ key, show }).
//
// `movable` (Vector's Fleet, I-7066: its columns reorder) draws a ← and → per
// row, which emit move({ key, dir }) with dir -1 or 1; a row then also
// carries `first` and `last`, which grey the arrow that has nowhere to go.
// The page owns the order. Off by default, which is what Crew draws.
component ColumnsList(groups: list = [], movable: boolean = false) {
  block {
    layout: vertical
    data-columns-list: '1'
    each groups as g (g.key) {
      block {
        padding: 10px 0 4px
        ListEyebrow(label: g.label)
      }
      each g.rows as r (r.key) {
        block {
          layout: horizontal, gap: 10px, align: center
          padding: 6px 0
          border-top: borders.subtle
          data-column-row: r.key
          block {
            layout: vertical, gap: 1px
            grow: true
            min-width: 0
            text(r.label) { color: semantic.text-primary, style: type.body-sm }
            text(r.name) { color: semantic.text-tertiary, style: type.label-sm }
          }
          block {
            visibility: movable
            layout: horizontal, gap: 2px, align: center
            Button(label: t("Move {r.label} left"), variant: 'ghost', size: 'sm', iconOnly: 'arrow-left', disabled: r.first == true) {
              on click: emit("move", { key: r.key, dir: -1 })
            }
            Button(label: t("Move {r.label} right"), variant: 'ghost', size: 'sm', iconOnly: 'arrow-right', disabled: r.last == true) {
              on click: emit("move", { key: r.key, dir: 1 })
            }
          }
          Toggle(label: '', checked: r.shown, ariaLabel: r.name) {
            on change(v): emit("toggle", { key: r.key, show: v })
          }
        }
      }
    }
  }
}

// A Columns panel's foot, for a list whose columns are the viewer's own with
// no operator default: whose columns these are (`own`), the way back to the
// standard set, an optional `hint` line, and Done. Emits reset, done. Put it in
// the panel's or sheet's `foot` slot. Vector's Fleet and Work orders (I-7068,
// moved here in I-7104); a page whose foot also sets an operator default
// (Vector's Crew) draws its own.
component ListColumnsFoot(own: boolean = false, hint: text = '') {
  @computed {
    hasHint: hint != ''
  }
  block {
    layout: vertical, gap: 6px
    data-list-columns-foot: '1'
    match own {
      true -> {
        block {
          layout: horizontal, gap: 4px, align: center, wrap
          text('Your own columns.') { color: semantic.text-tertiary, style: type.label-sm }
          Button(label: 'Reset to the Standard Columns', variant: 'link', size: 'sm') { on click: emit("reset") }
        }
      }
      _ -> {
        block {
          text('The standard columns. A change here is yours alone.') { color: semantic.text-tertiary, style: type.label-sm }
        }
      }
    }
    block {
      visibility: hasHint
      text(hint) { color: semantic.text-tertiary, style: type.label-sm }
    }
    block {
      layout: horizontal, justify: end
      Button(label: 'Done', variant: 'ghost', size: 'sm') { on click: emit("done") }
    }
  }
}

// One applied filter: its words and a ✕ that emits remove(value). The pill is
// a plain block holding the ✕ button (a button inside a button is invalid).
component ListFilterChip(label: text, value: string = '') {
  @computed {
    removeAria: t("Remove {label}")
  }
  block {
    padding-y: 3px
    padding-x: 4px
    padding-left: 9px
    border-radius: 999px
    background: semantic.interactive-bg
    border: borders.interactive
    layout: horizontal, gap: 4px, align: center
    data-applied-filter: value
    text(label) { color: semantic.interactive-text, style: type.label-sm-strong, white-space: 'nowrap' }
    Button(label: removeAria, iconOnly: 'x', variant: 'ghost', size: 'sm') {
      on click: emit("remove", value)
    }
  }
}

// The small heading over a group of rows ("Seat", a column group): written
// in sentence case and painted uppercase, so a screen reader reads the word.
component ListEyebrow(label: text) {
  block {
    layout: vertical
    text(label) {
      color: semantic.text-tertiary
      style: type.label-xs-strong
      letter-spacing: '0.06em'
      text-transform: 'uppercase'
    }
  }
}
