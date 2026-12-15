@extern { countdownBeep, countdownArm } from "@spec/components/countdown-wire.js"

// CountdownTimer — one running timer: what it is for, the time left counting
// down every second, and its Stop (bwoody77/menu#17, a recipe step's timer).
//
// The caller owns the timer and keeps it by when it ENDS (`endsAt`, epoch
// ms), so a reload or a remount finds the right time left; this component
// only draws it, ticks, and rings. Its four states:
//
//   running   the time left ("14:07", "1:44:59"), a bar of the share left,
//             and Stop (emits `stop`)
//   up        amber, "Time's up", an alarm that repeats until Stop alarm
//             (emits `dismiss`), and "+1 min" when `moreSeconds` is set
//             (emits `more`)
//   stopped   `stoppedAt` set by the caller after a stop: "Stopped" and Undo
//             (emits `undo`) for `undoMs`, then `gone`, for the caller to
//             drop it
//
// The clock is Spec, so it runs on every target: a `delay` tick that lands
// just after each whole second of the time left, and `nowMs()`. Only the
// sound is the platform's: countdownBeep (countdown-wire.ts on the web, a
// system sound on iOS), called every other second while the timer is up. The
// tick stops when the component goes (a `delay` is cleared on unmount; on
// iOS on disappear), and with it the alarm. On the web a page may sound only
// after a tap or a key, so mounting arms the sound for the next one.
//
// `dense` puts the time left on the words' line: one row per timer on a phone.

component CountdownTimer(
  // When the timer is up, in epoch ms.
  endsAt: number = 0,
  // The whole time, in ms, for the bar (0: no bar).
  totalMs: number = 0,
  // What it is for, first and in bold ("Cover and simmer on low").
  title: text = '',
  // A second, quieter line ("Step 1 · 18 min").
  detail: text = '',
  // Set by the caller when it was stopped (epoch ms); 0 while it runs.
  stoppedAt: number = 0,
  // How long Undo stays after a stop, in ms.
  undoMs: number = 5000,
  // Seconds a "+N" button adds once it is up; 0 shows no such button.
  moreSeconds: number = 0,
  dense: boolean = false
) {
  @state {
    now: nowMs() @fresh
  }

  @computed {
    stopped: stoppedAt > 0
    left: max(0, endsAt - now)
    isUp: !stopped && now >= endsAt
    phase: stopped ? 'stopped' : (isUp ? 'up' : 'running')
    clock: countdownClock(left)
    share: totalMs > 0 ? min(100, round(left / totalMs * 100)) : 0
    barWidth: "{share}%"
    hasBar: phase == 'running' && totalMs > 0
    ground: isUp ? semantic.warning-bg : semantic.surface
    edge: isUp ? '2px solid var(--color-warning, #d98a00)' : borders.default
    moreMin: floor(moreSeconds / 60)
    moreLabel: moreSeconds % 60 == 0 ? t("+{moreMin} min") : t("+{moreSeconds} sec")
    stopName: t("Stop the {title} timer")
    alarmName: t("Stop the {title} alarm")
    undoName: t("Undo stopping the {title} timer")
    moreName: t("{moreLabel} more for {title}")
    timeWords: phase == 'running' ? clock : (phase == 'up' ? t("Time’s up") : t('Stopped'))
    timeColor: isUp ? semantic.warning-text : (stopped ? semantic.text-secondary : semantic.text-primary)
  }

  @watch {
    endsAt!: { start() }
  }

  @actions {
    start() {
      countdownArm()
      tick()
    }
    tick() {
      now = nowMs()
      if stopped && now - stoppedAt >= undoMs {
        emit('gone')
        return
      }
      if !stopped && now >= endsAt && floor((now - endsAt) / 1000) % 2 == 0 {
        countdownBeep()
      }
      // Just after the next whole second of the time left, so "14:07" turns
      // to "14:06" when a second has truly gone.
      let r = ((endsAt - now) % 1000 + 1000) % 1000
      delay("countdownTick", r + 5) { tick() }
    }
  }

  // No width: it fills what it is given, its padding inside that.
  block {
    layout: vertical, gap: 6px
    background: ground
    border: edge
    border-radius: 12px
    padding: 8px 10px 10px 12px

    block {
      layout: horizontal, gap: 10px, align: center
      width: 100%

      match dense {
        true -> {
          block {
            grow: true
            layout: horizontal, gap: 8px, align: center
            CountdownTimerWords(title: title, detail: detail, isUp: isUp)
            text(timeWords) { style: type.heading-sm, color: timeColor, font-variant-numeric: 'tabular-nums', white-space: 'nowrap' }
          }
        }
        _ -> {
          block {
            grow: true
            layout: vertical, gap: 2px
            CountdownTimerWords(title: title, detail: detail, isUp: isUp)
            text(timeWords) { style: type.heading-md, color: timeColor, font-variant-numeric: 'tabular-nums' }
          }
        }
      }

      block {
        visibility: phase == 'running'
        Button(label: t('Stop'), variant: 'secondary', iconLeft: 'x', ariaLabel: stopName, touch: true) { on click: emit('stop') }
      }
      block {
        visibility: phase == 'stopped'
        Button(label: t('Undo'), variant: 'secondary', iconLeft: 'rotate-ccw', ariaLabel: undoName, touch: true) { on click: emit('undo') }
      }
    }

    // Up: its buttons get a row of their own, so the words keep their width.
    block {
      visibility: isUp
      layout: horizontal, gap: 8px, align: center, justify: end
      block {
        visibility: moreSeconds > 0
        Button(label: moreLabel, variant: 'secondary', ariaLabel: moreName, touch: true) { on click: emit('more') }
      }
      Button(label: t('Stop alarm'), ariaLabel: alarmName, touch: true) { on click: emit('dismiss') }
    }

    block {
      visibility: hasBar
      height: 4px
      border-radius: 2px
      background: semantic.border
      overflow: hidden
      block {
        height: 100%
        width: barWidth
        background: semantic.interactive
      }
    }
  }
}

// What the timer is for, and its quieter second line; a bell once it is up.
component CountdownTimerWords(title: text = '', detail: text = '', isUp: boolean = false) {
  @computed {
    titleColor: isUp ? semantic.warning-text : semantic.text-primary
  }

  block {
    grow: true
    layout: vertical, gap: 0px
    block {
      layout: horizontal, gap: 6px, align: center
      block {
        visibility: isUp
        Icon(name: 'bell', size: icon.sm, color: semantic.warning-text)
      }
      text(title) { style: type.body-sm-strong, color: titleColor }
    }
    text(detail) { style: type.caption, color: semantic.text-secondary }
  }
}

// The time left: "0:42", "14:07", "1:44:59". Whole seconds, rounded up, so a
// timer shows its full "18:00" when it starts and "0:00" only when it is up.
fn countdownClock(ms: number) -> string {
  let s = ceil(max(0, ms) / 1000)
  let h = floor(s / 3600)
  let m = floor((s % 3600) / 60)
  let sec = s % 60
  let ss = toString(sec) |> padStart(2, '0')
  if h > 0 {
    let mm = toString(m) |> padStart(2, '0')
    return "{h}:{mm}:{ss}" // i18n-ignore: a clock
  }
  return "{m}:{ss}" // i18n-ignore: a clock
}
