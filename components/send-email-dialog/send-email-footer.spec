// Part of the send-email-dialog package: send-email-dialog.toml lists it
// under [source] parts (avento-apps#308). It holds the footer, on a computer and on a phone.
// A registry file imports no sibling, so the compiler brings this one in
// by name (SendEmailDialogFooter, SendEmailPhoneButtons) through SPEC_COMPONENT_SOURCES.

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
