// SendEmailDialog — review an email before it goes: who gets it, who does
// not and why, the subject and message (both editable), then Send, and a sent
// state naming who it reached.
//
// A registry component since 2026-12-11: moved from Vector's kit
// (kit/send-email-dialog.spec and its helpers utils/send-email-dialog.spec,
// Vector #7023) with the chip it draws, RemovableChip, so Vector's trip sheet
// and cf's servicing mail build from one copy. Same props and emits as
// Vector's. Vector's AppModal became the registry Modal with `chrome: false`:
// the dialog draws its own header, body and footer (the footer is the last
// row of the body, not a pinned slot), and refuses Escape or a backdrop click
// while `sending` itself (`modalClosed` below).
//
// GENERIC: the host owns what is offered and how it is sent. It hands over
// `content` and answers `send` with `sending`, then `sendError` or `result`.
// Recipients are PEOPLE the host offers, never typed addresses: To starts with
// everyone in `content.to` (each removable), and Cc picks from `content.cc`.
//
// `content` is ONE object, null while the host loads it, never five props and
// a ready flag (a watch on one prop reads a sibling's OLD value in the same
// tick):
//   { to: [{ id, name, email }], cc: [{ id, name, email, why? }],
//     skipped: [{ id, name, email, why }], subject, message,
//     details?: { facts: [{ label, value }], columns: [text], rows: [[text]] } }
// A Cc person may be one of `skipped` (a host may offer people who turned off
// its emails): picking them takes them off "Not sent", and their `why` shows
// under their name in the picker.
// `details` is what the host adds to every copy about its subject (a trip's
// facts and legs, a statement's lines), drawn read-only under the message.
// It fills the form on the open edge, or when it arrives while open; a form
// the person already typed in is never overwritten by a late answer.
//
// `greeting` and `links` are drawn around the message, read-only: what the
// host adds to every copy whatever the message says (a greeting by name, the
// links every copy carries).
//
// `result` is the sent state: { title, sent: [person], notSent: [person+why] }.
// The host builds it from its server's answer, so the words are its own.
//
// Send is never disabled to check the fields: a click checks them and says
// what is wrong. It IS disabled when nobody at all can receive the email (no
// one on To and no one to Cc), and the dialog says so in `nobodyText`, which
// can name the way out (the side action, drawn as a real button then).
// Nobody on To but someone to Cc says `ccOnlyText`.
//
// Emits: close · send({ to: [id], cc: [id], subject, message }) · side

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

// "Name · email", or whichever of the two there is.
fn sedPersonLabel(p: any) -> string {
  if p == null { return '' }
  let name = sedStr(p.name) |> trim()
  let email = sedStr(p.email) |> trim()
  if name != '' && email != '' && name != email { return name + ' · ' + email }
  if name != '' { return name }
  return email
}

// The Cc picker's options: the people offered for Cc who are not on To or
// Cc already. Only these; the dialog takes no typed address. A person the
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

// The host's read-only details: `facts` [{ label, value }] and a table of
// `columns` and `rows` (each a list of strings), drawn as ONE grid so each
// column sizes to its widest cell: the head's cells, then the body's, row by
// row. No rows, no table (not even the head).
fn sedTableHead(columns: any, rows: any) -> list {
  let cols = isList(columns) ? columns : []
  if cols.length == 0 || !isList(rows) || rows.length == 0 { return [] }
  return cols |> map((c, i) => { key: 'h' + i, text: sedStr(c) })
}

fn sedTableCells(columns: any, rows: any) -> list {
  let cols = isList(columns) ? columns : []
  if cols.length == 0 || !isList(rows) || rows.length == 0 { return [] }
  return rows
    |> map((r, ri) => cols |> map((c, ci) => { key: 'r' + ri + 'c' + ci, text: isList(r) && ci < r.length ? sedStr(r[ci]) : '' }))
    |> reduce((all, row) => all + row, [])
}

// That grid's columns: one auto-sized track per column.
fn sedTableCols(columns: any) -> string {
  let n = isList(columns) ? columns.length : 0
  if n == 0 { return 'auto' }
  return 'repeat(' + n + ', max-content)'
}

// What Send checks, on click (Send is never disabled to validate; only when
// nobody at all can receive it). Each field's problem, or '' for none, and
// `first`, the first problem, for the line beside the buttons.
fn sedCheck(toIds: any, ccIds: any, subject: any, message: any, subjectMax: number, messageMax: number) -> map {
  let n = (isList(toIds) ? toIds.length : 0) + (isList(ccIds) ? ccIds.length : 0)
  let s = sedStr(subject) |> trim()
  let m = sedStr(message) |> trim()
  let to = n == 0 ? t('Pick at least one person to send to.') : ''
  let subj = s == '' ? t('Enter a subject.') : (length(s) > subjectMax ? t("Keep the subject under {subjectMax} characters.") : '')
  let msg = m == '' ? t('Enter a message.') : (length(m) > messageMax ? t("Keep the message under {messageMax} characters.") : '')
  let first = to != '' ? to : (subj != '' ? subj : msg)
  return { to: to, subject: subj, message: msg, first: first }
}

component SendEmailDialog(
  open: boolean = false,
  heading: text = '',
  content: map = null,
  // Read-only lines around the message ('' / [] for none).
  greeting: text = '',
  links: list = [],
  // A line under the message ('' none).
  note: text = '',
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
  // The server's limits, checked here first.
  subjectMax: number = 200,
  messageMax: number = 5000,
  width: string = '560px'
) {
  @state {
    toIds: []
    ccIds: []
    subject: ''
    message: ''
    filled: false
    touched: false
    showErrors: false
    // True for one tick after a refused Escape / backdrop click (modalClosed).
    bouncing: false
  }

  @watch {
    open!: { if open { resetForm() } }
    content: { if open && content != null && !touched { fillFrom(content) } }
  }

  @computed {
    hasContent: content != null
    loading: !hasContent && loadError == ''
    phase: result != null ? 'sent' : (hasContent ? 'compose' : '')
    offeredTo: hasContent && isList(content.to) ? content.to : []
    offeredCc: hasContent && isList(content.cc) ? content.cc : []
    skipped: hasContent && isList(content.skipped) ? content.skipped : []
    // A Cc pick is the way past a skip: that person leaves "Not sent".
    skippedLeft: sedSkippedLeft(skipped, ccIds)
    hasSkipped: skippedLeft.length > 0
    details: hasContent && content.details != null ? content.details : null
    facts: details != null && isList(details.facts) ? details.facts : []
    hasFacts: facts.length > 0
    tableHead: details != null ? sedTableHead(details.columns, details.rows) : []
    tableCells: details != null ? sedTableCells(details.columns, details.rows) : []
    tableCols: details != null ? sedTableCols(details.columns) : 'auto'
    hasTable: tableCells.length > 0
    hasDetails: hasFacts || hasTable
    // To can take back anyone removed from it, so both lists are on offer.
    everyone: offeredTo + offeredCc
    toPeople: sedPick(everyone, toIds)
    ccPeople: sedPick(everyone, ccIds)
    ccChoices: sedCcOptions(everyone, toIds, ccIds)
    hasCcChoices: ccChoices.length > 0
    showCcRow: hasCcChoices || ccIds.length > 0
    // Nobody at all can get it: say so, and Send does nothing.
    nobody: hasContent && everyone.length == 0
    ccOnly: hasContent && !nobody && offeredTo.length == 0 && ccIds.length == 0
    canSend: !nobody && !sending
    // The way out when nobody can get it is the side action: drawn as a button.
    sideVariant: nobody ? 'secondary' : 'ghost'
    check: sedCheck(toIds, ccIds, subject, message, subjectMax, messageMax)
    toErr: showErrors ? check.to : ''
    toBorder: toErr != '' ? ('1px solid ' + semantic.destructive) : borders.strong
    subjectErr: showErrors ? check.subject : ''
    messageErr: showErrors ? check.message : ''
    hasGreeting: greeting != ''
    hasLinks: isList(links) && links.length > 0
    hasNote: note != ''
    hasSide: sideLabel != ''
    sentList: result != null && isList(result.sent) ? result.sent : []
    notSentList: result != null && isList(result.notSent) ? result.notSent : []
    resultTitle: result != null && result.title != null ? result.title : ''
    hasSent: sentList.length > 0
    hasNotSent: notSentList.length > 0
    dialogLabel: heading != '' ? heading : t('Send email')
    // Modal hides itself on Escape or a backdrop click, then emits close; a
    // refused one is shown again by a closed -> open edge one tick later.
    modalOpen: open && !bouncing
  }

  @actions {
    resetForm() {
      toIds = []
      ccIds = []
      subject = ''
      message = ''
      filled = false
      touched = false
      showErrors = false
      if content != null { fillFrom(content) }
    }
    fillFrom(c) {
      toIds = sedIds(c.to)
      ccIds = []
      subject = c.subject ?? ''
      message = c.message ?? ''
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
    side() { emit("side") }
    send() {
      if !canSend { return }
      if check.first != '' {
        // Off first, so the same refusal twice is said twice (Vector #987).
        showErrors = false
        showErrors = true
        return
      }
      emit("send", { to: toIds, cc: ccIds, subject: subject |> trim(), message: message |> trim() })
    }
  }

  // Not built until first opened (a `visibility:`-gated component mounts
  // lazily); Modal's immediate open watch opens one born open.
  block {
    visibility: open

    Modal(open: modalOpen, chrome: false, width: width, ariaLabel: dialogLabel) {
      on close: modalClosed()

      block {
        padding: '14px 12px 12px 20px'
        border-bottom: borders.default
        layout: horizontal, gap: 10px, align: center
        block {
          grow: true
          text(heading) { color: semantic.text-primary, style: type.heading-sm, letter-spacing: '-0.01em' }
        }
        Button(label: 'Close', iconOnly: 'x', variant: 'ghost', size: 'sm', disabled: sending) { on click: close() }
      }

      block {
        padding: '16px 20px'
        layout: vertical, gap: 12px
        data-testid: 'send-email-dialog'

        block {
          visibility: loading
          text('Loading…') { color: semantic.text-tertiary, style: type.body-sm }
        }
        // The host empties loadError as each load starts, so a repeat is spoken.
        ErrorBox(message: loadError, name: 'load', compact: true)

        match phase {
          'compose' -> {
            block {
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

              // To: everyone offered, each removable.
              block {
                layout: horizontal, gap: 10px, align: start
                block {
                  width: 56px
                  padding: '5px 0 0 0'
                  text('To') { color: semantic.text-secondary, style: type.label-sm }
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
                      RemovableChip(label: sedPersonLabel(p), value: p.id, shape: 'pill', tone: 'neutral', removeLabel: "Remove {p.name}", disabled: sending) {
                        on remove(v): removeTo(v)
                      }
                    }
                    block {
                      visibility: toPeople.length == 0
                      padding: '2px 4px'
                      text('Nobody') { color: semantic.text-tertiary, style: type.body-sm }
                    }
                  }
                  ErrorLine(message: toErr, name: 'to', size: 'caption')
                }
              }

              // Cc: picked from the people offered, never typed.
              block {
                visibility: showCcRow
                layout: horizontal, gap: 10px, align: start
                block {
                  width: 56px
                  padding: '9px 0 0 0'
                  text('Cc') { color: semantic.text-secondary, style: type.label-sm }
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
                      RemovableChip(label: sedPersonLabel(p), value: p.id, shape: 'pill', tone: 'neutral', removeLabel: "Remove {p.name}", disabled: sending) {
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
                }
              }

              // Who will not get it, and why: the host's words per person.
              block {
                visibility: hasSkipped
                layout: horizontal, gap: 10px, align: start
                data-testid: 'send-email-skipped'
                block {
                  width: 56px
                  text('Not sent') { color: semantic.text-secondary, style: type.label-sm }
                }
                block {
                  grow: true
                  min-width: 0px
                  layout: vertical, gap: 2px
                  each skippedLeft as p (p.id) {
                    block {
                      layout: horizontal, gap: 6px, wrap
                      text(sedPersonLabel(p)) { color: semantic.text-primary, style: type.label-sm }
                      text(p.why) { color: semantic.text-tertiary, style: type.label-sm }
                    }
                  }
                }
              }

              block {
                layout: horizontal, gap: 10px, align: start
                block {
                  width: 56px
                  padding: '9px 0 0 0'
                  text('Subject') { color: semantic.text-secondary, style: type.label-sm }
                }
                block {
                  grow: true
                  min-width: 0px
                  FormField(ariaLabel: 'Subject', value: subject, field: 'subject', error: subjectErr != '', errorMessage: subjectErr) {
                    on input(v): setSubject(v)
                    on submit: send()
                  }
                }
              }

              block {
                layout: horizontal, gap: 10px, align: start
                block {
                  width: 56px
                  padding: '9px 0 0 0'
                  text('Message') { color: semantic.text-secondary, style: type.label-sm }
                }
                block {
                  grow: true
                  min-width: 0px
                  layout: vertical, gap: 6px
                  block {
                    visibility: hasGreeting
                    text(greeting) { color: semantic.text-tertiary, style: type.body-sm }
                  }
                  FormField(ariaLabel: 'Message', inputType: 'textarea', value: message, field: 'message', error: messageErr != '', errorMessage: messageErr) {
                    on input(v): setMessage(v)
                  }
                  // What every copy says about its subject, read-only.
                  block {
                    visibility: hasDetails
                    layout: vertical, gap: 8px
                    padding: 10px 12px
                    border: borders.default
                    border-radius: 8px
                    // surface-raised, not Vector's surface-sunken: not a platform token.
                    background: semantic.surface-raised
                    data-testid: 'send-email-details'
                    block {
                      visibility: hasFacts
                      layout: grid, columns: 'max-content minmax(0, 1fr)', gap: '2px 12px'
                      each facts as fa (fa.label) {
                        text(fa.label) { color: semantic.text-tertiary, style: type.label-sm }
                        text(fa.value) { color: semantic.text-primary, style: type.label-sm }
                      }
                    }
                    // The table scrolls sideways on a phone rather than crushing its columns.
                    block {
                      visibility: hasTable
                      overflow: 'auto'
                      block {
                        layout: grid, columns: tableCols, gap: '2px 14px'
                        each tableHead as c (c.key) {
                          text(c.text) { color: semantic.text-tertiary, style: type.label-sm, white-space: 'nowrap' }
                        }
                        each tableCells as c (c.key) {
                          text(c.text) { color: semantic.text-primary, style: type.label-sm, white-space: 'nowrap' }
                        }
                      }
                    }
                  }
                  block {
                    visibility: hasLinks
                    layout: vertical, gap: 2px
                    data-testid: 'send-email-links'
                    each links as l {
                      block {
                        layout: horizontal, gap: 6px, align: center
                        Icon(name: 'link', size: 12, color: semantic.text-tertiary)
                        text(l) { color: semantic.interactive-text, style: type.label-sm }
                      }
                    }
                  }
                  block {
                    visibility: hasNote
                    text(note) { color: semantic.text-tertiary, style: type.label-sm }
                  }
                }
              }

              // The host empties sendError as each send starts, so a repeat is spoken.
              ErrorBox(message: sendError, name: 'send-email-error', compact: true)
            }
          }
          'sent' -> {
            block {
              layout: vertical, gap: 12px
              data-testid: 'send-email-result'
              text(resultTitle) { color: semantic.text-primary, style: type.body-sm-strong }
              block {
                visibility: hasSent
                layout: vertical, gap: 4px
                text('Emailed') { color: semantic.text-secondary, style: type.label-sm }
                each sentList as p (p.id) {
                  text(sedPersonLabel(p)) { color: semantic.text-primary, style: type.body-sm }
                }
              }
              block {
                visibility: hasNotSent
                layout: vertical, gap: 4px
                text('Not emailed') { color: semantic.text-secondary, style: type.label-sm }
                each notSentList as p (p.id) {
                  block {
                    layout: horizontal, gap: 6px, wrap
                    text(sedPersonLabel(p)) { color: semantic.text-primary, style: type.body-sm }
                    text(p.why) { color: semantic.text-tertiary, style: type.label-sm }
                  }
                }
              }
            }
          }
          _ -> {}
        }
      }

      // The footer: the last row, a rule above it, wrapping on a narrow screen.
      block {
        padding: '12px 20px'
        border-top: borders.default
        layout: horizontal, gap: 8px, align: center, wrap
        block {
          visibility: hasSide && phase == 'compose'
          Button(label: sideLabel, variant: sideVariant, iconLeft: sideIcon, disabled: sending) { on click: side() }
        }
        block { grow: true }
        block {
          visibility: phase != 'sent'
          Button(label: 'Cancel', variant: 'secondary', disabled: sending) { on click: close() }
        }
        block {
          visibility: phase == 'compose'
          Button(label: sendLabel, variant: 'primary', iconLeft: 'mail', disabled: nobody, loading: sending, loadingLabel: 'Sending…') { // lint-ok: disabled-not-validation — nobody is offered at all, so no edit can make it sendable; nobodyText says why
            on click: send()
          }
        }
        block {
          visibility: phase == 'sent'
          Button(label: 'Done', variant: 'primary') { on click: close() }
        }
      }
    }
  }
}
