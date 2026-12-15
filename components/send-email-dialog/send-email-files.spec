// Part of the send-email-dialog package: send-email-dialog.toml lists it
// under [source] parts (avento-apps#308). It holds the email's files.
// A registry file imports no sibling, so the compiler brings this one in
// by name (SendEmailFiles) through SPEC_COMPONENT_SOURCES.

// The email's files: a chip each with its name, size (not on a phone), Open and Remove, then
// Attach a file. Locked, the chips have no Remove and there is no Attach.
// Emits open(i) · remove(i) · attach. `error` is the files' problem, under
// them, and `data-field` (`field`) lets a Send check mark and focus them.
// The Preview tab draws them too (spec#548): locked, with no "Attached"
// label (`label: false`), its own `testId` and no `field`, so Send's check
// still finds the Edit tab's.
// `wrapName` lets a long name wrap onto a second line instead of being cut
// short, for a narrow column where the name is what the reader checks (the
// Scheduled Emails preview, avento-apps#328). Off, a name keeps one line.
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
  wrapName: boolean = false,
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
    // A match, not `visibility:`: a hidden label stays in the DOM, so the
    // Preview tab (label: false) would carry a second "Attached".
    match label {
      true -> {
        block {
          width: labelWidth
          // Beside a file's box when there is one, else beside the bare link.
          padding: files.length > 0 ? '7px 0 0 0' : '0'
          text('Attached') { color: semantic.text-secondary, style: type.body-sm }
        }
      }
      _ -> {}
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
            // Its own 16px: a flex item shrinks, and a wrapped or cut name beside
            // it squeezed the icon to about 10px wide. Spec has no flex-shrink, so
            // the min-width equal to the width holds it.
            block {
              width: 16px
              min-width: 16px
              layout: horizontal, align: center
              Icon(name: 'file-text', size: 16, color: semantic.text-tertiary)
            }
            // One line: a long name is cut short with an ellipsis, never broken;
            // with wrapName it wraps instead.
            text(sedStr(f.filename)) { color: semantic.text-primary, style: type.body-md, white-space: wrapName ? 'normal' : 'nowrap', text-overflow: wrapName ? 'clip' : 'ellipsis', overflow: wrapName ? 'visible' : 'hidden' }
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
