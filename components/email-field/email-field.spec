// EmailField — the one input for an email address, and the fns a form uses
// on an address.
//
// An address pasted with spaces around it is stored with them, and nothing
// sends to it. EmailField is the half the person filling in the form sees. It
//   - trims what a paste carried when focus leaves the field (or on Enter), and
//     writes the trimmed text BACK through `input`, so the page saves what is
//     on screen;
//   - raises the email keyboard on a phone (`type: 'email'`);
//   - says "Enter a full email address, like name@example.com." when what is
//     left is not shaped like one. Never while typing, since half an address is
//     not a mistake yet, and it clears on the next keystroke.
//
// Blank is never this field's error. Whether the address is required is the
// page's call, made the way every other field makes it: `error` +
// `errorMessage`, or `validation` + `field` + `showErrors` exactly as on
// FormField. The page's error wins the caption when both apply. The page's Save
// should still run `emailFieldError()` (below) in its own validation, or
// `emailEditError(next, stored)` on an edit form, which covers a Save clicked
// or an Enter pressed without the field ever losing focus:
//
//   @import { emailFieldError } from "@spec/components/email-field"
//
// EmailField itself needs no @import; like every registry component it
// resolves by name.
//
// Built on FormField's `control` slot rather than beside it, so the label, its
// type scale and `data-field` (FormErrorSummary's jump target) stay FormField's,
// and a FormField email call site converts by renaming the component. The
// caption is TextInput's own line, which a screen reader hears (see below).
// FormField itself cannot do this: it has no blur event to trim on.
//
// Emits the same events as FormField: input(text) on every keystroke and on
// the blur trim, submit on Enter. Plus commit(text) once focus leaves, carrying
// the trimmed address, for a page that saves on blur.

// ── The fns ──────────────────────────────────────────────────────────────────
//
// A form's whole job with an address: trim what a paste carried, and say when
// it is not shaped like one. Exported, so a page's Save check, a list of
// addresses and EmailField all say the same thing in the same words.

// Does this look like an email address a form should accept?
//
// `^[^\s@]+@[^\s@.]+(\.[^\s@.]+)+$`: something, an @, and a domain with at
// least one dot and no empty label. Deliberately permissive: it is a typo
// catcher for click-time feedback, not an RFC 5322 parser, and the authority on
// whether an address exists is the mail server. No label may be empty, so a
// trailing or doubled dot ("someone@school.edu.") is refused here; a server
// that stored such rows before should check an EDIT with emailEditError
// (below), which never faults an address the person left alone.
//
// Empty is NOT valid here: callers decide whether blank is allowed, because
// "left blank" and "typed wrong" are different things a form usually wants to
// word differently.
fn isValidEmail(s: any) -> boolean {
  let t = emailTrim(s)
  if t == '' { return false }
  return regexTest(t, '^[^\s@]+@[^\s@.]+(\.[^\s@.]+)+$')
}

// An address as the person meant it: what a paste carries around it removed
// (spaces, tabs, newlines, the no-break space a web page or Word hands over, and
// the zero-width characters and BOM that ride along invisibly), '' for blank.
// Interior characters and case are left alone.
//
// A server that trims stored addresses should trim this same set, so what the
// field shows and what is stored agree. EmailField writes it back on blur, so
// what the person sees is what gets saved.
fn emailTrim(s: any) -> string {
  if typeOf(s) != 'string' { return '' }
  return regexReplace(s, '^[\s ​‌‍⁠﻿]+|[\s ​‌‍⁠﻿]+$', '')
}

// The message EmailField shows for an address that is not shaped like one,
// '' when it is fine. Blank is fine: whether the field is required is the
// page's decision, and "left blank" and "typed wrong" deserve different words.
fn emailFieldError(s: any) -> string {
  let v = emailTrim(s)
  if v == '' { return '' }
  if isValidEmail(v) { return '' }
  return t('Enter a full email address, like name@example.com.')
}

// The sentence for one address in a LIST that is not shaped like one, quoting
// what was typed. A chips field of addresses says it, and so does a page that
// checks what is still typed in one: both say it through this one fn, so a
// translation can never word them apart.
fn emailNotAnAddress(v: any) -> string {
  return t("“{v}” isn't a valid email address.")
}

// emailFieldError for an EDIT: an address the person did not change is never
// an error, whatever it looks like. The shape rule may be stricter than what a
// server has always stored (a trailing dot), so real rows can fail it, and a
// save gate on those would refuse to save someone's new phone number because
// of an address nobody touched.
fn emailEditError(next: any, stored: any) -> string {
  if emailTrim(next) == emailTrim(stored) { return '' }
  return emailFieldError(next)
}

// ── The field ────────────────────────────────────────────────────────────────
component EmailField(
  value:        string  = '',
  label:        text    = '',
  ariaLabel:    text    = '',
  placeholder:  text    = 'name@example.com',
  error:        boolean = false,
  errorMessage: text    = '',
  validation:   map     = null,
  field:        string  = '',
  showErrors:   boolean = false,
  disabled:     boolean = false,
  readonly:     boolean = false,
  size:         string  = 'md',
  // TextInput's `tone` ('default' | 'warning' | 'danger' | 'highlight').
  tone:         string  = 'default',
  // FormField's own label knobs, forwarded with FormField's defaults so a
  // FormField call site that restyled its label converts by rename alone:
  // secondary, no tracking and a 4px gap.
  labelTone:      string = 'secondary',
  // A type level for the label (`type.label-sm-strong`), FormField's
  // `labelLevel`: the theme owns the weight, so there is no number.
  // '' is FormField's own label.
  labelLevel:     string = '',
  labelSpacing:   string = 'normal',
  labelStyle:     string = '',
  labelTransform: string = 'none',
  fieldGap:       string = '4px'
) {
  @state {
    // Set when focus leaves on something that is not an address, cleared by the
    // next keystroke. Not derived from `value`, because the message must not
    // appear while the person is still typing.
    shapeBad: false
  }

  @computed {
    derives:      validation != null && field != ''
    hostFailing:  derives ? (showErrors && validation.errors != null && validation.errors[field] != null) : error
    hostMsg:      derives ? (hostFailing ? validation.errors[field] : '') : errorMessage
    // The flag says focus left on a bad address; the value has to STILL be
    // one for it to show. Without the second half, a page that resets or
    // refills the value (Cancel, a reopened dialog) kept the field red.
    shapeShows:   shapeBad && emailFieldError(value) != ''
    showErr:      hostFailing || shapeShows
    shownMsg:     hostFailing ? hostMsg : (shapeShows ? emailFieldError(value) : '')
    effAriaLabel: ariaLabel != '' ? ariaLabel : (label != '' ? label : t('Email'))
  }

  // The page turning its error off takes this field's own shape message with
  // it. A page says the same problem twice by turning its error off and on in
  // one action, and the line is heard only when its words change; with the
  // shape message standing in, the SAME words, nothing changed at all.
  @watch {
    error: {
      if error != true { shapeBad = false }
    }
    showErrors: {
      if showErrors != true { shapeBad = false }
    }
  }

  @actions {
    handleType(v) {
      shapeBad = false
      emit("input", v)
    }
    handleCommit() {
      if disabled || readonly { return }
      let trimmed = emailTrim(value)
      if trimmed != value { emit("input", trimmed) }
      // Off first, so leaving the field on the same bad address twice says it
      // twice: TextInput sees the empty moment even within this one action.
      shapeBad = false
      shapeBad = emailFieldError(trimmed) != ''
      emit("commit", trimmed)
    }
    handleKey(e) {
      if e.key == 'Enter' {
        handleCommit()
        emit("submit")
      }
    }
  }

  // The message goes to TextInput's own line, not FormField's. A slotted
  // FormField draws its caption as plain text, so a screen reader never heard
  // this field's error at all; TextInput's line is the live region and the
  // box's description, in the same caption type and color.
  FormField(label: label, field: field, error: showErr,
            labelTone: labelTone, labelLevel: labelLevel, labelSpacing: labelSpacing,
            labelStyle: labelStyle, labelTransform: labelTransform, fieldGap: fieldGap) {
    slot("control") {
      TextInput(
        value: value,
        type: 'email',
        placeholder: placeholder,
        ariaLabel: effAriaLabel,
        error: showErr,
        errorMessage: shownMsg,
        tone: tone,
        disabled: disabled,
        readonly: readonly,
        size: size
      ) {
        on change(v): handleType(v)
        on blur: handleCommit()
        on keydown(e): handleKey(e)
      }
    }
  }
}
