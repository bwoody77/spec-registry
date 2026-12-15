// Part of the send-email-dialog package: send-email-dialog.toml lists it
// under [source] parts (avento-apps#308). It holds the host's switches.
// A registry file imports no sibling, so the compiler brings this one in
// by name (SendEmailOptions) through SPEC_COMPONENT_SOURCES.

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
