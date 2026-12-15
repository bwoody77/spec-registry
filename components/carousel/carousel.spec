@extern { genCarouselId, wireCarousel, carouselGoTo } from "@spec/components/carousel-wire.js"

// Carousel — a horizontal strip of slides, one in view at a time.
//
// The track is a native horizontal scroller with mandatory snap, so a swipe or
// a trackpad moves it one slide at a time. carousel-wire.ts owns everything
// that needs the element (spec#203): it scrolls the track for a dot, `next()`,
// `prev()` or autoplay, reads the index back from the scroll position, and
// runs autoplay. Every index it reports comes through `onIndex`, the one place
// `currentIndex` is written, so `slideChange` fires once per real change.
component Carousel(
  items: array = [],
  autoPlay: boolean = false,
  interval: number = 5000,
  showDots: boolean = true
) {
  @state {
    currentIndex: 0
    // Identity in the DOM, so the wire can find this instance. Minted once per
    // mount, as VirtualList mints its list id.
    _cid: genCarouselId()
  }

  @computed {
    // Re-wires when the slide count or the autoplay settings change. Read by
    // nothing; holding the teardown is the point.
    _carouselTeardown: wireCarousel(_cid, { count: items.length, autoPlay: autoPlay, interval: interval }, onIndex)
  }

  @actions {
    onIndex(index) {
      if index != currentIndex {
        currentIndex = index
        emit("slideChange", index)
      }
    }
    goTo(index) {
      carouselGoTo(_cid, index)
    }
    next() {
      goTo(currentIndex >= items.length - 1 ? 0 : currentIndex + 1)
    }
    prev() {
      goTo(currentIndex <= 0 ? items.length - 1 : currentIndex - 1)
    }
  }

  block {
    data-carousel: _cid
    overflow: "hidden"
    user-select: "none"

    // Slides container
    block {
      data-carousel-track: "1"
      layout: horizontal
      width: 100%
      overflow: "auto"
      scrollbar: none
      scroll-snap: "x"
      scroll-boundary: "contain"

      each items as item, index {
        block {
          min-width: 100%
          width: 100%
          snap-align: "center"
          @slot("slide", item)
        }
      }
    }

    // Navigation dots: their own row under the slides, never over a photo
    // (discgolf#140). Hidden, it takes no room.
    block {
      visibility: showDots == true && items.length > 1
      padding-top: 8px
      padding-bottom: 2px
      layout: horizontal, align: center, justify: center, gap: 6px

      each items as item, index {
        block {
          width: match currentIndex == index {
            true -> 20px,
            _ -> 8px
          }
          height: 8px
          border-radius: 4px
          background: match currentIndex == index {
            true -> semantic.interactive,
            _ -> semantic.border-strong
          }
          cursor: "pointer"
          transition: "width 200ms ease, background 200ms ease"
          on click: goTo(index)
        }
      }
    }
  }
}
