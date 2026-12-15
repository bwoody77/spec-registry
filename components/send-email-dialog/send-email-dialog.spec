@extern { focusFormField } from "@spec/components/forms-focus.js"
@extern { pickFiles } from "@spec/components/file-pick.js"

// SendEmailDialog — review an email before it goes: who gets it, who does
// not and why, the subject and message (both editable), then Send, and a sent
// state naming who it reached.
//
// A registry component since 2026-12-11: moved from Vector's kit
// (kit/send-email-dialog.spec and its helpers utils/send-email-dialog.spec,
// Vector #7023) with the chip it draws, RemovableChip, so Vector's trip sheet
// and cf's servicing mail build from one copy. Same props and emits as
// Vector's, plus `dialogShadow` and `sunkenBackground` for the two looks a
// registry component cannot name (Vector's shadow.modal and
// semantic.surface-sunken). Vector's AppModal became the registry Modal with
// `chrome: false`, drawn as AppModal drew it: the whole screen under 640px,
// the footer stuck to the card's bottom (pinned to the screen's on a phone)
// while the body scrolls, and Escape or a backdrop click refused while
// `sending` (`modalClosed` below).
//
// GENERIC: the host owns what is offered and how it is sent. It hands over
// `content` and answers `send` with `sending`, then `sendError` or `result`.
//
// WHO IT CAN GO TO is the host's `addresses`:
//   'offered' (the default) — only people the host offers: To starts with
//     everyone in `content.to` (each removable), and Cc picks from `content.cc`.
//     No address is typed and there is no Bcc.
//   'typed' (avento-apps#294) — To, Cc and Bcc each start with whoever the host
//     put there and take any address: EmailChipsField, with the host's
//     `suggestions`. Bcc opens from its link, or is open when the host fills it.
//     `suggest(text)` says what is being typed, for a host that looks people up
//     as it is typed.
//
// `content` is ONE object, null while the host loads it, never five props and
// a ready flag (a watch on one prop reads a sibling's OLD value in the same
// tick):
//   { to: [{ id, name, email }], cc: [{ id, name, email, why? }],
//     skipped: [{ id, name, email, why }], subject, message,
//     fields?: { to, cc, bcc, attachments, options: 'edit' | 'locked' | 'hidden' },
//     details?: { facts: [{ label, value, strong? }], columns: [text],
//       rows: [[text | { text, sub }]], align?: ['left' | 'right'] },
//     attachments?: [{ ref, filename, content_type, size_bytes }],
//     options?: [{ key, label, value? }],
//     replyTo?: 'address' | { name?, email } }
// and when `addresses` is 'typed', `to`, `cc` and `bcc` are each
//   [{ email, name?, userId? }]
// with `cc` who IS on Cc, not who may be. `fields` says what the person may do
// with a line, 'edit' when it is left out: a 'locked' one is plain text, a
// 'hidden' one is not there. Both are sent as the host filled them; its server
// applies both again.
// When they are offered, a Cc person may be one of `skipped` (a host may offer people who turned off
// its emails): picking them takes them off "Not sent", and their `why` shows
// under their name in the picker.
// FILES AND SWITCHES (avento-apps#293, design 3.2), each only when the host
// gives it, so a host that gives neither sees the dialog it always had.
// `attachments` (an empty list too) draws an "Attached" line: a chip per file
// with its name, size, Open and Remove, and "Attach a file", which opens the
// system's picker (`pickFiles`: web, iOS, Android) and adds what was picked as
// { ref: '', filename, content_type, size_bytes, file }, `file` being what the
// picker gave, for the host to store as it sends. A file that would take the
// files over `fileMax` (10 MB) in all is refused and named under them
// (sedFilesTooBig, the one rule). Open emits `open(file)`: the host opens it.
// `options` are the host's switches ("Include a Pay online link"), a box each
// under the message, on when `value` is true.
// TYPE (avento-apps#295): theme levels only. The title is heading-xs, a value
// body-md, a row label, an error and secondary text body-sm, so it draws at
// whatever sizes the app's theme gives them.
//
// `replyTo` is where a reply goes (design 3.2), usually the sender: a
// read-only "Replies to" line under the files.
// `delivery: 'separate'` also says so in the form: "Sent as: A separate email to
// each person" (design 3.4); 'shared' says nothing.
//
// `details` is what the host adds to every copy about its subject (a trip's
// facts and legs, a statement's lines), drawn read-only under the message.
// `align` has one entry per column, as the email capability's renderer takes
// it: 'right' ends the head and every value at the column's right edge (an
// amount), anything else is left. The two-line phone rows place values themselves.
// A fact with `strong: true` is bold, label and value (a total). A cell may be
// { text, sub }: `sub` goes under `text`, smaller and gray (a fee's period), and
// wraps before the table would scroll; a blank one draws nothing (cf#299).
// Under 640px the table becomes two lines a row (sedStackCells), and Message's
// label goes on top so the box under it has the whole width (Vector #7301).
// It fills the form on the open edge, or when it arrives while open; a form
// the person already typed in is never overwritten by a late answer.
//
// `greeting` and `links` are drawn around the message: what the host adds to
// every copy whatever the message says (a greeting by name, the buttons every
// copy carries). Each link is a button, side by side (Vector #7301: as 20px
// lines they were no target for a thumb, and did nothing), and emits its
// place in the list as `link(i)`; the host opens what the email's would.
//
// `added` names, under the message, what the email adds by itself, so the
// sender knows without opening the preview: { button?, text?, option? } (a Pay
// online button, who is paid). `option` names the switch in `options` the row
// belongs to: while that switch is off the row is hidden, so the sender is not
// told a link goes that won't (spec#553). With no `option`, or one naming no
// switch the host gave, the row shows.
//
// PREVIEW (avento-apps#271). With `canPreview`, the title row has two tabs,
// Edit and Preview, and Send works from either. Opening Preview emits
// `preview({ ask, to, cc, subject, message, copyFor })`: the host has its server
// render the finished email from exactly that, with the code its send uses, and
// answers in the `preview` prop with the SAME `ask`:
//   { ask, html, text }   or   { ask, failed: true }
// An answer with another `ask` is a late one for words since changed, and is not
// shown. Nothing is asked again while nothing changed. What Send would refuse (no
// subject) is said there in place of a preview. `delivery: 'separate'` (each
// person gets their own copy) adds "Copy for", and `copyFor` is the id picked,
// the first person on To to begin with; on 'shared' everyone gets the same email
// and `copyFor` is still that first person. The web shows the HTML or the plain
// text; iOS and Android, with no frame for HTML, the plain text. Under the
// email, the files that go with it (spec#548): the Edit tab's file box,
// read-only, with Open (which emits `open(file)` as on Edit); none with no
// files or `fields.attachments` 'hidden'.
//
// `result` is the sent state, in one of two forms:
//   { title, sent: [person], notSent: [person+why] } — two lists, "Emailed"
//     and "Not emailed", in the host's own words (cf's, with no receipts);
//   { title, messages: [message] } — the receipt list (avento-apps#296, design
//     3.6 of avento-apps docs/decisions/2026-12-12-email-capability-design.md),
//     each message as the email capability's `GET /email/messages/:id` answers:
//     { id, receipts: [{ id, line, name, email, state, reason, at }] }, `state`
//     'sending' | 'delivered' | 'bounced' | 'complained' | 'failed'.
// The receipt list is one row per address: its line, the address and Sending…,
// Delivered 3:42 PM (the viewer's clock), Bounced: <reason>, Marked as spam or
// Not sent: <reason>, `title` in the title bar. Which state may replace which
// is the server's (the capability's recorder); the dialog shows what it is given.
// Bounced and Not sent rows offer Resend…, which emits `resend(receipt)` and
// brings the form back with only that address on To (Cc and Bcc empty) and
// nothing else changed: the subject and message as sent (Cancel goes back to
// the list). Its Send is an ordinary
// `send`: the host sends a new message and answers with `messages` holding the
// earlier ones and the new one, which then has its own row (an answer with no
// new message, a refresh's, leaves the form open). While the list is
// open the dialog emits `refresh(messageIds)` every `refreshMs` (5000; 0
// never): the host reads each message again and answers with a new `result`.
//
// Send is never disabled to check the fields: a click checks them all (design
// 3.3, avento-apps#295, the sed*Problems fns), marks each bad field and names
// the first problem beside Send (To, addresses, counts, subject, message,
// files). A mark goes as its field is fixed, and the line moves on. It IS
// disabled when nobody at all can receive the email (no
// one on To and no one to Cc), and the dialog says so in `nobodyText`, which
// can name the way out (the side action, drawn as a real button then).
// Nobody on To but someone to Cc says `ccOnlyText`.
// Every send carries `requestId`, made as the dialog opens (and for a
// Resend…), which the server keeps once: a double click or a retry is one email.
//
// Emits: close · send({ requestId, to: [id], cc: [id], subject, message }) · side · link(i)
//   · preview({ ask, to, cc, subject, message, copyFor }) · suggest(text)
//   · resend(receipt) · refresh(messageIds)
//   · open(file) · option({ key, on })
// `option` says a switch was turned on or off, as it happens, for a host whose
// files or Open follow a switch; its value also goes with send and preview.
// send and preview also carry `attachments` (the files on the email now) when
// the host gave `attachments`, and `options` ({ key: on }) when it gave `options`.
// When `addresses` is 'typed', send is { requestId, to, cc, bcc, subject, message }, each
// line [{ email, name?, userId? }], and so is preview, its `copyFor` an address.

component SendEmailDialog(
  open: boolean = false,
  heading: text = '',
  content: map = null,
  // 'offered': only people the host offers. 'typed': any address (header).
  addresses: string = 'offered',
  // 'typed' only: who the lines suggest, [{ name, email, userId?, about? }],
  // and the most addresses a line takes.
  suggestions: list = [],
  addressMax: number = 10,
  // The most addresses on the three lines together (Resend's limit for To).
  addressTotal: number = 50,
  // Read-only lines around the message ('' / [] for none).
  greeting: text = '',
  links: list = [],
  // A line under the message ('' none).
  note: text = '',
  // What the email adds by itself: { button?, text?, option? } (null none);
  // `option` is the key of the switch it follows (see the header).
  added: map = null,
  // The Preview tab, and the host's answer to `preview` (see the header).
  canPreview: boolean = false,
  preview: map = null,
  // Who the email comes from, for the preview's From line ('' no line).
  sender: text = '',
  // 'separate': each person gets their own copy, and the form says so ("Sent
  // as"). 'shared': one email to all.
  delivery: string = 'shared',
  // The most the files may weigh in all, in bytes (the framework's 10 MB).
  fileMax: number = 10485760,
  // A footer action on the left ('' none), such as a Preview PDF.
  sideLabel: text = '',
  sideIcon: string = '',
  sendLabel: text = 'Send',
  // Nobody can receive it at all; nobody on To but someone to Cc.
  nobodyText: text = 'Nobody here can receive this email, so there is nothing to send.',
  ccOnlyText: text = 'Nobody is on To. Add someone as Cc to send it to them.',
  // The host could not load `content`: said in place of the form.
  loadError: text = '',
  // Host-owned while its send is in flight, and its refusal.
  sending: boolean = false,
  sendError: text = '',
  result: map = null,
  // While the receipt list is open, `refresh(messageIds)` is emitted this
  // often, in ms (0 never): the host reads the receipts again and answers
  // with a new `result`.
  refreshMs: number = 5000,
  // The receipt list's delivery times read on this clock, in minutes east of
  // UTC (Pacific standard time is -480), so staff in another zone see the
  // school's time. null reads them on the device's own clock.
  clockOffsetMin: number = null,
  // Each receipt's own offset, by its `at` string ({ '2026-08-06T23:29:03Z':
  // -360 }), for a school whose clock changes for daylight saving: a summer
  // receipt read in winter keeps its summer offset. A receipt it does not
  // name reads on clockOffsetMin.
  clockOffsets: map = null,
  // The server's limits, checked here first.
  subjectMax: number = 200,
  messageMax: number = 5000,
  width: string = '560px',
  // The dialog's shadow, '' for Modal's (elevation.floating). Vector passes
  // its house shadow.modal.
  dialogShadow: string = '',
  // The fill of the To / Cc chips and the details box, '' for
  // semantic.surface-raised. Vector passes semantic.surface-sunken, which is
  // not a platform token, so a registry component may not assume it.
  sunkenBackground: string = ''
) {
  @state {
    toIds: []
    ccIds: []
    // `addresses: 'typed'`: each line's people, and the text still in its field.
    toList: []
    ccList: []
    bccList: []
    toPending: ''
    ccPending: ''
    bccPending: ''
    bccOpen: false
    // Lines changed since Send was last refused: their marks wait for the next
    // Send, so nobody is told off while still typing an address.
    quiet: []
    // This email's id for the server (sedRequestId), made as the dialog opens.
    requestId: ''
    subject: ''
    message: ''
    // The files on the email, the host's switches as { key: on }, and why the
    // last file picked was not attached.
    files: []
    optionValues: {}
    fileErr: ''
    filled: false
    touched: false
    showErrors: false
    // The Preview tab: 'edit' | 'preview', whose copy was picked, the number of
    // the last ask and what it asked for.
    tab: 'edit'
    copyFor: ''
    ask: 0
    askedFor: ''
    // Resend… was pressed: the form is back, over the receipt list.
    resending: false
    // How many messages the list held when Resend… was pressed.
    resendFrom: 0
    // True for one tick after a refused Escape / backdrop click (modalClosed).
    bouncing: false
    // The footer's end-of-content marker (see the footer below), one per mount.
    footEndId: uniqueId('send-email-end')
  }

  // The standard 640px: under it the dialog is the whole screen.
  @viewport { sm: 640px }

  @watch {
    // Opening on receipts (reopened, or mounted with them) starts the refresh.
    open!: {
      if open {
        resetForm()
        pollReceipts()
      }
    }
    // A new answer from the host. One with a message more is the resend's:
    // the list shows again. One with the same messages is receipts read again,
    // which must not close a resend being written.
    result: {
      if resending && (!receiptMode || result.messages.length > resendFrom) { resending = false }
      pollReceipts()
    }
    content: {
      if open {
        if content == null { filled = false }
        else { if !touched { fillFrom(content) } }
      }
    }
  }

  @computed {
    hasContent: content != null
    loading: !hasContent && loadError == ''
    // `result` with `messages` is the receipt list; with `sent` and `notSent`,
    // the two lists a host without receipts passes (the header).
    receiptMode: result != null && isList(result.messages)
    receiptRows: receiptMode ? sedReceiptRows(result.messages, clockOffsetMin, clockOffsets) : []
    messageIds: receiptMode ? sedMessageIds(result.messages) : []
    phase: result != null && !resending ? 'sent' : (hasContent ? 'compose' : '')
    offeredTo: hasContent && isList(content.to) ? content.to : []
    offeredCc: hasContent && isList(content.cc) ? content.cc : []
    skipped: hasContent && isList(content.skipped) ? content.skipped : []
    typedMode: addresses == 'typed'
    // A Cc pick is the way past a skip: that person leaves "Not sent". So is
    // their address on any line.
    skippedLeft: typedMode ? sedNotOn(sedNotOn(skipped, toList, ccList), bccList, []) : sedSkippedLeft(skipped, ccIds)
    fields: hasContent ? content.fields : null
    toMode: sedLineMode(fields, 'to')
    ccMode: sedLineMode(fields, 'cc')
    bccMode: sedLineMode(fields, 'bcc')
    // The Bcc link sits in Cc's box, or To's when Cc is not a box. With neither
    // the line is simply open.
    bccLinkOn: ccMode == 'edit' ? 'cc' : (toMode == 'edit' ? 'to' : '')
    bccEditable: bccMode == 'edit'
    bccShown: bccEditable ? (bccOpen || bccLinkOn == '') : bccList.length > 0
    ccAction: bccEditable && !bccShown && bccLinkOn == 'cc' ? t('Bcc') : ''
    toAction: bccEditable && !bccShown && bccLinkOn == 'to' ? t('Bcc') : ''
    // Nobody is suggested for a line who is on another.
    toSuggestions: sedNotOn(suggestions, ccList, bccList)
    ccSuggestions: sedNotOn(suggestions, toList, bccList)
    bccSuggestions: sedNotOn(suggestions, toList, ccList)
    hasSkipped: skippedLeft.length > 0
    // Files and switches only when the host gives them (cf's offered-only use
    // gives neither and looks as it always did).
    filesGiven: hasContent && isList(content.attachments)
    filesMode: sedLineMode(fields, 'attachments')
    showFiles: filesGiven && (filesMode == 'edit' || (filesMode == 'locked' && files.length > 0))
    options: hasContent && isList(content.options) ? content.options : []
    optionsGiven: options.length > 0
    optionsMode: sedLineMode(fields, 'options')
    showOptions: optionsGiven && optionsMode != 'hidden'
    replyTo: hasContent ? sedReplyTo(content.replyTo) : []
    // A hidden field is sent as the host filled it, as the lines are.
    extras: sedSendExtras(filesGiven, files, optionsGiven, optionValues)
    extrasKey: sedExtrasKey(files, optionValues)
    details: hasContent && content.details != null ? content.details : null
    facts: details != null && isList(details.facts) ? details.facts : []
    hasFacts: facts.length > 0
    tableHead: details != null ? sedTableHead(details.columns, details.rows, details.align) : []
    tableCells: details != null ? sedTableCells(details.columns, details.rows, details.align) : []
    tableCols: details != null ? sedTableCols(details.columns, details.rows) : 'auto'
    // Closer together beside a second line, which makes its column wider.
    tableGap: details != null && sedHasSubs(details.columns, details.rows) ? '2px 12px' : '2px 14px'
    hasTable: tableCells.length > 0
    hasDetails: hasFacts || hasTable
    // To can take back anyone removed from it, so both lists are on offer.
    everyone: offeredTo + offeredCc
    toPeople: sedPick(everyone, toIds)
    ccPeople: sedPick(everyone, ccIds)
    ccChoices: sedCcOptions(everyone, toIds, ccIds)
    hasCcChoices: ccChoices.length > 0
    showCcRow: ccMode == 'edit' && (hasCcChoices || ccIds.length > 0)
    // Nobody at all can get it: say so, and Send does nothing.
    // While To takes a typed address, that is never so.
    nobody: hasContent && (typedMode ? toMode != 'edit' && toList.length == 0 : everyone.length == 0)
    ccOnly: hasContent && !typedMode && !nobody && offeredTo.length == 0 && ccIds.length == 0
    canSend: !nobody && !sending
    // The way out when nobody can get it is the side action: drawn as a button.
    sideVariant: nobody ? 'secondary' : 'ghost'
    // Everything Send would refuse, in the order the line beside Send names it.
    addressLines: [
      { key: 'to', list: toList, pending: toPending, edit: toMode == 'edit' },
      { key: 'cc', list: ccList, pending: ccPending, edit: ccMode == 'edit' },
      { key: 'bcc', list: bccList, pending: bccPending, edit: bccMode == 'edit' }
    ]
    problems: (typedMode ? sedLineProblems(addressLines, addressMax, addressTotal) : sedOfferedProblems(toIds, ccIds, toMode == 'edit', ccMode == 'edit', addressMax, addressTotal))
      + sedTextProblems(subject, message, subjectMax, messageMax)
      + (filesGiven && filesMode == 'edit' ? sedFileProblems(files, fileMax) : [])
    // What is marked: after a refused Send, each problem still there, less a
    // line changed since. A fixed field's mark goes at once.
    shownProblems: showErrors ? problems |> filter(p => !(quiet |> includes(p.field))) : []
    firstProblem: shownProblems.length > 0 ? shownProblems[0].short : ''
    toErr: sedProblemFor(shownProblems, 'to')
    ccErr: sedProblemFor(shownProblems, 'cc')
    bccErr: sedProblemFor(shownProblems, 'bcc')
    toBorder: toErr != '' ? ('1px solid ' + semantic.destructive) : borders.strong
    subjectErr: sedProblemFor(shownProblems, 'subject')
    messageErr: sedProblemFor(shownProblems, 'message')
    // A refused attach says why first; Send's check after.
    filesErr: fileErr != '' ? fileErr : sedProblemFor(shownProblems, 'files')
    hasAdded: sedAddedOn(added, optionValues)
    addedButton: added != null ? sedStr(added.button) : ''
    addedText: added != null ? sedStr(added.text) : ''
    showTabs: canPreview && phase == 'compose' && !nobody
    previewing: showTabs && tab == 'preview'
    tabOptions: [{ value: 'edit', label: t('Edit') }, { value: 'preview', label: t('Preview') }]
    separate: delivery == 'separate'
    shownTo: toMode == 'hidden' ? [] : (typedMode ? toList : toPeople)
    shownCc: ccMode == 'hidden' ? [] : (typedMode ? ccList : ccPeople)
    shownBcc: bccMode == 'hidden' ? [] : bccList
    // Whoever the preview may name: nobody on a line the host hid. A typed
    // address has no id, so the address is it.
    onEmail: typedMode ? (shownTo + shownCc + shownBcc) |> map(p => { id: p.email, name: p.name, email: p.email }) : toPeople + ccPeople
    copyId: sedCopyId(onEmail, copyFor)
    copyChoices: onEmail |> map(p => { value: p.id, label: sedStr(p.name) != '' ? sedStr(p.name) : sedStr(p.email) })
    previewTo: separate ? sedAddresses(sedPick(onEmail, [copyId])) : sedAddresses(shownTo)
    headLines: sedHeadLines(sender, previewTo, separate ? '' : sedAddresses(shownCc), separate ? '' : sedAddresses(shownBcc), subject |> trim())
    // Only the answer to the last ask counts.
    answered: preview != null && preview.ask == ask
    // What Send would refuse, the first of it.
    // The files' weight does not stop a preview.
    blockedBy: sedProblemFor(problems |> filter(p => p.field != 'files'), '')
    previewState: blockedBy != '' ? 'blocked' : (!answered ? 'loading' : (preview.failed == true ? 'failed' : 'ready'))
    hasGreeting: greeting != ''
    hasLinks: isList(links) && links.length > 0
    hasNote: note != ''
    hasSide: sideLabel != ''
    sentList: result != null && isList(result.sent) ? result.sent : []
    notSentList: result != null && isList(result.notSent) ? result.notSent : []
    resultTitle: result != null && result.title != null ? result.title : ''
    // The receipt list names the email in the title bar, as the mockup does.
    titleText: phase == 'sent' && receiptMode && resultTitle != '' ? resultTitle : heading
    hasSent: sentList.length > 0
    hasNotSent: notSentList.length > 0
    dialogLabel: heading != '' ? heading : t('Send email')
    // Modal hides itself on Escape or a backdrop click, then emits close; a
    // refused one is shown again by a closed -> open edge one tick later.
    modalOpen: open && !bouncing
    // Under 640px the dialog is the whole screen (Vector's AppModal, I-7198).
    // On iOS and Android `@viewport` is false, so this is true there, where
    // Modal is a native sheet that does not read it.
    bleed: !sm
    // On a phone the receipt list's Done takes the whole footer row.
    doneFills: bleed && phase == 'sent' && receiptMode
    // On a phone Cancel and Send fill it, 44px high, under the line naming the
    // first problem (the mockup's). With a third button there is no room.
    sendFills: bleed && phase == 'compose' && !hasSide
    // On a phone: two lines a row, when the table is too wide for one.
    stackCells: bleed && details != null ? sedStackCells(details.columns, details.rows) : []
    stacked: stackCells.length > 0
    // The labels' column: wider when addresses are typed (the mockup's).
    labelWidth: typedMode ? (bleed ? '64px' : '72px') : '56px'
    // Message's label: beside the box, or on its own line above it on a phone,
    // where the details need the whole width. With typed addresses and no
    // details it stays beside.
    messageOnTop: bleed && !(typedMode && !hasDetails)
    messageLabelWidth: messageOnTop ? '100%' : labelWidth
    messageLabelPadding: messageOnTop ? '0px' : '9px 0 0 0'
    // Full screen, the content fills the screen less the notch and home bar,
    // so a short dialog's footer still sits on the bottom edge. Spelled out,
    // not 100%: the full-bleed box has only a min and a max height, so a
    // percent inside it resolves to nothing.
    footFill: bleed ? 'calc(100dvh - env(safe-area-inset-top) - env(safe-area-inset-bottom))' : '0px'
    chipBg: sunkenBackground
    detailsBg: sunkenBackground != '' ? sunkenBackground : semantic.surface-raised
  }

  @actions {
    resetForm() {
      toIds = []
      ccIds = []
      toList = []
      ccList = []
      bccList = []
      toPending = ''
      ccPending = ''
      bccPending = ''
      bccOpen = false
      quiet = []
      requestId = sedRequestId(nowMs(), uniqueId('send-email-request'))
      subject = ''
      message = ''
      files = []
      optionValues = {}
      fileErr = ''
      filled = false
      touched = false
      showErrors = false
      tab = 'edit'
      copyFor = ''
      askedFor = ''
      resending = false
      if content != null { fillFrom(content) }
    }
    fillFrom(c) {
      if typedMode {
        // An address on two lines is on the first of them only.
        let once = sedLinesOnce(emailChipsPeople(c.to), emailChipsPeople(c.cc), emailChipsPeople(c.bcc))
        toList = once.to
        ccList = once.cc
        bccList = once.bcc
        bccOpen = bccList.length > 0
      } else {
        toIds = sedIds(c.to)
        ccIds = []
      }
      subject = c.subject ?? ''
      message = c.message ?? ''
      files = isList(c.attachments) ? c.attachments : []
      optionValues = sedOptionValues(c.options)
      fileErr = ''
      // The cursor goes to the Subject, at its first character: the trip or
      // loan it names is at the front, and a long one would open on its tail.
      // Here, not left to Modal's focus trap: the trap looks for a field for
      // about 100ms, and `content` often arrives later. Once per open.
      if !filled { focusFormField('send-email-subject', { scroll: 'none', caret: 'start' }) }
      filled = true
    }
    removeTo(id) {
      toIds = toIds |> filter(x => x != id)
      touched = true
    }
    removeCc(id) {
      ccIds = ccIds |> filter(x => x != id)
      touched = true
    }
    addCc(id) {
      if id == '' || ccIds |> includes(id) { return }
      ccIds = ccIds + [id]
      touched = true
    }
    setTo(v) {
      toList = v
      quiet = quiet + ['to']
      touched = true
    }
    setCc(v) {
      ccList = v
      quiet = quiet + ['cc']
      touched = true
    }
    setBcc(v) {
      bccList = v
      quiet = quiet + ['bcc']
      touched = true
    }
    typeTo(v) {
      toPending = v
      quiet = quiet + ['to']
      typedIn(v)
    }
    typeCc(v) {
      ccPending = v
      quiet = quiet + ['cc']
      typedIn(v)
    }
    typeBcc(v) {
      bccPending = v
      quiet = quiet + ['bcc']
      typedIn(v)
    }
    typedIn(v) {
      touched = true
      if v != '' { emit("suggest", v) }
    }
    // The link goes away as the line opens, so the cursor goes to the line.
    openBcc() {
      bccOpen = true
      focusFormField('send-email-bcc', { scroll: 'none' })
    }
    setOption(change) {
      optionValues = sedSetOption(optionValues, change.key, change.on)
      touched = true
      // The host may follow a switch while the form is open (Vector's charter
      // statement: its "last 90 days" switch picks the PDF that Open shows).
      emit("option", { key: change.key, on: change.on })
    }
    // The host opens it: it knows where a stored file is, and holds a new one.
    openFile(i) {
      if i < files.length { emit("open", files[i]) }
    }
    removeFile(i) {
      files = files |> filter((f, j) => j != i)
      fileErr = ''
      touched = true
    }
    // The system's picker; a file that would take the files over the limit is
    // refused here and named, and the list stays as it was.
    attachFile() {
      let picked = await pickFiles('')
      if !isList(picked) || picked.length == 0 { return }
      let f = sedPickedFile(picked[0])
      if sedFilesTooBig(files + [f], fileMax) {
        fileErr = sedTooBigText(f.filename, sedFileLimit(fileMax))
        return
      }
      files = files + [f]
      fileErr = ''
      touched = true
    }
    setSubject(v) {
      subject = v
      touched = true
    }
    setMessage(v) {
      message = v
      touched = true
    }
    close() {
      if sending { return }
      emit("close")
    }
    // Cancel on a resend goes back to the receipt list; otherwise it closes.
    cancel() {
      if resending && !sending {
        resending = false
        pollReceipts()
        return
      }
      close()
    }
    // Resend…: the form again, with only that address on To and the same
    // subject, message and files. Sending it is a new message, whose rows the
    // host adds to `result.messages`.
    resendTo(r) {
      resendFrom = receiptMode ? result.messages.length : 0
      resending = true
      tab = 'edit'
      showErrors = false
      quiet = []
      // Resend… is a new email, so it has an id of its own.
      requestId = sedRequestId(nowMs(), uniqueId('send-email-request'))
      if typedMode {
        toList = emailChipsPeople([{ email: r.email, name: r.name }])
        ccList = []
        bccList = []
        toPending = ''
        ccPending = ''
        bccPending = ''
        bccOpen = false
      } else {
        toIds = sedIds(everyone |> filter(p => sedStr(p.email) != '' && sedStr(p.email) == sedStr(r.email)))
        ccIds = []
      }
      touched = true
      emit("resend", r)
    }
    // While the receipt list is open, ask the host for fresh receipts every
    // refreshMs. One timer: each new answer restarts it (the result watch).
    pollReceipts() {
      if refreshMs <= 0 || !receiptMode { return }
      delay("sendEmailReceipts", refreshMs) {
        if open && receiptMode && !resending {
          emit("refresh", messageIds)
          pollReceipts()
        }
      }
    }
    // Modal's own close: Escape, a backdrop click, or `open` going false. The
    // last is the host's own doing, so it is not told again. While sending,
    // the dismiss is refused and the dialog shows again on the next tick;
    // `open` never moved, so the host's state is untouched.
    modalClosed() {
      if !open { return }
      if sending {
        bouncing = true
        delay("sendEmailBounce", 0) { bouncing = false }
        return
      }
      emit("close")
    }
    // Puts the addresses still in the fields on their lines. Only once
    // `problems` is empty: send() checks it first.
    takeTyped() {
      let once = sedLinesOnce(emailChipsWithPending(toList, toPending, suggestions), emailChipsWithPending(ccList, ccPending, suggestions), emailChipsWithPending(bccList, bccPending, suggestions))
      toList = once.to
      ccList = once.cc
      bccList = once.bcc
      toPending = ''
      ccPending = ''
      bccPending = ''
    }
    side() { emit("side") }
    showTab(v) {
      // A tap takes no focus from a field on a phone, so nothing has yet.
      if typedMode && v == 'preview' && blockedBy == '' { takeTyped() }
      tab = v
      if v == 'preview' { askPreview(copyId) }
    }
    // The finished email for what is typed right now, unless it is on screen.
    askPreview(id) {
      if blockedBy != '' { return }
      let wanted = typedMode ? sedAskKey([sedAddresses(toList)], [sedAddresses(ccList), sedAddresses(bccList)], subject |> trim(), message |> trim(), id) : sedAskKey(toIds, ccIds, subject |> trim(), message |> trim(), id)
      if wanted + '|' + extrasKey == askedFor { return }
      let n = ask + 1
      askedFor = wanted + '|' + extrasKey
      ask = n
      if typedMode {
        emit("preview", { ...extras, ask: n, to: toList, cc: ccList, bcc: bccList, subject: subject |> trim(), message: message |> trim(), copyFor: id })
        return
      }
      emit("preview", { ...extras, ask: n, to: toIds, cc: ccIds, subject: subject |> trim(), message: message |> trim(), copyFor: id })
    }
    pickCopy(id) {
      copyFor = id
      askPreview(id)
    }
    retryPreview() {
      askedFor = ''
      askPreview(copyId)
    }
    // One click checks everything (design 3.3). Refused: every problem is
    // marked and the first named beside Send. Sent: the host answers with
    // `sending`, then `sendError` (the form stays as typed) or `result`. The
    // same requestId goes with every send until the dialog opens again, so a
    // double click or a retry is one email.
    send() {
      if !canSend { return }
      // Off first, so the same refusal twice is said twice (Vector #987).
      quiet = []
      showErrors = false
      if problems.length > 0 {
        // The fields to fix are on the Edit tab.
        tab = 'edit'
        showErrors = true
        return
      }
      if typedMode {
        // An address still in a field goes with the rest.
        takeTyped()
        emit("send", { ...extras, requestId: requestId, to: toList, cc: ccList, bcc: bccList, subject: subject |> trim(), message: message |> trim() })
        return
      }
      emit("send", { ...extras, requestId: requestId, to: toIds, cc: ccIds, subject: subject |> trim(), message: message |> trim() })
    }
  }

  // Not built until first opened (a `visibility:`-gated component mounts
  // lazily); Modal's immediate open watch opens one born open.
  block {
    visibility: open

    Modal(open: modalOpen, chrome: false, width: width, ariaLabel: dialogLabel, fullBleed: bleed, dialogShadow: dialogShadow) {
      on close: modalClosed()

      // Vector's AppModal footer-slot layout: the content over the footer,
      // filling the screen when full bleed so the footer sits on its bottom.
      block {
        layout: vertical
        min-height: footFill
        block {
          grow: bleed
          // The pane that scrolls on iOS, where the sheet does not: with the
          // keyboard up, a list of suggestions had no room. In a browser the
          // dialog's own box scrolls and this is as tall as what it holds.
          overflow: auto
          block {
            padding: '14px 12px 12px 20px'
            border-bottom: borders.default
            layout: horizontal, gap: 10px, align: center
            block {
              grow: true
              text(titleText) { color: semantic.text-primary, style: type.heading-xs, letter-spacing: '-0.01em' }
            }
            block {
              visibility: showTabs
              data-testid: 'send-email-tabs'
              SegmentedControl(options: tabOptions, value: tab, ariaLabel: 'Edit or preview', size: 'sm') { on change(v): showTab(v) }
            }
            Button(label: 'Close', iconOnly: 'x', variant: 'ghost', size: 'sm', touch: true, disabled: sending) { on click: close() }
          }

          block {
            padding: '16px 20px'
            layout: vertical, gap: 12px
            data-testid: 'send-email-dialog'

            block {
              visibility: loading
              text('Loading…') { color: semantic.text-tertiary, style: type.body-md }
            }
            // The host empties loadError as each load starts, so a repeat is spoken.
            ErrorBox(message: loadError, name: 'load', compact: true)

            match previewing {
              true -> {
                SendEmailPreview(
                  state: previewState,
                  problem: blockedBy,
                  headLines: headLines,
                  pickCopy: separate,
                  copyChoices: copyChoices,
                  copyId: copyId,
                  html: answered ? sedStr(preview.html) : '',
                  plain: answered ? sedStr(preview.text) : '',
                  sendError: sendError,
                  files: files,
                  showFiles: showFiles,
                  fileBackground: detailsBg
                ) {
                  on open(i): openFile(i)
                  on copy(v): pickCopy(v)
                  on retry: retryPreview()
                }
              }
              _ -> {}
            }

            match phase {
              'compose' -> {
                // Hidden, not removed, under the preview: it keeps what was typed.
                block {
                  visibility: !previewing
                  layout: vertical, gap: 12px

                  block {
                    visibility: nobody
                    data-testid: 'send-email-nobody'
                    Alert(tone: 'warning', message: nobodyText, compact: true)
                  }
                  block {
                    visibility: ccOnly
                    data-testid: 'send-email-cc-only'
                    Alert(tone: 'warning', message: ccOnlyText, compact: true)
                  }

                  // A match, so only the lines in use are in the page.
                  match typedMode {
                    true -> {
                      block {
                        layout: vertical, gap: 12px
                        data-testid: 'send-email-lines'
                        SendEmailAddressLine(label: 'To', mode: toMode, people: toList, pending: toPending, suggestions: toSuggestions, field: 'send-email-to', errorMessage: toErr, max: addressMax, actionLabel: toAction, disabled: sending, labelWidth: labelWidth, chipBackground: chipBg) {
                          on change(v): setTo(v)
                          on pending(v): typeTo(v)
                          on action: openBcc()
                        }
                        SendEmailAddressLine(label: 'Cc', mode: ccMode, people: ccList, pending: ccPending, suggestions: ccSuggestions, field: 'send-email-cc', errorMessage: ccErr, max: addressMax, actionLabel: ccAction, disabled: sending, labelWidth: labelWidth, chipBackground: chipBg) {
                          on change(v): setCc(v)
                          on pending(v): typeCc(v)
                          on action: openBcc()
                        }
                        block {
                          visibility: bccShown
                          SendEmailAddressLine(label: 'Bcc', mode: bccMode, people: bccList, pending: bccPending, suggestions: bccSuggestions, field: 'send-email-bcc', errorMessage: bccErr, max: addressMax, disabled: sending, labelWidth: labelWidth, chipBackground: chipBg) {
                            on change(v): setBcc(v)
                            on pending(v): typeBcc(v)
                          }
                        }
                      }
                    }
                    _ -> {
                      block {
                        layout: vertical, gap: 12px
                        // To: everyone offered, each removable.
                        block {
                          visibility: toMode == 'edit'
                          layout: horizontal, gap: 10px, align: start
                          block {
                            width: 56px
                            padding: '5px 0 0 0'
                            text('To') { color: semantic.text-secondary, style: type.body-sm }
                          }
                          block {
                            grow: true
                            min-width: 0px
                            layout: vertical, gap: 4px
                            data-field: 'to'
                            // An email field's box, with no input in it.
                            block {
                              border: toBorder
                              border-radius: 8px
                              padding: 5px 6px
                              min-height: 34px
                              background: semantic.surface
                              layout: horizontal, gap: 6px, align: center, wrap
                              data-testid: 'send-email-to'
                              each toPeople as p (p.id) {
                                RemovableChip(label: emailPersonLabel(p), value: p.id, shape: 'pill', tone: 'neutral', labelLevel: type.body-sm, removeLabel: "Remove {p.name}", disabled: sending, background: chipBg) {
                                  on remove(v): removeTo(v)
                                }
                              }
                              block {
                                visibility: toPeople.length == 0
                                padding: '2px 4px'
                                text('Nobody') { color: semantic.text-tertiary, style: type.body-md }
                              }
                            }
                            ErrorLine(message: toErr, name: 'to', level: type.body-sm)
                          }
                        }

                        SendEmailLockedLine(label: 'To', people: toPeople, shown: toMode == 'locked', labelWidth: labelWidth)

                        // Cc: picked from the people offered, never typed.
                        block {
                          visibility: showCcRow
                          layout: horizontal, gap: 10px, align: start
                          block {
                            width: 56px
                            padding: '9px 0 0 0'
                            text('Cc') { color: semantic.text-secondary, style: type.body-sm }
                          }
                          block {
                            grow: true
                            min-width: 0px
                            layout: vertical, gap: 6px
                            block {
                              visibility: ccIds.length > 0
                              layout: horizontal, gap: 6px, align: center, wrap
                              data-testid: 'send-email-cc'
                              each ccPeople as p (p.id) {
                                RemovableChip(label: emailPersonLabel(p), value: p.id, shape: 'pill', tone: 'neutral', labelLevel: type.body-sm, removeLabel: "Remove {p.name}", disabled: sending, background: chipBg) {
                                  on remove(v): removeCc(v)
                                }
                              }
                            }
                            block {
                              visibility: hasCcChoices
                              Select(options: ccChoices, value: '', placeholder: 'Add a person…', ariaLabel: 'Add a person to Cc', disabled: sending, testId: 'send-email-cc-pick') {
                                on change(v): addCc(v)
                              }
                            }
                            ErrorLine(message: ccErr, name: 'cc', level: type.body-sm)
                          }
                        }
                      }
                    }
                  }

                  // Who will not get it, and why: the host's words per person.
                  block {
                    visibility: hasSkipped
                    layout: horizontal, gap: 10px, align: start
                    data-testid: 'send-email-skipped'
                    block {
                      width: labelWidth
                      text('Not sent') { color: semantic.text-secondary, style: type.body-sm }
                    }
                    block {
                      grow: true
                      min-width: 0px
                      layout: vertical, gap: 2px
                      each skippedLeft as p (p.id ?? p.email) {
                        block {
                          layout: horizontal, gap: 6px, wrap
                          text(emailPersonLabel(p)) { color: semantic.text-primary, style: type.body-sm }
                          text(p.why) { color: semantic.text-tertiary, style: type.body-sm }
                        }
                      }
                    }
                  }

                  // Each person gets their own copy: said here, so the sender knows
                  // nobody sees who else got it (design 3.4).
                  block {
                    visibility: separate
                    layout: horizontal, gap: 10px, align: start
                    data-testid: 'send-email-sent-as'
                    block {
                      width: labelWidth
                      text('Sent as') { color: semantic.text-secondary, style: type.body-sm }
                    }
                    block {
                      grow: true
                      min-width: 0px
                      text('A separate email to each person') { color: semantic.text-primary, style: type.body-md }
                    }
                  }

                  block {
                    layout: horizontal, gap: 10px, align: start
                    block {
                      width: labelWidth
                      padding: '9px 0 0 0'
                      text('Subject') { color: semantic.text-secondary, style: type.body-sm }
                    }
                    block {
                      grow: true
                      min-width: 0px
                      data-field: 'send-email-subject'
                      FormField(ariaLabel: 'Subject', value: subject, field: 'subject', error: subjectErr != '', errorMessage: subjectErr, errorLevel: type.body-sm) {
                        on input(v): setSubject(v)
                        on submit: send()
                      }
                    }
                  }

                  // Wraps only on a phone, where the label takes the whole line.
                  block {
                    layout: horizontal, gap: '4px 10px', align: start, wrap
                    block {
                      width: messageLabelWidth
                      padding: messageLabelPadding
                      text('Message') { color: semantic.text-secondary, style: type.body-sm }
                    }
                    block {
                      grow: true
                      min-width: 0px
                      layout: vertical, gap: 6px
                      block {
                        visibility: hasGreeting
                        text(greeting) { color: semantic.text-tertiary, style: type.body-md }
                      }
                      FormField(ariaLabel: 'Message', inputType: 'textarea', value: message, field: 'message', error: messageErr != '', errorMessage: messageErr, errorLevel: type.body-sm) {
                        on input(v): setMessage(v)
                      }
                      // The host's switches, as the mockup draws them: a box each.
                      block {
                        visibility: showOptions
                        SendEmailOptions(options: options, values: optionValues, mode: optionsMode, disabled: sending) {
                          on change(c): setOption(c)
                        }
                      }
                      // What the email adds by itself. The button is a picture of the
                      // email's, not one to press.
                      block {
                        visibility: hasAdded
                        layout: horizontal, gap: '4px 10px', align: center, wrap
                        padding: '2px 0 2px 10px'
                        border-left: borders.strong
                        data-testid: 'send-email-added'
                        block {
                          visibility: addedButton != ''
                          border: borders.strong
                          border-radius: 6px
                          padding: '2px 10px'
                          text(addedButton) { color: semantic.text-primary, style: type.body-sm-strong }
                        }
                        text(addedText) { color: semantic.text-secondary, style: type.body-md }
                      }
                      // What every copy says about its subject, read-only.
                      block {
                        visibility: hasDetails
                        layout: vertical, gap: 8px
                        padding: 10px 12px
                        border: borders.default
                        border-radius: 8px
                        background: detailsBg
                        data-testid: 'send-email-details'
                        block {
                          visibility: hasFacts
                          layout: grid, columns: 'max-content minmax(0, 1fr)', gap: '2px 12px'
                          each facts as fa (fa.label) {
                            text(fa.label) { color: semantic.text-tertiary, style: fa.strong == true ? type.body-sm-strong : type.body-sm }
                            text(fa.value) { color: semantic.text-primary, style: fa.strong == true ? type.body-sm-strong : type.body-sm }
                          }
                        }
                        // One line a row; on a phone, two (sedStackCells). A
                        // match, so only the one in use is in the page.
                        match stacked {
                          true -> {
                            block {
                              layout: grid, columns: 'max-content minmax(0, 1fr)', gap: '2px 8px'
                              data-testid: 'send-email-rows'
                              each stackCells as c (c.key) {
                                block {
                                  padding-top: c.top
                                  layout: horizontal, gap: '0px 6px', justify: between, wrap
                                  block {
                                    layout: horizontal, gap: 4px
                                    text(c.label) { visibility: c.label != '', color: semantic.text-tertiary, style: type.body-sm, white-space: 'nowrap' }
                                    block {
                                      layout: vertical, align: start
                                      text(c.text) { color: semantic.text-primary, style: type.body-sm, white-space: 'nowrap' }
                                      text(c.sub) { visibility: c.sub != '', color: semantic.text-tertiary, style: type.caption }
                                    }
                                  }
                                  block {
                                    visibility: c.endLabel != ''
                                    layout: horizontal, gap: 4px
                                    text(c.endLabel) { color: semantic.text-tertiary, style: type.body-sm, white-space: 'nowrap' }
                                    block {
                                      layout: vertical, align: end
                                      text(c.end) { color: semantic.text-primary, style: type.body-sm, white-space: 'nowrap' }
                                      text(c.endSub) { visibility: c.endSub != '', color: semantic.text-tertiary, style: type.caption, text-align: end }
                                    }
                                  }
                                }
                              }
                            }
                          }
                          _ -> {
                            block {
                              visibility: hasTable
                              overflow: 'auto'
                              block {
                                layout: grid, columns: tableCols, gap: tableGap
                                each tableHead as c (c.key) {
                                  block {
                                    layout: vertical, align: c.align, width: 100%
                                    text(c.text) { color: semantic.text-tertiary, style: type.body-sm, white-space: 'nowrap' }
                                  }
                                }
                                each tableCells as c (c.key) {
                                  block {
                                    layout: vertical, align: c.align, width: 100%
                                    padding-bottom: c.sub != '' ? 4px : 0px
                                    text(c.text) { color: semantic.text-primary, style: type.body-sm, white-space: 'nowrap' }
                                    match c.align {
                                      'end' -> { text(c.sub) { visibility: c.sub != '', color: semantic.text-tertiary, style: type.caption, text-align: end } }
                                      _ -> { text(c.sub) { visibility: c.sub != '', color: semantic.text-tertiary, style: type.caption } }
                                    }
                                  }
                                }
                              }
                            }
                          }
                        }
                      }
                      block {
                        visibility: hasLinks
                        // Side by side; one too long for that goes under the other.
                        layout: horizontal, gap: 8px, wrap
                        data-testid: 'send-email-links'
                        each links as l, i {
                          block {
                            // They share a phone's width; on a wider screen each keeps its own.
                            grow: bleed
                            min-width: 'max-content'
                            Button(label: l, variant: 'secondary', fullWidth: true, touch: true) { on click: emit('link', i) }
                          }
                        }
                      }
                      block {
                        visibility: hasNote
                        text(note) { color: semantic.text-tertiary, style: type.body-sm }
                      }
                    }
                  }

                  block {
                    visibility: showFiles
                    SendEmailFiles(files: files, mode: filesMode, error: filesErr, labelWidth: labelWidth, background: detailsBg, disabled: sending, compact: bleed) {
                      on open(i): openFile(i)
                      on remove(i): removeFile(i)
                      on attach: attachFile()
                    }
                  }

                  // Where a reply goes: the app's, read-only (design 3.2).
                  SendEmailLockedLine(label: 'Replies to', people: replyTo, shown: replyTo.length > 0, labelWidth: labelWidth, testId: 'send-email-reply-to')

                  // The host empties sendError as each send starts, so a repeat is spoken.
                  ErrorBox(message: sendError, name: 'send-email-error', compact: true)
                }
              }
              'sent' -> {
                // One row per address when the host has receipts; the two
                // lists it gave before them otherwise (cf's, unchanged).
                match receiptMode {
                  true -> {
                    SendEmailReceipts(rows: receiptRows, stacked: bleed) {
                      on resend(r): resendTo(r)
                    }
                  }
                  _ -> {
                    block {
                      layout: vertical, gap: 12px
                      data-testid: 'send-email-result'
                      text(resultTitle) { color: semantic.text-primary, style: type.body-md-strong }
                      block {
                        visibility: hasSent
                        layout: vertical, gap: 4px
                        text('Emailed') { color: semantic.text-secondary, style: type.body-sm }
                        each sentList as p (p.id ?? p.email) {
                          text(emailPersonLabel(p)) { color: semantic.text-primary, style: type.body-md }
                        }
                      }
                      block {
                        visibility: hasNotSent
                        layout: vertical, gap: 4px
                        text('Not emailed') { color: semantic.text-secondary, style: type.body-sm }
                        each notSentList as p (p.id ?? p.email) {
                          block {
                            layout: horizontal, gap: 6px, wrap
                            text(emailPersonLabel(p)) { color: semantic.text-primary, style: type.body-md }
                            text(p.why) { color: semantic.text-tertiary, style: type.body-sm }
                          }
                        }
                      }
                    }
                  }
                }
              }
              _ -> {}
            }
          }
        }

        // The footer: sticky at the bottom of Modal's scrolling body.
        SendEmailDialogFooter(pinned: bleed, endId: footEndId) {
          match sendFills {
            true -> {
              SendEmailPhoneButtons(problem: firstProblem, sendLabel: sendLabel, nobody: nobody, sending: sending) {
                on cancel: cancel()
                on send: send()
              }
            }
            _ -> {
              block {
                visibility: hasSide && phase == 'compose'
                Button(label: sideLabel, variant: sideVariant, iconLeft: sideIcon, disabled: sending, touch: true) { on click: side() }
              }
              // On a phone the receipt list's Done takes the whole row (the mockup's).
              // In compose, the room is the line naming the first problem Send
              // found (design 3.3), the field's own words shortened.
              block {
                grow: !doneFills
                min-width: 0px
                // The row stretches it to the buttons' height: the words in its middle.
                layout: vertical, justify: center
                data-testid: 'send-email-first'
                ErrorLine(message: phase == 'compose' ? firstProblem : '', name: 'send-email-first', level: type.body-sm)
              }
              block {
                visibility: phase != 'sent'
                Button(label: 'Cancel', variant: 'secondary', disabled: sending, touch: true) { on click: cancel() }
              }
              block {
                visibility: phase == 'compose'
                Button(label: sendLabel, variant: 'primary', iconLeft: 'mail', disabled: nobody, loading: sending, loadingLabel: 'Sending…', touch: true) { // lint-ok: disabled-not-validation — nobody is offered at all, so no edit can make it sendable; nobodyText says why
                  on click: send()
                }
              }
              block {
                visibility: phase == 'sent'
                grow: doneFills
                // On a phone's receipt list Done fills the width at a 44px height.
                Button(label: 'Done', variant: 'primary', fullWidth: doneFills, size: doneFills ? 'lg' : 'md') { on click: close() }
              }
            }
          }
        }
        // The end of the content, for the footer's line: one pixel high, it
        // hangs over the footer's last pixel and gives the space back.
        block {
          id: footEndId
          height: 1px
          margin: 'calc(0px - 1px) 0 -0px 0'
          aria-hidden: 'true'
        }
      }
    }
  }
}
