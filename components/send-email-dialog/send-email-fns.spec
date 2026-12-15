// Part of the send-email-dialog package: send-email-dialog.toml lists it
// under [source] parts (avento-apps#308). It holds the sed* functions SendEmailDialog and its pieces call.
// A registry file imports no sibling, so the compiler brings this one in
// by name (each sed* fn another file calls) through SPEC_FN_SOURCES.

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
// resend's. A delivery time reads on the offset `offsets` holds for its `at`
// (a map from the time string to minutes east of UTC: the school's clock at
// that instant, so a summer send keeps its daylight-saving offset), else on
// `offsetMin`, else on the device's own clock when both are null (sedClockAt).
fn sedReceiptRows(messages: any, offsetMin: any, offsets: any) -> list {
  if !isList(messages) { return [] }
  return messages
    |> map(m => isList(m.receipts) ? m.receipts : [])
    |> reduce((all, rs) => all + rs, [])
    |> map(r => {
         key: sedStr(r.id) != '' ? sedStr(r.id) : sedStr(r.email),
         line: sedLineName(r.line),
         address: sedStr(r.email) != '' ? sedStr(r.email) : sedStr(r.name),
         state: sedReceiptState(r, sedReceiptOffset(r, offsetMin, offsets)),
         receipt: r
       })
}

// The offset a receipt's time reads on: the one `offsets` names for its `at`,
// else `offsetMin` (null: the device's).
fn sedReceiptOffset(r: any, offsetMin: any, offsets: any) -> any {
  if offsets == null || r == null || sedStr(r.at) == '' { return offsetMin }
  let off = offsets["{sedStr(r.at)}"]
  return off == null ? offsetMin : off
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

// Whether the "what the email adds" row shows (spec#553): when it is given,
// unless its `option` names a switch that is off. A key no switch has shows it.
fn sedAddedOn(added: any, values: any) -> boolean {
  if added == null { return false }
  let key = sedStr(added.option)
  if key == '' || values == null { return true }
  return (entries(values) |> filter(e => e[0] == key && e[1] == false)).length == 0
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
