// Part of the send-email-dialog package: send-email-dialog.toml lists it
// under [source] parts (avento-apps#308). It holds the typed and locked address lines.
// A registry file imports no sibling, so the compiler brings this one in
// by name (SendEmailAddressLine, SendEmailLockedLine) through SPEC_COMPONENT_SOURCES.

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
