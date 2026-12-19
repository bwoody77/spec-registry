// ErrorLine — a destructive message line that a screen reader HEARS.
// ErrorBox — the same line painted as the Alert's destructive box.
//
// Moved here from Vector's kit (spec#311) so every Spec app stops hand-rolling
// its error lines. The behavior below is the kit's, unchanged.
//
// ── Why a component ─────────────────────────────────────────────────────────
//
// The line IS its own live region. The usual hand-written error line is
// `block { visibility: err != ''  text(err) }`. Spec's `visibility:` compiles
// to display:none, and a live region that enters the accessibility tree
// together with its text is never announced: it has to exist, unhidden,
// BEFORE the change it reports. Putting `aria-live` on that gated block
// claims an announcement and delivers silence.
//
// So this block is never hidden. While it holds no words it is taken out of
// the flow (position: absolute, no padding): an empty box that takes no room
// and, being out of flow, no `gap` from a flex parent either, so a card with
// no error looks exactly as it would with the hidden block. When a message
// arrives the SAME node steps into the flow and its text changes, which is
// what a live region reports.
//
// `role: 'alert'` (assertive), not a polite status: a save the user just asked
// for did not happen, it fires once per attempt, and they need it before they
// move on. A host clears the message as each attempt starts, so failing twice
// in a row speaks twice: the region goes '' and back.
//
// ── The same failure twice ──────────────────────────────────────────────────
//
// The line makes sure the page SEES that ''. A check that fails without a
// request clears and refills in one action, and Spec writes the DOM once per
// frame, so the region would go from the words to the same words and a screen
// reader would hear nothing the second time. The words therefore live in
// `elText`, not `message`: a message that arrives within 100ms of an empty one
// waits out those 100ms with the line empty, so the empty state reaches the
// page first. A first error, or a different one, shows at once.
//
// While the words wait, `elStandIn` paints them in the line's place, as
// TextInput's `errStandIn` does: the same box, pads, margins, size and color,
// aria-hidden, so a boxed line (ErrorBox) does not blink and the form under it
// does not jump. The copy sits OUTSIDE the region, beside it: inside, its
// words would be the region's text and the '' would never reach the page. So
// the line's root is a plain host block (`data-error-line-host`) holding the
// region and the copy. Two root blocks would not do: a component with two
// keeps its mount wrapper as a real box, and that box takes a flex gap from
// the card while the line is empty. The host takes the region's old job
// instead: out of the flow (position: absolute, no box) unless the line or
// its copy shows. The copy is display:none otherwise, so a quiet page holds no
// hidden words. A test that measures the card with the whole host hidden
// fails a copy left showing.
//
// The clear is still the host's: the same words set again without a change in
// between change nothing here. Words that are a computed have no '' to set, so
// the action switches a flag off and straight back on instead; the flag
// reaches the line only, and whatever else gates on the refusal reads the real
// value.
//
// On iOS SwiftUI draws the host's last write only, so a clear and a refill in
// one action reach this line as no change. The Swift emitter counts each time
// what `message` reads empties or fills, and the region says its words again
// when both happened between two draws (spec#575). A phone screen that refills
// a tick later instead still works: an empty message takes the line out of the
// view, the copy paints the words through the empty moment, hidden from
// VoiceOver (accessibilityHidden), and the region speaks when it comes back.
// The Swift emitter reads the host as its region, so a mount is still left out
// while its message is empty.
//
// Not Alert: Alert is a tinted box and deliberately has no role (its header
// says why). A failure drawn as a tinted box passes background / border /
// radius here instead (or uses ErrorBox), so the box, the region and the
// words stay one node. Alert inside a role=alert wrapper would be the
// gated-block shape again: the box appears together with its words.
//
// Not LiveAnnouncer beside a visible line: that is two copies of the words,
// and a screen reader browsing the card reads both. One node does both jobs.
//
// ── Color ───────────────────────────────────────────────────────────────────
//
// One red. The line draws semantic.destructive, and that is the error red.
// There is no tone prop, and a caller passes no semantic.destructive… color:
// `color` (below) is for an app's own dialect, never a second red.
//
// On a tint the words are semantic.destructive-text. A line that paints a
// `background` (ErrorBox, and every line passing destructive-bg) puts its
// words on the pale pink, where semantic.destructive measures 4.41:1, under
// AA's 4.5:1 for body text; destructive-text is 7.60:1 there, and Alert's
// destructive words are the same token. The line decides from `background`,
// so a call site still passes no red, and a bare line on a card keeps
// semantic.destructive (4.83:1 on white).
//
// ── Converting a gated block ────────────────────────────────────────────────
//
// Carry over what the gated block had besides its line. ErrorLine has no
// data-* or margin of its own, so a conversion that copies only the text
// drops them, and nothing fails until a browser test looks. List the block's
// data-* attributes and margins before converting it.
//
//   a data-* hook → `name`. The line sets data-error-line, never the block's
//            old attribute, so a test that read the hook reads the line by
//            [data-error-line="<name>"] (or by its alert role).
//   a margin → padTop / padBottom / padX (padLeft for a left margin alone;
//            marginX / marginTop / marginBottom for a box, where a pad would
//            land inside it). The gated block's margin applied only while it
//            showed, and so do these. A wrapping block with the margin does
//            not: it is never hidden, so while the line is empty it stays in
//            the flow and takes a gap from its parent. A padding on the gated
//            block maps the same way.
//
// ── Props ───────────────────────────────────────────────────────────────────
//
//   message → the words; '' is no error. A `text`, so a literal is translated
//   name   → `data-error-line` (and `data-error-line-host` on the host), how a
//            test picks this region out of a page
//   padX / padTop / padBottom → the line's inset in its card, applied only
//            while it shows
//   padLeft → the left inset alone, also only while it shows: for a line
//            under a label column. padX there pads the right side too, so a
//            long message wraps that much short of the card's edge.
//            '' leaves the left side to padX; set, it replaces padX there
//            (the right side keeps padX)
//   marginX → space OUTSIDE the line on both sides, also only while it shows:
//            for a box that sits in from a card's edges where the card pads
//            each row itself. A padded wrapper block cannot do it: never
//            hidden, it stays in the flow while the line is empty and takes a
//            gap from its parent
//   marginTop / marginBottom → the same, above and below: for a box that
//            stands off the control above it
//   size   → 'md' (body-md), 'sm' (body-sm-strong), 'label' (label-sm-strong:
//            a smaller size on a label's tighter line, for a line that
//            sits under a control the way a field's label sits over one) or
//            'caption' (caption: the micro size, regular weight). A fixed
//            `fontSize: '10px'` would not draw it: it drops the token's line
//            height and the text-size setting's scaling with it
//   background / border / radius → a tinted box around the words
//            (semantic.destructive-bg, borders.destructive, 8px). Painted
//            only while it shows, like the pads, so the empty region is still
//            a zero-size box with no stroke. '' is none. A background also
//            darkens the words to destructive-text (above).
//   borderLeft / borderY → one edge, or the top and bottom pair, painted only
//            while it shows: a red bar row, a 3px bar on the left and the
//            hairlines of the strip it sits in. '' leaves that edge to
//            `border`. A box passes `border` and a bar passes these, never
//            both.
//            On the web '' really is "the border's" only because Spec writes
//            a node's `border` and its sides as ONE unit (bindBorder). Written
//            one by one, the '' sides would run right after `border` at mount
//            and erase the box of a line that mounted already showing, and a
//            later `border` write would erase a set edge. On iOS the sides
//            are overlays (specBorderSide), so '' draws nothing and never
//            touches the box. An edge there is a STRAIGHT line across the
//            full side: it does not follow a radius, so a line in a phone app
//            pairs an edge with no radius. On the web an edge with a radius
//            curves into the corners.
//   borderTop / borderRight / borderBottom → the other edges one at a time,
//            the same way. A STRIP is a tinted row with one stroke: a failure
//            under a toolbar's border-top or over a list's border-bottom. A
//            box joined to the row above it draws three sides and no top.
//            borderTop / borderBottom win over borderY for their edge. Never
//            one of these with `border`.
//
// An app with its own dialect restyles the line without forking it (a phone
// app that paints its errors in its own red at a fixed 13px, regular weight,
// centered under a form's button wraps ErrorLine in a one-line preset). Every
// default is what the line draws without them:
//
//   color    → a token or hex for the app's own red; '' is
//              semantic.destructive, or semantic.destructive-text when the
//              line paints a background (above)
//   fontSize → a size literal ('13px') in place of the size token; '' keeps
//              the token. A fixed size takes the token off the text entirely,
//              line height included
//   level    → a type level in place of the size's own: the caller's
//              emphasis, `type.body-sm` for a regular sm line or
//              `type.body-md-strong` for a bold md one, at the size's size
//              (the theme owns weight, so a line takes a level, never a
//              number). '' keeps the size's level. Token arms only: a
//              fontSize line has no level.
//   fontWeight → the weight of a fontSize line, the number its app's own
//              lines write beside their px size. 0 is the size's own weight
//              (sm / label 600, caption 400, md 500). Ignored without fontSize.
//   align    → 'start' or 'center'
//   minHeight → a ROW, for a fixed-size line set flush left (the one shape a
//              strip draws a failure in): while it shows, the line is at
//              least this tall, its pads included, with its words centered
//              on it, as a strip's row holds its words. '' is no row. Pads
//              alone cannot make a row: words in a plain block stand on the
//              line the block INHERITS, and that line's height is the font's,
//              so 10px pads draw 41px under Segoe UI and 38px elsewhere.
//   title    → a bolded first line over the words (body-md-strong, 2px above
//              them), Alert's `title:`. Drawn in the same region and only
//              while the words show, so it is spoken with them and the empty
//              region still says nothing. Drawn at size 'md', and at 'label'
//              as label-sm-strong, 4px above the words, set flush left with
//              no fontSize or row; '' is no title.
//
// ── Coming into view already failed ─────────────────────────────────────────
//
// A line that can come into view ALREADY holding its words says them a beat
// later. A region heard only when its text changes says nothing when it
// enters the page together with that text: a dialog that opens on a load that
// already failed, or a step that comes back holding the failure that ended the
// step before it (behind a keep-alive `match`). `settle: true` with `open:`
// the dialog's `open`, or the step's `view == 'form'`, holds the words back on
// each false → true edge of `open` (and at mount, when `open` is already
// true): the region is empty as it comes into view and fills 250ms later,
// which a screen reader hears, after it has read the dialog's name. The
// stand-in paints the words meanwhile, so the box shows at once and nothing
// moves. While `open` is false the line is empty and the stand-in hidden. A
// plain line leaves `settle` false, and `open` is read only when it is set.
//
//   settle → hold the words back for a beat on each opening of `open`
//   open   → the surface the line comes into view with; true is always open
//
// ── Why a match ─────────────────────────────────────────────────────────────
//
// The shapes are a match, not bindings, for two reasons the compilers give:
// `text-align:` takes a literal only, and a `font-size:` bound to '' is not
// "no override" (it is written after the token and clears the token's size on
// the element, so the default line would lose its size). So there is a fixed
// arm per alignment (and the row), the titled arms, and ONE token arm per
// alignment whose `style:` is bound to elStyle, the size's type token (md
// body-md, sm body-sm-strong, label label-sm-strong, caption caption). The
// Swift emitter lowers a bound `style:` to the literal token's font, so iOS
// draws sm at footnote and md at body. The arm key never changes at a call
// site, so only the one arm is ever built.

component ErrorLine(
  // `text`, so a literal sentence a caller passes is translated.
  message:   text   = '',
  name:      string = '',
  padX:      string = '0px',
  padLeft:   string = '',
  padTop:    string = '0px',
  padBottom: string = '0px',
  size:      string = 'md',
  color:     string = '',
  fontSize:  string = '',
  level:     string = '',
  fontWeight: number = 0,
  align:     string = 'start',
  background: string = '',
  border:    string = '',
  radius:    string = '0px',
  minHeight: string = '',
  title:     text   = '',
  marginX:   string = '0px',
  marginTop: string = '0px',
  marginBottom: string = '0px',
  borderLeft: string = '',
  borderY:   string = '',
  borderTop: string = '',
  borderRight: string = '',
  borderBottom: string = '',
  settle:    boolean = false,
  open:      boolean = true
) {
  @state {
    // What the line shows; `message` reaches it through the watch below.
    elText: message
    // The title while the words show, '' while they do not, so it is never
    // spoken alone and the empty region holds no text. A state that is only
    // ever '' or `title` (not a computed), because that is what lets the iOS
    // emitter read it as the prop and keep guarding every mount.
    elTitleText: title
    // True for 100ms after the line went empty: the page may not have drawn
    // the empty state yet, so a message arriving now waits until it has.
    // Also true for the beat a settling line holds its words back after an
    // open, so the stand-in paints them meanwhile.
    elJustEmptied: false
    // A settling line holds its words back while `open` is false and for the
    // beat after it opens; the message watch leaves it alone then.
    elHolding: false
    // `open` as the last settle saw it: the watch also runs on a parent
    // update that leaves it as it was, and only an edge (or the mount) counts.
    elWasOpen: false
    elSeen: false
    // True until the first settle: a mount builds its DOM from the states'
    // first values at once, but a write reaches the page a frame later, so
    // the region would show `message` for one frame before the settle empties
    // it (measured on a confirm dialog's announcer). Out of the
    // page (display:none) for that frame instead. Seeded from the prop, so a
    // plain line is never hidden; the iOS emitter reads the host's gate, not
    // the region's.
    elPending: settle
  }

  @watch {
    message: {
      if !elHolding {
        if message == '' || elJustEmptied {
          elText = ''
          elTitleText = ''
          elJustEmptied = true
          delay("errorLineRefill", 100) {
            elJustEmptied = false
            elText = message
            if message == '' {
              elTitleText = ''
            } else {
              elTitleText = title
            }
          }
        } else {
          elText = message
          elTitleText = title
        }
      }
    }
    // Seeded on mount too: the state starts as the title, and an empty line
    // must not show one.
    title!: {
      if elText == '' {
        elTitleText = ''
      } else {
        elTitleText = title
      }
    }
    // Immediate, so a line mounted already open settles too.
    open!: { elSettle() }
    // And on `settle` itself: props arrive one update() at a time in
    // call-site order, and an `open` left at its default never arrives, so
    // a mount already open settles when `settle` turns true. That is in the
    // same pass that brought the words, so they never paint first.
    settle!: { elSettle() }
  }

  @actions {
    // The open edge empties the region and refills it a beat later (see
    // the header). Every write here is '' or the prop, as the iOS
    // emitter's mount guard needs.
    elSettle() {
      if !settle { return }
      if elSeen && open == elWasOpen { return }
      elSeen = true
      elWasOpen = open
      clearDelay("errorLineSettle")
      clearDelay("errorLineRefill")
      // Closed, or just opened: the region says nothing yet. Just opened,
      // the stand-in paints the words; closed, nothing does.
      elHolding = true
      elText = ''
      elTitleText = ''
      elJustEmptied = open
      elPending = false
      if !open { return }
      delay("errorLineSettle", 250) {
        elHolding = false
        elJustEmptied = false
        elText = message
        if message == '' {
          elTitleText = ''
        } else {
          elTitleText = title
        }
      }
    }
  }

  @computed {
    elShown:     elText != ''
    elRow:       minHeight != '' && fontSize != '' && align != 'center'
    elPosition:  elShown ? 'static' : 'absolute'
    // One binding per side, not padding-x plus a padding-left: padding-x
    // compiles to its own padding-left, two bindings of one property land in
    // whichever order their effects run, and on iOS the two pads add up.
    elPadLeft:   elShown ? (padLeft != '' ? padLeft : padX) : '0px'
    elPadRight:  elShown ? padX : '0px'
    elMarginX:   elShown ? marginX : '0px'
    elMarginTop: elShown ? marginTop : '0px'
    elMarginBottom: elShown ? marginBottom : '0px'
    // A row carries its own top and bottom pads, inside its min-height
    elPadTop:    elShown && !elRow ? padTop : '0px'
    elPadBottom: elShown && !elRow ? padBottom : '0px'
    elRowPadTop:    elShown ? padTop : '0px'
    elRowPadBottom: elShown ? padBottom : '0px'
    elMinHeight: elShown ? minHeight : '0px'
    elBackground: elShown && background != '' ? background : 'transparent'
    elBorder:    elShown && border != '' ? border : 'none'
    // '' whatever the line shows: an unused edge is the border's (see the
    // header's borderLeft / borderY)
    elBorderLeft: borderLeft == '' ? '' : (elShown ? borderLeft : 'none')
    elBorderRight: borderRight == '' ? '' : (elShown ? borderRight : 'none')
    elTopEdge:   borderTop != '' ? borderTop : borderY
    elBottomEdge: borderBottom != '' ? borderBottom : borderY
    elBorderTop: elTopEdge == '' ? '' : (elShown ? elTopEdge : 'none')
    elBorderBottom: elBottomEdge == '' ? '' : (elShown ? elBottomEdge : 'none')
    elRadius:   elShown ? radius : '0px'
    // A fontSize line has no level, so it keeps a number (see the header)
    elFixedWeight: fontWeight > 0 ? fontWeight : (size == 'sm' || size == 'label' ? 600 : (size == 'caption' ? 400 : 500))
    elColor:     color != '' ? color : (background != '' ? semantic.destructive-text : semantic.destructive)
    elSize:      size == 'sm' || size == 'label' || size == 'caption' ? size : 'md'
    elTitled:    title != '' && fontSize == '' && (elSize == 'md' || elSize == 'label') && align != 'center'
    // The type level of every token arm: one binding, not an arm per size.
    // The caller's level, else the size's: its weight is the level's, so the
    // texts write none.
    elStyle:     level != '' ? level : (elSize == 'sm' ? type.body-sm-strong : (elSize == 'label' ? type.label-sm-strong : (elSize == 'caption' ? type.caption : type.body-md)))
    elArm:       (fontSize != '' ? 'fixed' : 'token') + (align == 'center' ? '-center' : '-start') + (elRow ? '-row' : '') + (elTitled ? (elSize == 'label' ? '-titled-label' : '-titled') : '')
    // The words waiting out the empty moment, '' otherwise: a clear has none,
    // so it still empties the line at once (see the header).
    elStandIn:   elJustEmptied && elText == '' ? message : ''
    elStandInShown: elStandIn != ''
    // The host is in the flow only while the line or its copy shows.
    elHostPosition: elShown || elStandInShown ? 'static' : 'absolute'
    // The copy's paint is the line's while it shows, ungated: the copy is
    // display:none whenever it would not show.
    siPadLeft:   padLeft != '' ? padLeft : padX
    siPadTop:    elRow ? '0px' : padTop
    siPadBottom: elRow ? '0px' : padBottom
    siBackground: background != '' ? background : 'transparent'
    siBorder:    border != '' ? border : 'none'
    // The title only while the copy shows, as the line's elTitleText: a quiet
    // page holds no hidden copy of it
    siTitle:     elStandInShown ? title : ''
  }

  block {
    data-error-line-host: name
    position: elHostPosition
    block {
      visibility: !elPending
      role: 'alert'
      aria-live: 'assertive'
      data-error-line: name
      position: elPosition
      margin-x: elMarginX
      margin-top: elMarginTop
      margin-bottom: elMarginBottom
      padding-left: elPadLeft
      padding-right: elPadRight
      padding-top: elPadTop
      padding-bottom: elPadBottom
      background: elBackground
      border: elBorder
      border-left: elBorderLeft
      border-right: elBorderRight
      border-top: elBorderTop
      border-bottom: elBorderBottom
      border-radius: elRadius
      // A centered line is a centered COLUMN, not `text-align` alone. A text in
      // a plain block is an inline span, and CSS applies neither `text-align`
      // nor `width` to one: a centered line drew flush left for that
      // reason. In a column the text is a flex item, so
      // `align: center` places it and `text-align` centers its wrapped lines.
      // iOS reads only the column's alignment (the emitter has no
      // multilineTextAlignment), which is the same answer.
      match elArm {
        'fixed-center' -> {
          block {
            width: 100%
            layout: vertical, align: center
            text(elText) {
              color: elColor
              weight: elFixedWeight
              font-size: fontSize
              text-align: center
            }
          }
        },
        // No text-align or width: on a span in a plain block CSS ignores
        // both. On iOS `width: 100%` lowers to
        // specFullBasis, which only a wrapping row reads, and this text sits
        // in a leading VStack, so it draws the same without them (checked
        // in the simulator).
        'fixed-start' -> {
          text(elText) {
            color: elColor
            weight: elFixedWeight
            font-size: fontSize
          }
        },
        // A row (minHeight). In a column the words are a flex item, so they
        // stand on their own line, not the inherited one, and the row's height
        // is the row's. The min-height comes after the pads so iOS measures
        // the pads inside it too, as the web's border-box does.
        'fixed-start-row' -> {
          block {
            width: 100%
            padding-top: elRowPadTop
            padding-bottom: elRowPadBottom
            min-height: elMinHeight
            layout: vertical, justify: center, align: start
            text(elText) {
              color: elColor
              weight: elFixedWeight
              font-size: fontSize
              text-align: start
              width: 100%
            }
          }
        },
        // Every token size in one arm per alignment: `style:` is bound to
        // elStyle, which iOS lowers to the same fonts as a literal token.
        'token-center' -> {
          block {
            width: 100%
            layout: vertical, align: center
            text(elText) {
              color: elColor
              style: elStyle
              text-align: center
            }
          }
        },
        // ErrorBox with a title: the Alert's bolded first line over the words,
        // 2px apart, as alert.spec draws them. A column, so each line is its own
        // flex item rather than two spans running together on one line.
        'token-start-titled' -> {
          block {
            layout: vertical, gap: 2px, align: start
            text(elTitleText) {
              color: elColor
              style: type.body-md-strong
            }
            text(elText) {
              color: elColor
              style: elStyle
            }
          }
        },
        // The same at size 'label': a row's heading, label-sm-strong over the
        // words, 4px apart.
        'token-start-titled-label' -> {
          block {
            layout: vertical, gap: 4px, align: start
            text(elTitleText) {
              color: elColor
              style: type.label-sm-strong
            }
            text(elText) {
              color: elColor
              style: elStyle
            }
          }
        },
        _ -> {
          text(elText) {
            color: elColor
            style: elStyle
          }
        }
      }
    }

    // The words while the line above waits out its empty moment (see
    // the header): the line as it shows, painted in its place, so a box
    // neither blinks nor moves. aria-hidden (VoiceOver skips it too: an
    // element's aria-hidden is accessibilityHidden)
    // and outside the region: the line is what speaks, once the wait is
    // over. display:none otherwise; on iOS it is left out, and the host
    // still collapses with its words (the Swift emitter's `hostedRegion`).
    // The arms are the line's, with the copy's words and
    // ungated paint: keep the two matches in step.
    block {
      visibility: elStandInShown
      aria-hidden: 'true'
      margin-x: marginX
      margin-top: marginTop
      margin-bottom: marginBottom
      padding-left: siPadLeft
      padding-right: padX
      padding-top: siPadTop
      padding-bottom: siPadBottom
      background: siBackground
      border: siBorder
      border-left: borderLeft
      border-right: borderRight
      border-top: elTopEdge
      border-bottom: elBottomEdge
      border-radius: radius
      match elArm {
        'fixed-center' -> {
          block {
            width: 100%
            layout: vertical, align: center
            text(elStandIn) {
              color: elColor
              weight: elFixedWeight
              font-size: fontSize
              text-align: center
            }
          }
        },
        // The line's text-align and width are dropped here: on a span in a
        // plain block CSS ignores both, and the copy
        // is in a leading stack on iOS, so it draws the same without them.
        'fixed-start' -> {
          text(elStandIn) {
            color: elColor
            weight: elFixedWeight
            font-size: fontSize
          }
        },
        'fixed-start-row' -> {
          block {
            width: 100%
            padding-top: padTop
            padding-bottom: padBottom
            min-height: minHeight
            layout: vertical, justify: center, align: start
            text(elStandIn) {
              color: elColor
              weight: elFixedWeight
              font-size: fontSize
              text-align: start
              width: 100%
            }
          }
        },
        // Every token size in one arm per alignment: `style:` is bound to
        // elStyle, which iOS lowers to the same fonts as a literal token.
        'token-center' -> {
          block {
            width: 100%
            layout: vertical, align: center
            text(elStandIn) {
              color: elColor
              style: elStyle
              text-align: center
            }
          }
        },
        'token-start-titled' -> {
          block {
            layout: vertical, gap: 2px, align: start
            text(siTitle) {
              color: elColor
              style: type.body-md-strong
            }
            text(elStandIn) {
              color: elColor
              style: elStyle
            }
          }
        },
        'token-start-titled-label' -> {
          block {
            layout: vertical, gap: 4px, align: start
            text(siTitle) {
              color: elColor
              style: type.label-sm-strong
            }
            text(elStandIn) {
              color: elColor
              style: elStyle
            }
          }
        },
        _ -> {
          text(elStandIn) {
            color: elColor
            style: elStyle
          }
        }
      }
    }
  }
}

// ErrorBox — Alert's destructive box, as an ErrorLine.
//
// The usual hand-written failure box is `block { visibility: xError != ''
// Alert(tone: 'destructive', message: xError) }`: the tinted box, hidden until
// its words arrive, so a screen reader never hears it (the gated-block shape
// the header above describes). This is the same box painted on the ErrorLine
// region instead, so the box, the region and the words stay one node.
//
// Every value is Alert's own for tone 'destructive': semantic.destructive-bg,
// borders.destructive, 8px corners, the words in semantic.destructive-text at
// body-md (ErrorLine's tint rule), and 12px padding (8px / 10px when
// `compact`). The one thing it leaves out is the triangle icon: ErrorLine
// draws no icon, and the phone apps render ErrorLine too.
//
// `title` is Alert's `title:`, its bolded first line over the message, inside
// the same region, so it is spoken with the words and shows only while they
// do. '' is none.
//
// `marginX` / `marginTop` / `marginBottom` are ErrorLine's: the box's distance
// from what is around it, applied only while it shows, for an Alert that sat
// in a padded wrapper (`padding-top: 14px, padding-x: 16px` is marginTop
// '14px', marginX '16px'). '0px' is none.
//
// `flush` is Alert's `flush: true`, a full-bleed page banner: square corners
// and one rule along the bottom edge instead of the box's stroke, so it sits
// against the header above it. `gutter` is Alert's `gutter:`, the banner's
// side padding, lined up with the page's own; '' keeps the box's 12px (10px
// compact). Both default to the inset box.
//
// `settle` / `open` are ErrorLine's: a box that can come into view already
// holding its words says them a beat later.
//
// A Retry or a Dismiss inside the box is not this shape: ErrorBox holds no
// children.
component ErrorBox(message: text = '', name: string = '', compact: boolean = false, title: text = '', marginX: string = '0px', marginTop: string = '0px', marginBottom: string = '0px', flush: boolean = false, gutter: string = '', settle: boolean = false, open: boolean = true) {
  @computed {
    ebPadX: gutter != '' ? gutter : (compact ? '10px' : '12px')
    ebPadY: compact ? '8px' : '12px'
    ebBorder: flush ? '' : borders.destructive
    ebBorderBottom: flush ? borders.destructive : ''
    ebRadius: flush ? '0px' : '8px'
  }
  // red-on-pink-allow: no color is passed, so ErrorLine draws its words in destructive-text on this background
  ErrorLine(message: message, name: name, padX: ebPadX, padTop: ebPadY, padBottom: ebPadY, background: semantic.destructive-bg, border: ebBorder, borderBottom: ebBorderBottom, radius: ebRadius, title: title, marginX: marginX, marginTop: marginTop, marginBottom: marginBottom, settle: settle, open: open)
}
