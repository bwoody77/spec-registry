// Part of the send-email-dialog package: send-email-dialog.toml lists it
// under [source] parts (avento-apps#308). It holds the sent state with receipts.
// A registry file imports no sibling, so the compiler brings this one in
// by name (SendEmailReceipts, SendEmailReceiptState, SendEmailResendButton) through SPEC_COMPONENT_SOURCES.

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
            // One line, as the mockup draws it: the words, then Resend… 12px
            // after them (a Button's label never shrinks), never under them
            // (avento-apps#333: a wrapping row put it under a bounce). Words
            // too long for what the address leaves wrap inside their own box,
            // Resend… beside their first line.
            block {
              layout: horizontal, gap: 12px, align: baseline
              padding: '8px 0'
              border-bottom: i == last ? 'none' : borders.default
              data-receipt: r.key
              block {
                min-width: 0px
                SendEmailReceiptState(state: r.state)
              }
              SendEmailResendButton(row: r) { on resend(v): emit("resend", v) }
            }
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
