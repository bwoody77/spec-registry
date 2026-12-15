component FAB(
  icon: string = "plus",
  size: string = "md",
  label: text = "",
  // The button's accessible name. Defaults to `label`, then to `icon`, so the
  // button is never nameless; an icon-only FAB should pass one.
  ariaLabel: text = "",
  // Added to the FAB's own bottom inset (24px, 32px from md): lift it clear of
  // a bottom bar (BottomTabBar is z-index 900, over this 800). 0px leaves it
  // where it has always been.
  bottomOffset: string = "0px"
) {
  @computed {
    btnSize: match size {
      "sm" -> "40px",
      "lg" -> "64px",
      _ -> "56px"
    }
    iconSize: match size {
      "sm" -> "18px",
      "lg" -> "28px",
      _ -> "24px"
    }
  }

  block {
    position: "fixed"
    z-index: 800
    bottom: responsive(24px, md: 32px)
    right: 24px
    // A margin, not a sum in `bottom`: `responsive()` takes no bound name, and
    // a fixed box's `bottom` positions its MARGIN edge, so the margin adds to
    // whichever inset the breakpoint picked.
    margin-bottom: bottomOffset
    padding-bottom: env(safe-area-inset-bottom)

    // `button`, not `block`: as a div it was focusable only through the
    // compiler's clickable shim and announced as a nameless group
    // (avento-apps#165). The compiler's button reset clears border, background,
    // colour and font, but not the user agent's padding, so all four sides are
    // set here (as in bottom-tab-bar.spec), keeping the 56px circle.
    button {
      aria-label: ariaLabel != "" ? ariaLabel : label != "" ? label : icon
      width: label != "" ? "auto" : btnSize
      height: btnSize
      min-width: btnSize
      border-radius: label != "" ? "28px" : "50%"
      background: semantic.interactive
      shadow: elevation.raised
      cursor: "pointer"
      layout: horizontal, align: center, justify: center, gap: 8px
      padding-x: label != "" ? spacing.4 : 0px
      padding-top: 0px
      padding-bottom: 0px
      border: "none"
      transition: "transform 150ms ease, box-shadow 150ms ease"
      user-select: "none"

      // Forward the DOM event so consumers can stopPropagation — see Button.
      on click(event): emit("click", event)
      on hover {
        transform: "scale(1.05)"
        shadow: elevation.floating
      }
      on active {
        transform: "scale(0.95)"
      }

      Icon(name: icon, size: iconSize, color: semantic.on-interactive)

      text(label) {
        visibility: label != ""
        color: semantic.on-interactive
        style: type.label-md-strong
      }
    }
  }
}
