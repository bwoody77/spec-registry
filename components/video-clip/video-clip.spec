@extern { canPlayVideoClip, wireVideoClip } from "@spec/components/video-clip.js"

// VideoClip: one part of a YouTube or TikTok video, played in that site's own
// embedded player (nothing is downloaded). It starts at `start`, stops at `end`
// (0 plays to the video's own end), and goes back to `start` and plays again
// each time the caller bumps `restart`. It fills its host's width at 16:9
// (YouTube) or 9:16 (TikTok: give it a narrower host), on black with rounded
// corners, and says "Loading the video…" until the player is ready.
// video-clip.ts does the DOM part, talking to the player by postMessage.
// On iOS and Android a mount is the runtime's SpecVideoClip instead: a web
// view running video-clip.ts itself, with the same props and events.
//
// Events: ready; time(seconds), a few times a second while it plays and after
// each seek; ended, at `end` or the video's end; failed(reason), with reason
// 'unavailable' (removed or private), 'not-embeddable' (the owner turned
// embedding off), 'timeout' (no player within 15 s) or 'error' (a bad id or
// anything else). After `failed` it draws nothing: show your own message and a
// link to the video.
//
// It plays on the web, iOS and Android. `canPlayVideoClip()` answers yes on
// each; a screen that asks it first and shows a link when it says no keeps
// working:
//   @extern { canPlayVideoClip } from "@spec/components/video-clip.js"
component VideoClip(
  // 'youtube' or 'tiktok'.
  provider: string = 'youtube',
  // The provider's video id: YouTube's 11 characters, TikTok's digits.
  video: string = '',
  // Seconds where it starts.
  start: number = 0,
  // Seconds where it stops; 0 plays to the video's own end.
  end: number = 0,
  autoplay: boolean = true,
  // Bump it to go back to `start` and play again (Replay).
  restart: number = 0,
  // The player's accessible name.
  label: text = ''
) {
  @state {
    clipId: uniqueId('video-clip')
    playable: canPlayVideoClip()
    ready: false
    failed: false
  }

  @computed {
    // Builds the player, or seeks and plays in it, when a prop changes. Read by nothing.
    _clip: wireVideoClip(clipId, { provider: provider, video: video, start: start, end: end, autoplay: autoplay, restart: restart, label: label }, onClip)
    shown: playable && video != '' && !failed
    ratio: provider == 'tiktok' ? '9 / 16' : '16 / 9'
  }

  @actions {
    // Everything the player says comes through here (video-clip.ts).
    onClip(kind, value) {
      if kind == 'loading' {
        ready = false
        failed = false
      } else if kind == 'ready' {
        ready = true
        emit("ready")
      } else if kind == 'time' {
        emit("time", value)
      } else if kind == 'ended' {
        emit("ended")
      } else if kind == 'failed' {
        failed = true
        emit("failed", value)
      }
    }
  }

  block {
    visibility: shown
    position: "relative"
    width: 100%
    aspect-ratio: ratio
    overflow: hidden
    border-radius: radius.md
    background: '#000000'

    // The player's frame goes in here.
    block {
      data-video-clip: clipId
      position: "absolute"
      top: 0
      left: 0
      right: 0
      bottom: 0
    }

    block {
      visibility: !ready
      position: "absolute"
      top: 0
      left: 0
      right: 0
      bottom: 0
      layout: vertical, justify: center, align: center
      LoadingBlock(label: t("Loading the video…"), tone: 'on-dark', size: 'sm', minHeight: '0px')
    }
  }
}
