// The time a TimePicker `value` names, as { ok, h, m } with h 0-23 (spec#203).
// "HH:MM" is 24-hour; "hh:MM AM" / "hh:MM PM" is 12-hour, which is what `change`
// emits in format "12". So a suffix-free value is always 24-hour: "15:00" is
// 3 PM in either format. Anything else, the empty string included, is ok false.
fn _tpParse(raw: string) -> map {
  let s = toUpperCase(trim(raw ?? ''))
  let twelve = regexMatch(s, '^(\d{1,2}):(\d{2}) ?(AM|PM)$')
  if twelve != null {
    let h12 = parseInt(twelve[1], 10)
    let m12 = parseInt(twelve[2], 10)
    if h12 < 1 || h12 > 12 || m12 > 59 { return { ok: false, h: 12, m: 0 } }
    return { ok: true, h: (h12 % 12) + (twelve[3] == 'PM' ? 12 : 0), m: m12 }
  }
  let plain = regexMatch(s, '^(\d{1,2}):(\d{2})$')
  if plain != null {
    let h24 = parseInt(plain[1], 10)
    let m24 = parseInt(plain[2], 10)
    if h24 > 23 || m24 > 59 { return { ok: false, h: 12, m: 0 } }
    return { ok: true, h: h24, m: m24 }
  }
  return { ok: false, h: 12, m: 0 }
}

component TimePicker(value: string = "", format: string = "24", minuteStep: number = 1, label: text = "", disabled: boolean = false) {
  // `hours` is 0-23 in format "24", and 0-11 beside `ampm` in format "12".
  @state {
    hours: 12
    minutes: 0
    ampm: "AM"
  }

  @computed {
    displayHours: format == "12" ? (hours % 12 == 0 ? 12 : hours % 12) : hours
    formattedH: displayHours < 10 ? "0{displayHours}" : "{displayHours}"
    formattedM: minutes < 10 ? "0{minutes}" : "{minutes}"
    timeString: format == "12" ? "{formattedH}:{formattedM} {ampm}" : "{formattedH}:{formattedM}"
  }

  @watch {
    // At mount and on every change. A parent writing back the string `change`
    // emitted parses to the time already shown, so nothing moves and nothing
    // is emitted again.
    value!: { seedFromValue() }
    // A value that parses names the time whatever the format; otherwise keep
    // the time on screen and move it to the other clock.
    format: {
      if _tpParse(value).ok {
        seedFromValue()
      } else {
        convertFormat()
      }
    }
  }

  @actions {
    // Empty or invalid keeps 12:00 (12:00 AM in format "12").
    seedFromValue() {
      let p = _tpParse(value)
      if p.ok {
        minutes = p.m
        if format == "12" {
          hours = p.h % 12
          ampm = p.h >= 12 ? "PM" : "AM"
        } else {
          hours = p.h
        }
      } else {
        minutes = 0
        hours = format == "12" ? 0 : 12
        ampm = "AM"
      }
    }
    // The same time on the other clock.
    convertFormat() {
      if format == "12" {
        if hours > 11 {
          ampm = "PM"
          hours = hours - 12
        } else {
          ampm = "AM"
        }
      } else {
        hours = ampm == "PM" ? (hours % 12) + 12 : hours % 12
      }
    }
    incHour() {
      hours = format == "24" ? ((hours + 1) % 24) : ((hours + 1) % 12)
      emit("change", timeString)
    }
    decHour() {
      hours = format == "24" ? ((hours + 23) % 24) : ((hours + 11) % 12)
      emit("change", timeString)
    }
    incMinute() {
      minutes = (minutes + minuteStep) % 60
      emit("change", timeString)
    }
    decMinute() {
      minutes = (minutes - minuteStep + 60) % 60
      emit("change", timeString)
    }
    toggleAmPm() {
      ampm = ampm == "AM" ? "PM" : "AM"
      emit("change", timeString)
    }
  }

  block {
    layout: vertical, gap: spacing.2
    role: "group"
    aria-label: "Time picker"

    // Label
    block {
      visibility: label != ""
      text(label) { style: type.label-sm-strong, color: semantic.text-secondary }
    }

    block {
      layout: horizontal, gap: spacing.2, align: center

      // Hours column
      block {
        layout: vertical, align: center, gap: spacing.1
        text("Hr") { style: type.caption, color: semantic.text-tertiary }
        block {
          layout: horizontal, gap: spacing.1, align: center
          block {
            padding: spacing.1
            border-radius: radius.sm
            cursor: disabled ? "default" : "pointer"
            opacity: disabled ? 0.4 : 1
            on hover { background: disabled ? "transparent" : semantic.surface-raised }
            on click: { if disabled == false { decHour() } }
            text("\u25BC") { style: type.caption, color: semantic.text-secondary }
          }
          block {
            padding: spacing.2
            min-width: 40px
            background: semantic.surface-raised
            border: borders.default
            border-radius: radius.md
            layout: horizontal, align: center, justify: center
            text(formattedH) { style: type.body-md, color: semantic.text-primary }
          }
          block {
            padding: spacing.1
            border-radius: radius.sm
            cursor: disabled ? "default" : "pointer"
            opacity: disabled ? 0.4 : 1
            on hover { background: disabled ? "transparent" : semantic.surface-raised }
            on click: { if disabled == false { incHour() } }
            text("\u25B2") { style: type.caption, color: semantic.text-secondary }
          }
        }
      }

      text(":") { style: type.heading-sm, color: semantic.text-primary }

      // Minutes column
      block {
        layout: vertical, align: center, gap: spacing.1
        text("Min") { style: type.caption, color: semantic.text-tertiary }
        block {
          layout: horizontal, gap: spacing.1, align: center
          block {
            padding: spacing.1
            border-radius: radius.sm
            cursor: disabled ? "default" : "pointer"
            opacity: disabled ? 0.4 : 1
            on hover { background: disabled ? "transparent" : semantic.surface-raised }
            on click: { if disabled == false { decMinute() } }
            text("\u25BC") { style: type.caption, color: semantic.text-secondary }
          }
          block {
            padding: spacing.2
            min-width: 40px
            background: semantic.surface-raised
            border: borders.default
            border-radius: radius.md
            layout: horizontal, align: center, justify: center
            text(formattedM) { style: type.body-md, color: semantic.text-primary }
          }
          block {
            padding: spacing.1
            border-radius: radius.sm
            cursor: disabled ? "default" : "pointer"
            opacity: disabled ? 0.4 : 1
            on hover { background: disabled ? "transparent" : semantic.surface-raised }
            on click: { if disabled == false { incMinute() } }
            text("\u25B2") { style: type.caption, color: semantic.text-secondary }
          }
        }
      }

      // AM/PM toggle column
      block {
        visibility: format == "12"
        layout: vertical, align: center, gap: spacing.1

        // Spacer label to align with Hr/Min labels
        text(" ") { style: type.caption, color: "transparent" }

        block {
          padding: spacing.2
          min-width: 48px
          min-height: 36px
          background: semantic.surface-raised
          border: borders.default
          border-radius: radius.md
          cursor: disabled ? "default" : "pointer"
          opacity: disabled ? 0.4 : 1
          layout: horizontal, align: center, justify: center
          on hover { background: disabled ? semantic.surface-raised : semantic.interactive }
          on click: { if disabled == false { toggleAmPm() } }
          text(ampm == "AM" ? calendarMeridiem('am') : calendarMeridiem('pm')) { style: type.label-sm, color: semantic.text-primary }
        }
      }
    }
  }
}
