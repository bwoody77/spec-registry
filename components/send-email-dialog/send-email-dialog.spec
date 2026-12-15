@extern { focusFormField } from "@spec/components/forms-focus.js"
@extern { canFrameHtml } from "@spec/components/html-frame.js"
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
// sender knows without opening the preview: { button?, text? } (a Pay online
// button, who is paid).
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
//   · open(file)
// send and preview also carry `attachments` (the files on the email now) when
// the host gave `attachments`, and `options` ({ key: on }) when it gave `options`.
// When `addresses` is 'typed', send is { requestId, to, cc, bcc, subject, message }, each
// line [{ email, name?, userId? }], and so is preview, its `copyFor` an address.

// The pure parts. People are `{ id, name, email }`; a skipped person also
// carries `why`, the sentence the host wrote for them.

fn sedStr(v: any) -> string {
  if v == null { return '' }
  return '' + v
}

// The ids of a list of people, in order.
fn sedIds(people: any) -> list {
  if !isList(people) { return [] }
  return people |> map(p => p.id)
}

// The people whose ids are in `ids`, in the people list's order.
fn sedPick(people: any, ids: any) -> list {
  if !isList(people) || !isList(ids) { return [] }
  return people |> filter(p => ids |> includes(p.id))
}

// The Cc picker's options: the people offered for Cc who are not on To or
// Cc already. Only these: it takes no typed address. A person the
// host offers with a `why` ("Turned off trip emails") says
// it under their name, so the pick is made knowing it.
fn sedCcOptions(offered: any, toIds: any, ccIds: any) -> list {
  if !isList(offered) { return [] }
  let taken = (isList(toIds) ? toIds : []) + (isList(ccIds) ? ccIds : [])
  return offered
    |> filter(p => !(taken |> includes(p.id)))
    |> map(p => { value: p.id, label: sedStr(p.name), sub: sedCcSub(p) })
}

fn sedCcSub(p: any) -> string {
  let email = sedStr(p.email) |> trim()
  let why = sedStr(p.why) |> trim()
  if email != '' && why != '' { return email + ' · ' + why }
  return email != '' ? email : why
}

// "Not sent" minus whoever was just picked as a Cc: picking them is the way
// past their reason, so they leave the list.
fn sedSkippedLeft(skipped: any, ccIds: any) -> list {
  if !isList(skipped) { return [] }
  let picked = isList(ccIds) ? ccIds : []
  return skipped |> filter(p => !(picked |> includes(p.id)))
}

// What a person may do with a line: 'edit', 'locked' or 'hidden'.
fn sedLineMode(fields: any, line: string) -> string {
  if fields == null { return 'edit' }
  let mode = sedStr(fields[line])
  return mode == 'locked' || mode == 'hidden' ? mode : 'edit'
}

// These people less whoever is on one of the two lists, by address: what a
// line may suggest, and who is still "Not sent" once addresses are typed. A
// person with no address stays.
fn sedNotOn(people: any, a: any, b: any) -> list {
  if !isList(people) { return [] }
  return people |> filter(p => !emailChipsHas(a, p.email) && !emailChipsHas(b, p.email))
}

// Where a reply goes, as a line of people: an address, or { name?, email }.
fn sedReplyTo(v: any) -> list {
  if v == null { return [] }
  if typeOf(v) == 'string' { return emailTrim(v) == '' ? [] : [{ email: emailTrim(v) }] }
  return sedStr(v.email) |> trim() == '' ? [] : [v]
}

// A locked line's people, as text.
fn sedPeopleText(people: any) -> string {
  if !isList(people) { return '' }
  return people |> map(p => emailPersonLabel(p)) |> join(', ')
}

// Where a column's head and values sit, from the host's `align`: the Spec word.
fn sedColumnEdge(align: any, i: number) -> string {
  return isList(align) && i < align.length && align[i] == 'right' ? 'end' : 'start'
}

// The host's read-only details: `facts` [{ label, value }] and a table of
// `columns` and `rows` (each a list of cells), drawn as ONE grid so each
// column sizes to its widest cell: the head's cells, then the body's, row by
// row. No rows, no table (not even the head).
fn sedTableHead(columns: any, rows: any, align: any) -> list {
  let cols = isList(columns) ? columns : []
  if cols.length == 0 || !isList(rows) || rows.length == 0 { return [] }
  return cols |> map((c, i) => { key: 'h' + i, text: sedStr(c), align: sedColumnEdge(align, i) })
}

fn sedTableCells(columns: any, rows: any, align: any) -> list {
  let cols = isList(columns) ? columns : []
  if cols.length == 0 || !isList(rows) || rows.length == 0 { return [] }
  return rows
    |> map((r, ri) => cols |> map((c, ci) => { key: 'r' + ri + 'c' + ci, text: sedCellAt(r, ci), sub: sedCellSub(r, ci), align: sedColumnEdge(align, ci) }))
    |> reduce((all, row) => all + row, [])
}

// That grid's columns: one auto-sized track per column. One that holds a second
// line may shrink to its words when the table is too wide, so that line wraps
// and the last column stays in view.
fn sedTableCols(columns: any, rows: any) -> string {
  let cols = isList(columns) ? columns : []
  if cols.length == 0 { return 'auto' }
  if !sedHasSubs(cols, rows) { return 'repeat(' + cols.length + ', max-content)' }
  return cols |> map((c, i) => sedColumnHasSub(rows, i) ? 'minmax(min-content, max-content)' : 'max-content') |> join(' ')
}

fn sedColumnHasSub(rows: any, i: number) -> boolean {
  return isList(rows) && (rows |> some(r => sedCellSub(r, i) != ''))
}

fn sedHasSubs(columns: any, rows: any) -> boolean {
  return isList(columns) && (columns |> map((c, i) => sedColumnHasSub(rows, i)) |> some(has => has))
}

// On a phone a table of more than three columns is too wide, so each row
// becomes two lines in a two-column grid (Vector #7301, Bryan's pick): the
// first two values, then the rest with their column's name beside each. The
// last column sits at the right end of the first line, because all the named
// ones do not fit on the second. Cells in order, two a line; `top` is the gap
// above a row after the first.
fn sedStackCells(columns: any, rows: any) -> list {
  let cols = isList(columns) ? columns : []
  if cols.length < 4 || !isList(rows) { return [] }
  let last = cols.length - 1
  let rest = cols |> map((c, i) => { label: sedStr(c), at: i }) |> filter(c => c.at > 1 && c.at < last)
  let named = rest.length % 2 == 0 ? rest : rest + [{ label: '', at: -1 }]
  return rows
    |> map((r, ri) => [
         { key: 'r' + ri + 'a', label: '', text: sedCellAt(r, 0), sub: sedCellSub(r, 0), endLabel: '', end: '', endSub: '', top: ri == 0 ? '0px' : '6px' },
         { key: 'r' + ri + 'b', label: '', text: sedCellAt(r, 1), sub: sedCellSub(r, 1), endLabel: sedStr(cols[last]), end: sedNamedValue(r, last), endSub: sedCellSub(r, last), top: ri == 0 ? '0px' : '6px' }
       ] + (named |> map(c => { key: 'r' + ri + 'c' + c.at, label: c.label, text: c.at < 0 ? '' : sedNamedValue(r, c.at), sub: sedCellSub(r, c.at), endLabel: '', end: '', endSub: '', top: '0px' })))
    |> reduce((all, row) => all + row, [])
}

// A cell is its text, or { text, sub }.
fn sedCellAt(row: any, i: number) -> string {
  if !isList(row) || i < 0 || i >= row.length { return '' }
  let cell = row[i]
  return typeOf(cell) == 'map' ? sedStr(cell.text) : sedStr(cell)
}

// A cell's second line, '' when it has none.
fn sedCellSub(row: any, i: number) -> string {
  if !isList(row) || i < 0 || i >= row.length { return '' }
  let cell = row[i]
  return typeOf(cell) == 'map' ? sedSubLine(sedStr(cell.sub)) : ''
}

// A short range ("Dec 14, 2025 – Sep 8, 2026") that has to wrap breaks after
// its dash, not inside a date: the spaces in each half become no-break ones.
fn sedSubLine(v: string) -> string {
  let s = v |> trim()
  let halves = s |> split(' – ')
  if halves.length != 2 || (halves |> some(h => h.length > 20)) { return s }
  return halves |> map(h => h |> split(' ') |> join(' ')) |> join(' – ')
}

// A value beside its name is never blank: a name alone reads as a mistake.
fn sedNamedValue(row: any, i: number) -> string {
  let v = sedCellAt(row, i) |> trim()
  return v == '' ? '—' : v
}

// The preview's "To" and "Cc" lines: addresses, as the email carries them.
fn sedAddresses(people: any) -> string {
  if !isList(people) { return '' }
  return people |> map(p => sedStr(p.email) |> trim()) |> filter(e => e != '') |> join(', ')
}

// The person whose copy shows: the one picked, while still on the email, else
// the first on To (or Cc).
fn sedCopyId(people: any, wanted: string) -> string {
  if !isList(people) || people.length == 0 { return '' }
  if people |> some(p => p.id == wanted) { return wanted }
  return people[0].id
}

// What the preview was asked for, to tell whether anything changed since.
fn sedAskKey(toIds: any, ccIds: any, subject: string, message: string, copyId: string) -> string {
  return (toIds |> join(',')) + '|' + (ccIds |> join(',')) + '|' + copyId + '|' + subject + '|' + message
}

// The lines above the previewed email. A blank one is left out.
fn sedHeadLines(sender: string, toLine: string, ccLine: string, bccLine: string, subject: string) -> list {
  return [
    { key: 'from', label: t('From'), text: sender, strong: false },
    { key: 'to', label: t('To'), text: toLine, strong: false },
    { key: 'cc', label: t('Cc'), text: ccLine, strong: false },
    { key: 'bcc', label: t('Bcc'), text: bccLine, strong: false },
    { key: 'subject', label: t('Subject'), text: subject, strong: true }
  ] |> filter(l => l.text != '')
}

// ── The receipt list (avento-apps#296, design 3.6) ──────────────────────────

fn sedNum(v: any) -> number {
  let s = sedStr(v)
  return s == '' ? 0 : parseInt(s, 10)
}

// An offset written after an ISO time ('Z', '+02:00', '-0500'), in minutes east.
fn sedZoneMin(z: string) -> number {
  if z == '' || z == 'Z' { return 0 }
  let digits = regexReplace(z, '[^0-9]', '')
  let mins = sedNum(digits |> slice(0, 2)) * 60 + sedNum(digits |> slice(2, 4))
  return (z |> slice(0, 1)) == '-' ? 0 - mins : mins
}

// An instant as epoch milliseconds: an ISO time, in UTC ('Z' or nothing) or
// with an offset, or a number already. Anything else is null. Days since 1970
// by Howard Hinnant's days-from-civil, so every target agrees with no Date.
fn sedIsoMs(v: any) -> any {
  if v == null { return null }
  if typeOf(v) == 'number' { return v }
  let m = regexMatch(sedStr(v) |> trim(), '^([0-9]{4})-([0-9]{2})-([0-9]{2})[T ]([0-9]{2}):([0-9]{2})(?::([0-9]{2}))?(?:[.]([0-9]+))?(Z|[+-][0-9]{2}:?[0-9]{2})?$')
  if m == null { return null }
  let mo = sedNum(m[2])
  let y = mo <= 2 ? sedNum(m[1]) - 1 : sedNum(m[1])
  let era = floor(y / 400)
  let yoe = y - era * 400
  let doy = floor((153 * ((mo + 9) % 12) + 2) / 5) + sedNum(m[3]) - 1
  let days = era * 146097 + yoe * 365 + floor(yoe / 4) - floor(yoe / 100) + doy - 719468
  let frac = sedNum((sedStr(m[7]) + '000') |> slice(0, 3))
  let utc = days * 86400000 + sedNum(m[4]) * 3600000 + sedNum(m[5]) * 60000 + sedNum(m[6]) * 1000 + frac
  return utc - sedZoneMin(sedStr(m[8])) * 60000
}

// An instant's clock time, "3:42 PM", at an offset in minutes east; with no
// offset, the device's own at that instant (localOffsetMin).
fn sedClockAt(ms: any, offsetMin: any) -> string {
  if ms == null { return '' }
  let off = offsetMin == null ? localOffsetMin(ms) : offsetMin
  let day = 86400000
  let into = ((ms + off * 60000) % day + day) % day
  let mins = floor(into / 60000)
  let h = floor(mins / 60)
  let hour = h % 12 == 0 ? 12 : h % 12
  let ampm = h < 12 ? calendarMeridiem('am') : calendarMeridiem('pm')
  return hour + ':' + padStart('' + (mins % 60), 2, '0') + ' ' + ampm
}

// What a receipt says: its words, its tone ('plain', 'muted', 'bad') and
// whether it offers Resend… (a bounce or a failure; never spam). A state the
// dialog does not know reads as no answer yet.
fn sedReceiptState(r: any, offsetMin: any) -> map {
  let state = sedStr(r.state)
  let why = sedStr(r.reason) |> trim()
  if state == 'delivered' {
    let at = sedClockAt(sedIsoMs(r.at), offsetMin)
    return { text: at == '' ? t('Delivered') : t("Delivered {at}"), tone: 'plain', resend: false }
  }
  if state == 'bounced' { return { text: why == '' ? t('Bounced') : t("Bounced: {why}"), tone: 'bad', resend: true } }
  if state == 'complained' { return { text: t('Marked as spam'), tone: 'bad', resend: false } }
  if state == 'failed' { return { text: why == '' ? t('Not sent') : t("Not sent: {why}"), tone: 'bad', resend: true } }
  return { text: t('Sending…'), tone: 'muted', resend: false }
}

fn sedLineName(line: any) -> string {
  let l = sedStr(line)
  if l == 'cc' { return t('Cc') }
  if l == 'bcc' { return t('Bcc') }
  return l == 'to' ? t('To') : ''
}

// One row per address, every message's in order: the first send's, then each
// resend's.
fn sedReceiptRows(messages: any) -> list {
  if !isList(messages) { return [] }
  return messages
    |> map(m => isList(m.receipts) ? m.receipts : [])
    |> reduce((all, rs) => all + rs, [])
    |> map(r => {
         key: sedStr(r.id) != '' ? sedStr(r.id) : sedStr(r.email),
         line: sedLineName(r.line),
         address: sedStr(r.email) != '' ? sedStr(r.email) : sedStr(r.name),
         state: sedReceiptState(r, null),
         receipt: r
       })
}

// The messages to ask about again.
fn sedMessageIds(messages: any) -> list {
  if !isList(messages) { return [] }
  return messages |> map(m => sedStr(m.id)) |> filter(id => id != '')
}

// The files. A stored file is { ref, filename, content_type, size_bytes }; one
// the person attached here has no `ref` yet and carries `file`, what the picker
// gave (the browser's File in `file.file`, a native `file.uri`), for the host to
// store when it sends.

// A size as people read it: 500 B, 84 KB, 2.5 MB.
fn sedFileSize(bytes: any) -> string {
  let n = bytes == null ? 0 : bytes
  if n < 1024 { return round(n) + ' B' }
  if n < 1048576 { return round(n / 1024) + ' KB' } // i18n-ignore: a unit symbol, the same in every language
  return round(n / 104857.6) / 10 + ' MB' // i18n-ignore: a unit symbol, the same in every language
}

fn sedFilesTotal(files: any) -> number {
  if !isList(files) { return 0 }
  return files |> reduce((sum, f) => sum + (f.size_bytes == null ? 0 : f.size_bytes), 0)
}

// THE files rule, one fn so Send can run it too: the host may fill files already
// over the limit, which a refused attach never sees.
fn sedFilesTooBig(files: any, max: number) -> boolean {
  return sedFilesTotal(files) > max
}

// The limit as the message names it: 10 MB.
fn sedFileLimit(max: number) -> string {
  return sedFileSize(max)
}

// The refusal when a file would take the files over the limit.
fn sedTooBigText(name: string, limit: string) -> string {
  return t("Files can be {limit} in all, so {name} was not attached.")
}

// The switches with one turned on or off.
fn sedSetOption(values: any, key: string, on: boolean) -> map {
  let others = values == null ? [] : (entries(values) |> filter(e => e[0] != key))
  return (others + [[key, on]]) |> fromEntries
}

// What the files and switches are, to tell whether the preview needs asking again.
fn sedExtrasKey(files: any, values: any) -> string {
  let names = isList(files) ? (files |> map(f => sedStr(f.filename) + ':' + f.size_bytes) |> join(',')) : ''
  let on = values == null ? '' : (entries(values) |> map(e => e[0] + '=' + e[1]) |> join(','))
  return names + '|' + on
}

fn sedPickedFile(f: any) -> map {
  return { ref: '', filename: sedStr(f.name), content_type: sedStr(f.type), size_bytes: f.size == null ? 0 : f.size, file: f }
}

// The host's switches, [{ key, label, value? }], as { key: on }.
fn sedOptionValues(options: any) -> map {
  if !isList(options) { return {} }
  return options |> map(o => [sedStr(o.key), o.value == true]) |> fromEntries
}

// What send and preview carry beyond the words: files and switches, each only
// when the host gave them, so a host that gives neither gets what it always got.
fn sedSendExtras(hasFiles: boolean, files: any, hasOptions: boolean, values: any) -> map {
  let withFiles = hasFiles ? { attachments: files } : {}
  return hasOptions ? { ...withFiles, options: values } : withFiles
}

// ── What Send checks (avento-apps#295, design 3.3) ──────────────────────────
// Send is never disabled to check (only when nobody at all can receive it): a
// click runs these, marks each bad field and names the first problem beside
// Send. A problem is { field, text, short }: `text` under its field, `short`
// in the line beside Send. In that line's order: To, addresses, counts,
// subject, message, files. The server runs the same checks.

fn sedProblem(field: string, text: string, short: string) -> map {
  return { field: field, text: text, short: short }
}

// The first problem's words for a field, '' for none; with '' for the field,
// the first of all.
fn sedProblemFor(problems: list, field: string) -> string {
  let hit = problems |> filter(p => field == '' || p.field == field)
  return hit.length > 0 ? hit[0].text : ''
}

// Each address once, on the first line it is on: Cc less To, Bcc less both.
fn sedLinesOnce(to: any, cc: any, bcc: any) -> map {
  let t = isList(to) ? to : []
  let c = (isList(cc) ? cc : []) |> filter(p => !emailChipsHas(t, p.email))
  let b = (isList(bcc) ? bcc : []) |> filter(p => !emailChipsHas(t, p.email) && !emailChipsHas(c, p.email))
  return { to: t, cc: c, bcc: b }
}

// Text still in a line's field that is not an address (a comma parts two, so
// one holding a comma never is).
fn sedPendingBad(pending: any) -> boolean {
  let v = emailTrim(sedStr(pending))
  return v != '' && (emailFieldError(v) != '' || includes(v, ','))
}

// A line's people with what is still typed in it, when that is an address:
// Send takes it with the rest.
fn sedLineWith(line: map) -> list {
  return sedPendingBad(line.pending) ? line.list : emailChipsWithPending(line.list, line.pending, [])
}

// The first address on a line, typed or filled by the host, that is not one.
fn sedBadAddress(line: map) -> string {
  if sedPendingBad(line.pending) { return emailTrim(sedStr(line.pending)) }
  let bad = line.list |> filter(p => emailFieldError(sedStr(p.email)) != '')
  return bad.length > 0 ? sedStr(bad[0].email) : ''
}

fn sedBadProblem(key: string, v: string) -> map {
  return sedProblem(key, emailNotAnAddress(v), t("“{v}” isn't a valid address"))
}

fn sedLineCountProblem(key: string, max: number) -> map {
  let line = sedLineName(key)
  return sedProblem(key, t("No more than {max} addresses on this line."), t("{line} has more than {max} addresses"))
}

// The lines' problems when addresses are typed. `lines` is To, Cc and Bcc, in
// that order, each { key, list, pending, edit }. A line the host locked or hid
// is its own (its server checks it again), so only an `edit` one is faulted.
// Counts are of each address once (sedLinesOnce); going over `totalMax` is
// said on the line whose addresses take the email past it.
fn sedLineProblems(lines: list, max: number, totalMax: number) -> list {
  let to = lines[0]
  let nobody = to.edit && to.list.length == 0 && emailTrim(sedStr(to.pending)) == ''
  let none = nobody ? [sedProblem('to', t('Add at least one To address.'), t('To needs an address'))] : []
  let bad = lines |> filter(l => l.edit && sedBadAddress(l) != '') |> map(l => sedBadProblem(l.key, sedBadAddress(l)))
  let once = sedLinesOnce(sedLineWith(lines[0]), sedLineWith(lines[1]), sedLineWith(lines[2]))
  let counts = [once.to.length, once.cc.length, once.bcc.length]
  let over = lines |> filter((l, i) => l.edit && counts[i] > max) |> map(l => sedLineCountProblem(l.key, max))
  let sums = [counts[0], counts[0] + counts[1], counts[0] + counts[1] + counts[2]]
  let past = lines |> filter((l, i) => l.edit && sums[i] > totalMax)
  let editable = lines |> filter(l => l.edit)
  let all = sums[2] > totalMax && editable.length > 0
    ? [sedProblem(past.length > 0 ? past[0].key : editable[editable.length - 1].key, t("No more than {totalMax} addresses in all."), t("More than {totalMax} addresses in all"))]
    : []
  return none + bad + over + all
}

// The lines' problems when people are offered (cf's): nobody picked at all
// (nobody on To but someone on Cc is allowed, `ccOnlyText`), then more than
// `max` on a line the person can change, then more than `totalMax` in all, on
// the first such line whose running count passes it, as typed lines do.
fn sedOfferedProblems(toIds: any, ccIds: any, toEdit: boolean, ccEdit: boolean, max: number, totalMax: number) -> list {
  let lines = [{ key: 'to', n: isList(toIds) ? toIds.length : 0, edit: toEdit }, { key: 'cc', n: isList(ccIds) ? ccIds.length : 0, edit: ccEdit }]
  let sums = [lines[0].n, lines[0].n + lines[1].n]
  let none = sums[1] == 0 ? [sedProblem('to', t('Pick at least one person to send to.'), t('To needs someone'))] : []
  let over = lines |> filter(l => l.edit && l.n > max) |> map(l => sedLineCountProblem(l.key, max))
  let past = lines |> filter((l, i) => l.edit && sums[i] > totalMax)
  let all = past.length > 0 ? [sedProblem(past[0].key, t("No more than {totalMax} addresses in all."), t("More than {totalMax} addresses in all"))] : []
  return none + over + all
}

// The subject's and the message's problems, whoever it goes to.
fn sedTextProblems(subject: any, message: any, subjectMax: number, messageMax: number) -> list {
  let s = sedStr(subject) |> trim()
  let m = sedStr(message) |> trim()
  let subj = s == '' ? [sedProblem('subject', t('Enter a subject.'), t('Subject is empty'))]
    : (length(s) > subjectMax ? [sedProblem('subject', t("Keep the subject under {subjectMax} characters."), t('Subject is too long'))]
    : (includes(s, '\n') || includes(s, '\r') ? [sedProblem('subject', t('Keep the subject on one line.'), t('Subject has a line break'))] : []))
  let msg = m == '' ? [sedProblem('message', t('Enter a message.'), t('Message is empty'))]
    : (length(m) > messageMax ? [sedProblem('message', t("Keep the message under {messageMax} characters."), t('Message is too long'))] : [])
  return subj + msg
}

// The files' problem: over `max` in all (sedFilesTooBig, the rule Attach runs).
fn sedFileProblems(files: any, max: number) -> list {
  if !sedFilesTooBig(files, max) { return [] }
  let limit = sedFileLimit(max)
  return [sedProblem('files', t("Files can be {limit} in all. Remove one to send."), t("Files are over {limit}"))]
}

// The id of one send, made as the dialog opens: the email capability holds it
// once per tenant, so a double click or a retry after a lost reply sends one
// email. Spec has no random source, so it is the instant (ms) and the page's
// own counter: two opens collide only in the same millisecond with the same
// counter, in the same tenant.
fn sedRequestId(ms: number, n: string) -> string {
  return 'sed-' + ms + '-' + n
}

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
  // What the email adds by itself: { button?, text? } (null none).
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
    receiptRows: receiptMode ? sedReceiptRows(result.messages) : []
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
    hasAdded: added != null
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

// One address line when addresses are typed: the label beside the field, the
// people as plain text when the host locked it, nothing when it is hidden or a
// locked Cc or Bcc holds nobody.
component SendEmailAddressLine(
  label: text = '',
  mode: string = 'edit',
  people: list = [],
  pending: string = '',
  suggestions: list = [],
  field: string = '',
  errorMessage: text = '',
  max: number = 10,
  actionLabel: text = '',
  disabled: boolean = false,
  labelWidth: string = '72px',
  chipBackground: string = ''
) {
  match mode {
    'edit' -> {
      block {
        layout: horizontal, gap: 10px, align: start
        block {
          width: labelWidth
          padding: '9px 0 0 0'
          text(label) { color: semantic.text-secondary, style: type.body-sm }
        }
        block {
          grow: true
          min-width: 0px
          EmailChipsField(value: people, pending: pending, suggestions: suggestions, ariaLabel: label, error: errorMessage != '', errorMessage: errorMessage, max: max, disabled: disabled, field: field, testId: field, actionLabel: actionLabel, chipBackground: chipBackground) {
            on change(v): emit("change", v)
            on pending(v): emit("pending", v)
            on action: emit("action")
          }
        }
      }
    }
    'locked' -> { SendEmailLockedLine(label: label, people: people, shown: people.length > 0, labelWidth: labelWidth) }
    _ -> {}
  }
}

// A line the host locked: who is on it, as text. Also where replies go.
component SendEmailLockedLine(label: text = '', people: list = [], shown: boolean = true, labelWidth: string = '56px', testId: string = 'send-email-locked') {
  block {
    visibility: shown
    layout: horizontal, gap: 10px, align: start
    data-testid: testId
    block {
      width: labelWidth
      padding: '1px 0 0 0'
      text(label) { color: semantic.text-secondary, style: type.body-sm }
    }
    block {
      grow: true
      min-width: 0px
      text(sedPeopleText(people)) { color: semantic.text-primary, style: type.body-md, overflow-wrap: 'anywhere' }
    }
  }
}

// SendEmailDialog's sent state when the host has receipts: one row per
// address with its line, the address and what became of it (sedReceiptRows),
// and Resend… on a bounce or a failure, which emits `resend(receipt)`. Three
// columns in a dialog; `stacked` (a phone, and always on iOS and Android) puts
// the address over its state, the line at the end of the first line.
component SendEmailReceipts(rows: list = [], stacked: boolean = false) {
  @computed {
    last: rows.length - 1
  }
  block {
    data-testid: 'send-email-receipts'
    // A match, so only the layout in use is in the page.
    match stacked {
      true -> {
        block {
          layout: vertical
          each rows as r, i (r.key) {
            block {
              layout: vertical, gap: 2px
              padding: '10px 0'
              border-bottom: i == last ? 'none' : borders.default
              data-receipt: r.key
              block {
                layout: horizontal, gap: 10px, align: baseline
                block {
                  grow: true
                  min-width: 0px
                  text(r.address) { color: semantic.text-primary, style: type.body-md, overflow-wrap: 'anywhere' }
                }
                text(r.line) { color: semantic.text-tertiary, style: type.body-sm }
              }
              block {
                layout: horizontal, gap: 10px, align: center
                block {
                  grow: true
                  min-width: 0px
                  SendEmailReceiptState(state: r.state)
                }
                SendEmailResendButton(row: r) { on resend(v): emit("resend", v) }
              }
            }
          }
        }
      }
      _ -> {
        // ONE grid, three cells a row, so the addresses line up: the address
        // column as wide as the widest, the state on one line after it.
        block {
          layout: grid, columns: '42px minmax(0, max-content) minmax(0, 1fr)'
          each rows as r, i (r.key) {
            block {
              layout: horizontal, align: center
              padding: '8px 12px 8px 0'
              border-bottom: i == last ? 'none' : borders.default
              data-receipt: r.key
              text(r.line) { color: semantic.text-tertiary, style: type.body-sm }
            }
            block {
              layout: horizontal, align: center
              padding: '8px 12px 8px 0'
              border-bottom: i == last ? 'none' : borders.default
              data-receipt: r.key
              text(r.address) { color: semantic.text-primary, style: type.body-md, overflow-wrap: 'anywhere' }
            }
            block {
              layout: horizontal, gap: '0px 12px', align: center, wrap
              padding: '8px 0'
              border-bottom: i == last ? 'none' : borders.default
              data-receipt: r.key
              SendEmailReceiptState(state: r.state)
              SendEmailResendButton(row: r) { on resend(v): emit("resend", v) }
            }
          }
        }
      }
    }
  }
}

// The host's switches ("Include a Pay online link"), each `{ key, label }` with
// `values` `{ key: on }`. Emits change({ key, on }). Locked, each is a line of
// text saying whether it is on; hidden is the dialog's to leave out.
component SendEmailOptions(options: list = [], values: map = null, mode: string = 'edit', disabled: boolean = false) {
  block {
    layout: vertical, gap: 6px
    data-testid: 'send-email-options'
    each options as o (o.key) {
      match mode {
        'locked' -> {
          text(sedStr(o.label) + ': ' + (values != null && values[o.key] == true ? t('On') : t('Off'))) { color: semantic.text-primary, style: type.body-md }
        }
        _ -> {
          Checkbox(label: sedStr(o.label), checked: values != null && values[o.key] == true, disabled: disabled, testId: 'send-email-option-' + o.key) {
            on change(v): emit("change", { key: o.key, on: v })
          }
        }
      }
    }
  }
}

// A receipt's words, in its tone: red for a bounce, spam or a failure, quiet
// while there is no answer yet.
component SendEmailReceiptState(state: map = null) {
  @computed {
    tone: state != null ? sedStr(state.tone) : 'muted'
    words: state != null ? sedStr(state.text) : ''
    color: tone == 'bad' ? semantic.destructive : (tone == 'muted' ? semantic.text-tertiary : semantic.text-primary)
  }
  text(words) { color: color, style: type.body-md }
}

// Resend… on a row that offers it, named for its address.
component SendEmailResendButton(row: map = null) {
  @computed {
    shown: row != null && row.state != null && row.state.resend == true
    address: row != null ? sedStr(row.address) : ''
  }
  block {
    visibility: shown
    Button(label: 'Resend…', variant: 'link', size: 'sm', touch: true, ariaLabel: "Resend to {address}") { on click: emit("resend", row.receipt) }
  }
}

// The email's files: a chip each with its name, size (not on a phone), Open and Remove, then
// Attach a file. Locked, the chips have no Remove and there is no Attach.
// Emits open(i) · remove(i) · attach. `error` is the files' problem, under
// them, and `data-field` (`field`) lets a Send check mark and focus them.
// The Preview tab draws them too (spec#548): locked, with no "Attached"
// label (`label: false`), its own `testId` and no `field`, so Send's check
// still finds the Edit tab's.
component SendEmailFiles(
  files: list = [],
  mode: string = 'edit',
  error: text = '',
  labelWidth: string = '56px',
  background: string = '',
  disabled: boolean = false,
  // A phone: the chip leaves out the size, so the name has the row (as the
  // approved mockup's phone state draws it).
  compact: boolean = false,
  label: boolean = true,
  testId: string = 'send-email-files',
  field: string = 'send-email-files'
) {
  @computed {
    editable: mode == 'edit'
    chipBg: background != '' ? background : semantic.surface-raised
  }
  block {
    layout: horizontal, gap: 10px, align: start
    data-testid: testId
    block {
      visibility: label
      width: labelWidth
      // Beside a file's box when there is one, else beside the bare link.
      padding: files.length > 0 ? '7px 0 0 0' : '0'
      text('Attached') { color: semantic.text-secondary, style: type.body-sm }
    }
    block {
      grow: true
      min-width: 0px
      layout: vertical, gap: 4px
      data-field: field
      block {
        layout: horizontal, gap: '6px 12px', align: center, wrap
        each files as f, i {
          block {
            layout: horizontal, gap: 8px, align: center
            min-width: 0px
            max-width: '100%'
            padding: '4px 6px 4px 10px'
            border: borders.default
            border-radius: 8px
            background: chipBg
            data-testid: 'send-email-file'
            Icon(name: 'file-text', size: 16, color: semantic.text-tertiary)
            // One line: a long name is cut short with an ellipsis, never broken.
            text(sedStr(f.filename)) { color: semantic.text-primary, style: type.body-md, white-space: 'nowrap', text-overflow: 'ellipsis', overflow: 'hidden' }
            block {
              visibility: !compact
              text(sedFileSize(f.size_bytes)) { color: semantic.text-tertiary, style: type.body-sm, white-space: 'nowrap' }
            }
            Button(label: 'Open', variant: 'link', ariaLabel: "Open {f.filename}", touch: true) { on click: emit("open", i) }
            // Below 768px Remove's `touch` box is 44px wide (Button 0.16.1,
            // spec#538): it reaches about 12px past the xs x on each side, so
            // 4px more than the chip's 8px gap keeps it off Open's face.
            block {
              visibility: editable
              margin-left: responsive(4px, md: 0px)
              Button(label: "Remove {f.filename}", iconOnly: 'x', variant: 'ghost', size: 'xs', disabled: disabled, touch: true) { on click: emit("remove", i) }
            }
          }
        }
        block {
          visibility: editable
          Button(label: 'Attach a file', variant: 'link', iconLeft: 'paperclip', disabled: disabled, touch: true) { on click: emit("attach") }
        }
      }
      ErrorLine(message: error, name: 'send-email-files', level: type.body-sm)
    }
  }
}

// SendEmailDialog's Preview tab: the finished email as the server rendered it,
// under the lines a reader sees above it. Drawn only while the tab is open.
component SendEmailPreview(
  // 'loading' | 'ready' | 'failed' | 'blocked' (Send would refuse it: `problem`)
  state: string = 'loading',
  problem: text = '',
  // [{ key, label, text, strong }]
  headLines: list = [],
  pickCopy: boolean = false,
  // [{ value, label }], and the id showing
  copyChoices: list = [],
  copyId: string = '',
  html: string = '',
  plain: string = '',
  sendError: text = '',
  // The email's files, read-only, under it (spec#548): Open emits open(i).
  files: list = [],
  showFiles: boolean = false,
  fileBackground: string = ''
) {
  @state { part: 'html' }

  @computed {
    // iOS and Android have no frame for HTML: the plain text, and no switch.
    framed: canFrameHtml()
    partOptions: [{ value: 'html', label: t('HTML') }, { value: 'text', label: t('Plain text') }]
    showCopy: pickCopy && copyChoices.length > 0
    body: state != 'ready' ? state : (framed && part == 'html' ? 'html' : 'text')
  }

  block {
    layout: vertical, gap: 10px
    data-testid: 'send-email-preview'

    block {
      layout: horizontal, gap: 8px, align: center, justify: between, wrap
      block {
        visibility: showCopy
        layout: horizontal, gap: 8px, align: center
        text('Copy for') { color: semantic.text-primary, style: type.body-md, white-space: 'nowrap' }
        Select(options: copyChoices, value: copyId, ariaLabel: 'Copy for', size: 'sm', testId: 'send-email-copy-for') { on change(v): emit("copy", v) }
      }
      block { grow: true }
      block {
        visibility: framed
        data-testid: 'send-email-part'
        SegmentedControl(options: partOptions, value: part, ariaLabel: 'HTML or plain text', size: 'sm') { on change(v): { part = v } }
      }
    }

    block {
      // Each label on its value's first baseline (spec#548): the label's
      // smaller level sat a few px above the value's.
      layout: grid, columns: '56px minmax(0, 1fr)', gap: '3px 10px', align: baseline
      data-testid: 'send-email-heads'
      // Each cell is a 20px-tall column, text at its top: text() takes no
      // line-height (and a block's `line-height:` is a parse error), so the
      // row height is the block's. `layout: vertical` makes the span a flex
      // item, so no inherited strut can make a one-line row taller than 20px,
      // and a label stays beside the first line of a wrapped address.
      each headLines as l (l.key) {
        // No min-height: on the value's baseline, a 20px label cell would sit
        // lower than the value's and make the row taller.
        block {
          layout: vertical
          text(l.label) { color: semantic.text-secondary, style: type.body-sm }
        }
        block {
          layout: vertical
          min-height: '20px'
          text(l.text) { color: semantic.text-primary, style: l.strong ? type.body-md-strong : type.body-md, overflow-wrap: 'anywhere' }
        }
      }
    }

    match body {
      'html' -> {
        // White in every theme: the email's own page.
        block {
          border: borders.default
          border-radius: 8px
          padding: '18px 20px'
          background: '#ffffff'
          data-testid: 'send-email-html'
          HtmlFrame(html: html, label: 'Email preview')
        }
      }
      'text' -> {
        block {
          border: borders.default
          border-radius: 8px
          padding: '14px 16px'
          background: semantic.surface
          data-testid: 'send-email-text'
          text(plain) { color: semantic.text-primary, style: type.body-sm, font-family: 'ui-monospace, Consolas, monospace', white-space: 'pre-wrap', overflow-wrap: 'anywhere' }
        }
      }
      _ -> {
        block {
          border: borders.default
          border-radius: 8px
          min-height: 150px
          padding: 16px
          layout: vertical, gap: 10px, align: center, justify: center
          text('Loading the preview…') { visibility: body == 'loading', color: semantic.text-tertiary, style: type.body-md }
          text(problem) { visibility: body == 'blocked', color: semantic.text-secondary, style: type.body-md }
          block {
            visibility: body == 'failed'
            layout: vertical, gap: 10px, align: center
            ErrorLine(message: body == 'failed' ? t("The preview didn't load. You can still send.") : '', name: 'send-email-preview')
            Button(label: 'Try again', variant: 'secondary', size: 'sm') { on click: emit("retry") }
          }
        }
      }
    }

    // What goes with it, as the approved mockup's preview draws it: the Edit
    // tab's file box, locked and unlabelled, with the size on a phone too.
    block {
      visibility: showFiles && files.length > 0
      SendEmailFiles(files: files, mode: 'locked', background: fileBackground, compact: false, label: false, testId: 'send-email-preview-files', field: '') {
        on open(i): emit("open", i)
      }
    }

    // The same refusal the Edit tab shows: Send works from here too.
    ErrorBox(message: sendError, name: 'send-email-preview-error', compact: true)
  }
}

// A phone's footer while writing, as the mockup draws it: the line naming the
// first problem Send found, over Cancel and Send at equal width, 44px high.
// Emits cancel() and send().
component SendEmailPhoneButtons(problem: text = '', sendLabel: text = '', nobody: boolean = false, sending: boolean = false) {
  block {
    grow: true
    min-width: 0px
    layout: vertical
    block {
      data-testid: 'send-email-first'
      padding: problem != '' ? '0 0 8px 0' : '0'
      ErrorLine(message: problem, name: 'send-email-first', level: type.body-sm)
    }
    block {
      layout: horizontal, gap: 8px
      block {
        grow: true
        min-width: 0px
        Button(label: 'Cancel', variant: 'secondary', size: 'lg', fullWidth: true, disabled: sending) { on click: emit("cancel") }
      }
      block {
        grow: true
        min-width: 0px
        Button(label: sendLabel, variant: 'primary', size: 'lg', fullWidth: true, iconLeft: 'mail', disabled: nobody, loading: sending, loadingLabel: 'Sending…') { // lint-ok: disabled-not-validation — nobody is offered at all, so no edit can make it sendable; nobodyText says why
          on click: emit("send")
        }
      }
    }
  }
}

// SendEmailDialog's footer: Vector's DialogFooter with the row the dialog gave
// it (padding 12px 20px, a rule above, wrapping when pinned). Pinned on a
// phone: sticky at the screen's bottom on a solid bar with its own rule, fields
// scrolling behind it. Stuck on a desktop: sticky at the card's bottom in the
// dialog's own look, a line above it only while fields are behind it (a
// shadow, so showing it moves nothing), and only once the observer has
// answered, so a short dialog never flashes one.
//
// A component of its own so the observer starts with the dialog's content: the
// dialog mounts closed, Modal builds its content only when it opens, and the
// Intersection provider looks for its element once, a frame after mounting.
// Watched from the dialog itself, it found nothing and the line stayed on over
// a form that fits.
component SendEmailDialogFooter(pinned: boolean = false, endId: string = '') {
  // Is the end of the dialog's content on screen? The end block hangs over the
  // footer's last pixel, so it is in view exactly when nothing is left to
  // scroll to. Out of view, fields are passing behind the footer.
  @observe {
    atEnd: Intersection(selector: '#' + endId)
  }

  @computed {
    behind: !pinned && endId != '' && !atEndLoading && atEnd == false
    footShadow: behind ? '0 -1px 0 ' + semantic.border : 'none'
    footPadding: pinned ? '12px 16px' : '0px'
    footRule: pinned ? borders.default : 'none'
    rowPadding: pinned ? '0px' : '12px 20px'
    rowRule: pinned ? 'none' : borders.default
  }

  block {
    position: 'sticky'
    bottom: 0px
    padding: footPadding
    border-top: footRule
    background: semantic.surface
    shadow: footShadow
    // Above a field's own positioned bits (a focus ring) scrolling behind it.
    z-index: 2
    data-dialog-footer: 'true'
    block {
      padding: '0px'
      // No `align`: the buttons stretch to the row's height.
      block {
        padding: rowPadding
        border-top: rowRule
        background: 'transparent'
        layout: horizontal, gap: 8px, justify: end, wrap: pinned
        @children
      }
    }
  }
}
