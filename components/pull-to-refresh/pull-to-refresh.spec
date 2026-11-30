// PullToRefresh — drag the content down past `threshold` to emit `refresh`.
//
// The content follows the pull (half the finger's travel, capped at
// `threshold`) and opens a gap above itself; the ring sits in that gap. While
// `loading` the content is held 60px down under a spinning ring, and it
// slides back to the top when `loading` goes false (spec#203).
component PullToRefresh(
  loading: boolean = false,
  threshold: number = 80
) {
  @state {
    pullDistance: 0
    pulling: false
  }

  @computed {
    indicatorOpacity: match pullDistance > 20 {
      true -> match pullDistance / threshold > 1 {
        true -> 1,
        _ -> pullDistance / threshold
      },
      _ -> 0
    }
    // How far the content sits below the top: the pull, capped, or the
    // indicator's height while loading.
    contentOffset: loading ? 60 : (pullDistance > threshold ? threshold : pullDistance)
    contentTransform: "translateY({contentOffset}px)"
    // While the finger is down the content tracks it exactly; afterwards it
    // eases to where it belongs.
    settleTransition: pulling ? "none" : "transform 200ms ease, height 200ms ease"
    // Turns with the pull, so the ring reads as a ring before it spins.
    ringTurn: "rotate({pullDistance * 3}deg)"
    ringTopBorder: "2px solid " + semantic.accent
  }

  @actions {
    handleDrag(delta) {
      match delta.y > 0 {
        true -> startPull(delta)
        _ -> stopPull()
      }
    }
    startPull(delta) {
      pulling = true
      pullDistance = delta.y * 0.5
    }
    stopPull() {
      pullDistance = 0
    }
    handleDragEnd(delta) {
      if pullDistance >= threshold {
        emit("refresh")
      }
      pullDistance = 0
      pulling = false
    }
  }

  block {
    position: "relative"
    overflow: "hidden"
    scroll-boundary: "contain"

    // Pull indicator: fills the gap the content opened, ring centered in it.
    block {
      visibility: pulling == true || loading == true
      position: "absolute"
      top: 0px
      left: 0px
      right: 0px
      height: "{contentOffset}px"
      overflow: "hidden"
      layout: horizontal, align: center, justify: center
      opacity: loading ? 1 : indicatorOpacity
      transition: settleTransition
      z-index: 1

      block {
        width: 24px
        height: 24px
        border-radius: 12px
        // One contrasting side, so the turn shows.
        border: "2px solid rgba(0,0,0,0.1)"
        border-top: ringTopBorder
        transform: loading ? "none" : ringTurn
        animation: loading ? "spin" : "none"
      }
    }

    // Content
    block {
      transform: contentTransform
      transition: settleTransition
      on drag(delta): handleDrag(delta)
      on drag-end(delta): handleDragEnd(delta)
      @children
    }
  }
}
