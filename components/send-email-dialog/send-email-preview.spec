@extern { canFrameHtml } from "@spec/components/html-frame.js"

// Part of the send-email-dialog package: send-email-dialog.toml lists it
// under [source] parts (avento-apps#308). It holds the Preview tab.
// A registry file imports no sibling, so the compiler brings this one in
// by name (SendEmailPreview) through SPEC_COMPONENT_SOURCES.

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
