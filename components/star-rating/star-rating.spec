// StarRating — how many stars a person gives something: one to `max`, picked
// with a tap. For showing an average ("★ 4.6"), write the number as text: five
// partly filled stars say it less exactly.
//
// Each star is a real <button> named by what it means ("4 stars"), so a keyboard
// and a screen reader pick a rating the way a finger does. The one chosen is
// `aria-pressed`, inside a `role="group"` named by `ariaLabel`; the stars before
// it are painted, not announced as picked too.
//
// The stars are drawn (`vector`), not icons, so a full one and an empty one have
// the same outline on the web, iOS and Android.
//
// `value` is the caller's, as SegmentedControl's is: 0 is not rated yet. Tapping
// the chosen star again emits the same value; a caller that wants a tap to clear
// it compares the two.
//
// Emits `change(stars)`, a number from 1 to `max`.
component StarRating(
  value:     number  = 0,
  max:       number  = 5,
  // Names the group: what is being rated ("Your rating").
  ariaLabel: text    = "",
  // The drawn star, in px. The tap target around it is 6px wider on every side,
  // so the default is 44px, a thumb.
  size:      number  = 32,
  // A full star's color. Gold is what a rating is read by, and no theme has a
  // token for it, so it is a prop with a default.
  color:     string  = "#e0a800",
  disabled:  boolean = false
) {
  @computed {
    stars: range(1, max + 1)
  }

  block {
    role: "group"
    aria-label: ariaLabel
    layout: horizontal, gap: 0px

    each stars as n (n) {
      StarRatingStar(n: n, full: n <= value, picked: n == value, size: size, color: color, disabled: disabled) {
        on pick: emit("change", n)
      }
    }
  }
}

// One star. Emits `pick`.
component StarRatingStar(
  n:        number  = 1,
  full:     boolean = false,
  picked:   boolean = false,
  size:     number  = 32,
  color:    string  = "#e0a800",
  disabled: boolean = false
) {
  // Conditional styles are @computed: an inline ternary on a prop is read once.
  @computed {
    name:     plural(n, one: "{n} star", other: "{n} stars")
    side:     "{size}px"
    paint:    full ? color : 'none'
    outline:  full ? color : semantic.text-tertiary
    pointer:  disabled ? 'default' : 'pointer'
    strength: disabled ? 0.5 : 1
  }

  button {
    disabled: disabled
    aria-label: name
    aria-pressed: picked
    aria-disabled: disabled
    padding: 6px
    border: 'none'
    border-radius: 8px
    background: 'transparent'
    cursor: pointer
    opacity: strength
    on click: emit("pick")

    block {
      width: side
      height: side
      aria-hidden: 'true'
      vector(viewBox: "0 0 24 24") {
        polygon(points: "12,2 15.09,8.26 22,9.27 17,14.14 18.18,21.02 12,17.77 5.82,21.02 7,14.14 2,9.27 8.91,8.26",
                fill: paint, stroke: outline, strokeWidth: 1.5, strokeLinejoin: 'round')
      }
    }
  }
}
