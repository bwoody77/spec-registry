// Badge — inline status badge
//
// shape — "pill" (default, unchanged) or "square", a small radius instead of a
// full one. Same prop name and the same two-value shape as Button's own
// `shape`, so the two components do not describe the same idea differently.
//
// A squared badge reads as a FIELD VALUE rather than as a status pill, which is
// what a table column of them wants: a grid of full-radius pills turns every
// cell into a button-shaped object and the eye stops being able to tell the one
// that is interactive from the ones that are not. cf's deals grid asked for it
// on its stage column, where the badge sits in a row beside plain-text cells.
//
// The radius comes from `token.badge-square-radius` rather than a literal, for
// the same reason the pill's comes from a token: an app that wants softer or
// sharper corners overrides a token instead of forking the component.
//
// `fontSize` (Vector #4819): the text at a fixed size ('11px'), for an app
// whose type scale is FIXED (Vector's shop phone app: an 11.5px label-sm badge
// sat beside 11px captions). '' (the default) draws type.label-sm as before. A
// size keeps label-sm's weight and line height and replaces only its size. iOS
// lowers Badge natively (ir-to-swift-ui), as `.system(size:, weight: .medium)`.
// Two arms of a `match`, because a `font-size:` bound to '' clears the
// level's size. The arm never changes at a call site, so one arm mounts.
//
// `variant: "success"` draws exactly as "neutral" (spec#440): a fine state is
// plain gray, not green (Vector rule 74), so every page passing "success"
// inherits that with no edit. The value stays accepted. The badge-success-*
// tokens are no longer read here; Alert and Toast keep their severity colors.
component Badge(text: text, variant: string = "neutral", shape: string = "pill", fontSize: string = "") {
  @computed {
    badgeArm: fontSize != "" ? "fixed" : "level"
    badgeColor: match variant {
      "info" -> token.badge-info-color,
      "success" -> token.badge-neutral-color,
      "warning" -> token.badge-warning-color,
      "error" -> token.badge-error-color,
      "neutral" -> token.badge-neutral-color,
      _ -> token.badge-neutral-color
    }
  }
  block {
    inline: true
    layout: horizontal, gap: 4px, align: center
    padding-x: 10
    padding-y: 2
    border-radius: match shape {
      "square" -> token.badge-square-radius,
      _ -> token.badge-radius
    }
    overflow: hidden
    cursor: "default"
    background: match variant {
      "info" -> token.badge-info-bg,
      "success" -> token.badge-neutral-bg,
      "warning" -> token.badge-warning-bg,
      "error" -> token.badge-error-bg,
      "neutral" -> token.badge-neutral-bg,
      _ -> token.badge-neutral-bg
    }
    role: "status"

    match badgeArm {
      "fixed" -> {
        text(text) {
          style: type.label-sm
          font-size: fontSize
          color: badgeColor
        }
      },
      _ -> {
        text(text) {
          style: type.label-sm
          color: badgeColor
        }
      }
    }
  }
}
