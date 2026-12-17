/**
 * video-clip.ts — the part of VideoClip that touches the DOM: one part of a
 * YouTube or TikTok video, played in that site's own embedded player. Nothing
 * is downloaded; the frame is the provider's page.
 *
 * Each provider speaks postMessage with its frame, so no script tag is added:
 *
 * - YouTube (youtube-nocookie.com/embed, `enablejsapi=1`): the page posts
 *   `{"event":"listening","id":…,"channel":"widget"}` until the player answers;
 *   it then sends JSON strings (`onReady`, `infoDelivery` with `currentTime`
 *   and `playerState`, `onStateChange`, `onError`) and takes
 *   `{"event":"command","func":…,"args":[…]}`.
 * - TikTok (tiktok.com/player/v1): the player posts objects (or their JSON)
 *   marked `"x-tiktok-player": true` (`onPlayerReady`, `onStateChange`,
 *   `onCurrentTime`, `onError`) and takes `{ type, value, "x-tiktok-player": true }`.
 *
 * A message counts only when it comes from the provider's origin AND from this
 * frame's window. Neither player stops at an end time by itself everywhere
 * (TikTok has no such parameter), so the wire pauses at `end` and reports
 * `ended` once per run.
 *
 * Everything the component hears comes through `onClip(kind, value)`:
 * 'loading' (a new frame is on its way), 'ready', 'time' (seconds), 'ended'
 * and 'failed' (reason). The URL building and message parsing are pure and
 * exported for the tests.
 *
 * iOS and Android run this same file (bwoody77/menu#33): a mount of VideoClip
 * there is the runtime's SpecVideoClip, a web view whose page is this script,
 * transpiled, with a bridge that hands `onClip` to the app
 * (scripts/video-clip-page.mjs writes it into the native runtimes; run it after
 * changing this file). `canPlayVideoClip` says yes there too.
 */
export const YOUTUBE_ORIGIN = 'https://www.youtube-nocookie.com';
export const TIKTOK_ORIGIN = 'https://www.tiktok.com';
const ALLOW = 'autoplay; encrypted-media; picture-in-picture; fullscreen';
/** No ready message in this long and the clip has failed. */
const READY_TIMEOUT_MS = 15000;
/** How often YouTube is asked to start talking, until it does. */
const LISTEN_EVERY_MS = 250;
/** At most this often a `time` while playing. */
const TIME_EVERY_MS = 200;
/** How often a wire looks whether its frame is still in the page. */
const SWEEP_EVERY_MS = 1000;
const ATTACH_ATTEMPTS = 125; // ~2s at 16ms
/** Can this platform play a clip? Yes: on the web, and in the native runtimes (specCanPlayVideoClip). */
export function canPlayVideoClip() {
    return true;
}
function providerOf(p) {
    return p === 'youtube' || p === 'tiktok' ? p : null;
}
/** A provider's video id: YouTube's 11 characters, TikTok's digits. */
export function isVideoId(provider, video) {
    if (provider === 'youtube')
        return /^[A-Za-z0-9_-]{11}$/.test(video);
    if (provider === 'tiktok')
        return /^\d{1,30}$/.test(video);
    return false;
}
function seconds(n) {
    const v = Number(n);
    return Number.isFinite(v) && v > 0 ? v : 0;
}
/** The player page for a clip, or '' for an unknown provider or a bad id. */
export function videoClipUrl(o, origin) {
    const provider = providerOf(o.provider);
    const video = String(o.video ?? '');
    if (!provider || !isVideoId(provider, video))
        return '';
    const autoplay = o.autoplay ? '1' : '0';
    if (provider === 'youtube') {
        const start = Math.floor(seconds(o.start));
        const end = seconds(o.end);
        const q = [
            'enablejsapi=1', 'playsinline=1', 'rel=0', 'modestbranding=1',
            `start=${start}`,
            ...(end > 0 ? [`end=${Math.ceil(end)}`] : []),
            `autoplay=${autoplay}`,
            `origin=${encodeURIComponent(origin)}`,
        ];
        return `${YOUTUBE_ORIGIN}/embed/${video}?${q.join('&')}`;
    }
    const q = [
        `autoplay=${autoplay}`, 'controls=1', 'progress_bar=1', 'play_button=1', 'volume_control=1',
        'fullscreen_button=1', 'timestamp=1', 'music_info=0', 'description=0', 'rel=0',
        'native_context_menu=0', 'closed_caption=1',
    ];
    return `${TIKTOK_ORIGIN}/player/v1/${video}?${q.join('&')}`;
}
function asObject(data) {
    if (typeof data === 'string') {
        try {
            data = JSON.parse(data);
        }
        catch {
            return null;
        }
    }
    return data && typeof data === 'object' && !Array.isArray(data) ? data : null;
}
function youTubeFailure(code) {
    const n = Number(code);
    if (n === 100)
        return 'unavailable';
    if (n === 101 || n === 150)
        return 'not-embeddable';
    return 'error';
}
/** One YouTube player message as the wire's events; [] for anything else. */
export function parseYouTubeMessage(data) {
    const m = asObject(data);
    if (!m || typeof m.event !== 'string')
        return [];
    switch (m.event) {
        case 'onReady': return [{ kind: 'ready' }];
        case 'onError': return [{ kind: 'error', reason: youTubeFailure(m.info) }];
        case 'onStateChange': return Number(m.info) === 0 ? [{ kind: 'ended' }] : [];
        case 'infoDelivery': {
            const info = asObject(m.info);
            // While loadVideoById loads (Replay), the player reports playerState 0
            // at time 0 with duration 0: loading, not ended. The iPhone took two of
            // them as two more `ended` after each Replay (menu#33).
            if (!info || info.duration === 0)
                return [];
            const out = [];
            if (typeof info.currentTime === 'number' && Number.isFinite(info.currentTime)) {
                out.push({ kind: 'time', seconds: info.currentTime });
            }
            if (info.playerState === 0)
                out.push({ kind: 'ended' });
            return out;
        }
        default: return [];
    }
}
/** One TikTok player message as the wire's events; [] for anything else. */
export function parseTikTokMessage(data) {
    const m = asObject(data);
    if (!m || m['x-tiktok-player'] !== true || typeof m.type !== 'string')
        return [];
    switch (m.type) {
        case 'onPlayerReady': return [{ kind: 'ready' }];
        case 'onError': return [{ kind: 'error', reason: 'not-embeddable' }];
        case 'onStateChange': return Number(m.value) === 0 ? [{ kind: 'ended' }] : [];
        case 'onCurrentTime': {
            const v = asObject(m.value);
            const t = v ? v.currentTime : m.value;
            return typeof t === 'number' && Number.isFinite(t) ? [{ kind: 'time', seconds: t }] : [];
        }
        default: return [];
    }
}
/** A message for `provider`'s player from `origin`, as events; [] from anyone else. */
export function parseVideoClipMessage(provider, origin, data) {
    if (provider === 'youtube')
        return origin === YOUTUBE_ORIGIN ? parseYouTubeMessage(data) : [];
    if (provider === 'tiktok')
        return origin === TIKTOK_ORIGIN ? parseTikTokMessage(data) : [];
    return [];
}
/**
 * After Replay, until the player says it is back before `end`: is `e` still the
 * old run's? Its `ended`, or a time at or within half a second of `end`, is; a
 * slow player (the Android emulator) reported 49.46 of a 30 to 45 clip after
 * loadVideoById went out, which read as the new run's end (menu#33).
 */
export function staleAfterReplay(end, e) {
    if (e.kind === 'ended')
        return true;
    return e.kind === 'time' && end > 0 && e.seconds >= end - 0.5;
}
const wires = new Map();
let sweepTimer = null;
function later(fn) {
    setTimeout(fn, 0);
}
function clearTimers(w) {
    for (const t of w.timers)
        clearTimeout(t);
    w.timers = [];
    if (w.attach)
        clearTimeout(w.attach);
    w.attach = null;
}
function drop(id) {
    const w = wires.get(id);
    if (!w)
        return;
    clearTimers(w);
    wires.delete(id);
    if (wires.size === 0) {
        window.removeEventListener('message', onMessage);
        if (sweepTimer)
            clearInterval(sweepTimer);
        sweepTimer = null;
    }
}
/** Drop the wires whose frame left the page. */
function sweep() {
    for (const w of Array.from(wires.values())) {
        if (w.frame && !w.frame.isConnected)
            drop(w.id);
    }
}
function listen() {
    if (sweepTimer)
        return;
    window.addEventListener('message', onMessage);
    sweepTimer = setInterval(sweep, SWEEP_EVERY_MS);
}
function post(w, message) {
    const win = w.frame?.contentWindow;
    if (!win)
        return;
    if (w.opts.provider === 'youtube')
        win.postMessage(JSON.stringify(message), YOUTUBE_ORIGIN);
    else
        win.postMessage(message, TIKTOK_ORIGIN);
}
function command(w, what, at = 0) {
    if (w.opts.provider === 'youtube') {
        if (what === 'seek')
            post(w, { event: 'command', func: 'seekTo', args: [at, true] });
        else
            post(w, { event: 'command', func: what === 'play' ? 'playVideo' : 'pauseVideo', args: [] });
    }
    else {
        if (what === 'seek')
            post(w, { type: 'seekTo', value: at, 'x-tiktok-player': true });
        else
            post(w, { type: what, 'x-tiktok-player': true });
    }
}
function fail(w, reason) {
    const { id, onClip } = w;
    w.frame?.remove();
    drop(id);
    onClip('failed', reason);
}
/** Back to `start` and play: Replay, or a new start or end. */
function replay(w) {
    const start = seconds(w.opts.start);
    w.ended = false;
    w.replaying = true;
    if (w.opts.provider === 'youtube') {
        // loadVideoById takes the new end too: the frame's URL holds the old one.
        const end = seconds(w.opts.end);
        post(w, { event: 'command', func: 'loadVideoById', args: [{ videoId: w.opts.video, startSeconds: start, ...(end > 0 ? { endSeconds: end } : {}) }] });
    }
    else {
        command(w, 'seek', start);
        command(w, 'play');
    }
    w.lastTime = start;
    w.sentAt = Date.now();
    w.onClip('time', start);
}
function handle(w, e) {
    if (e.kind === 'error') {
        fail(w, e.reason);
        return;
    }
    if (!w.ready && (e.kind === 'ready' || e.kind === 'time')) {
        w.ready = true;
        clearTimers(w);
        w.onClip('ready');
        if (w.opts.provider === 'tiktok') {
            const start = seconds(w.opts.start);
            if (start > 0)
                command(w, 'seek', start);
            if (w.opts.autoplay)
                command(w, 'play');
        }
        else if (w.opts.autoplay) {
            // The URL's autoplay=1 is a request the browser may refuse (no user
            // gesture reached the frame); playVideo from the page that was clicked
            // starts it (menu#19: a headless Chrome left it unstarted half the time).
            command(w, 'play');
        }
        if (e.kind === 'ready')
            return;
    }
    if (w.replaying) {
        if (staleAfterReplay(seconds(w.opts.end), e))
            return;
        if (e.kind === 'time')
            w.replaying = false;
    }
    if (e.kind === 'ended') {
        if (!w.ended) {
            w.ended = true;
            w.onClip('ended');
        }
        return;
    }
    if (e.kind !== 'time')
        return;
    const end = seconds(w.opts.end);
    // A seek back before `end` in the player's own controls: stop there again.
    if (w.ended && end > 0 && e.seconds < end - 0.5)
        w.ended = false;
    if (end > 0 && e.seconds >= end && !w.ended) {
        command(w, 'pause');
        w.ended = true;
        w.lastTime = e.seconds;
        w.onClip('time', e.seconds);
        w.onClip('ended');
        return;
    }
    const now = Date.now();
    // A new whole second always goes out, so a pause just after one is not left
    // a second behind (a page marking "start here" reads the last time).
    const newSecond = Math.floor(e.seconds) !== Math.floor(w.lastTime);
    if (e.seconds !== w.lastTime && (newSecond || now - w.sentAt >= TIME_EVERY_MS)) {
        w.lastTime = e.seconds;
        w.sentAt = now;
        w.onClip('time', e.seconds);
    }
}
function onMessage(ev) {
    sweep();
    for (const w of wires.values()) {
        if (!w.frame || ev.source !== w.frame.contentWindow)
            continue;
        const events = parseVideoClipMessage(w.opts.provider, ev.origin, ev.data);
        if (events.length === 0)
            return;
        w.answered = true;
        for (const e of events) {
            if (wires.get(w.id) !== w)
                return; // failed on an earlier event
            handle(w, e);
        }
        return;
    }
}
function build(w, host) {
    const url = videoClipUrl(w.opts, location.origin);
    const frame = document.createElement('iframe');
    frame.setAttribute('allow', ALLOW);
    frame.setAttribute('allowfullscreen', '');
    frame.setAttribute('referrerpolicy', 'strict-origin-when-cross-origin');
    frame.title = String(w.opts.label ?? '');
    frame.style.cssText = 'display:block;width:100%;height:100%;border:0;background:#000';
    frame.src = url;
    clearTimers(w);
    w.frame = frame;
    w.ready = false;
    w.answered = false;
    w.ended = false;
    w.replaying = false;
    w.lastTime = -1;
    w.sentAt = 0;
    if (w.opts.provider === 'youtube') {
        frame.addEventListener('load', () => {
            const ask = () => {
                if (wires.get(w.id) !== w || w.frame !== frame || w.answered)
                    return;
                post(w, { event: 'listening', id: w.id, channel: 'widget' });
                w.timers.push(setTimeout(ask, LISTEN_EVERY_MS));
            };
            ask();
        });
    }
    w.timers.push(setTimeout(() => {
        if (wires.get(w.id) === w && w.frame === frame && !w.ready)
            fail(w, 'timeout');
    }, READY_TIMEOUT_MS));
    host.replaceChildren(frame);
}
/** The host block of a clip, stamped `data-video-clip=id`. */
function hostOf(id) {
    return document.querySelector(`[data-video-clip="${id}"]`);
}
/** Wait for the host block (the computed runs before it is in the page), then build. */
function attach(w) {
    let attempts = 0;
    const step = () => {
        w.attach = null;
        if (wires.get(w.id) !== w)
            return;
        const host = hostOf(w.id);
        if (host) {
            build(w, host);
            return;
        }
        if (attempts++ >= ATTACH_ATTEMPTS) {
            drop(w.id);
            return;
        }
        w.attach = setTimeout(step, 16);
    };
    w.attach = setTimeout(step, 0);
}
function key(o) {
    return `${o.provider}|${o.video}`;
}
/**
 * Play `opts` in the VideoClip stamped `data-video-clip=id`. VideoClip's
 * `@computed` calls it again whenever a prop changes: a new provider or video
 * builds a new frame; a new start, end or restart goes back to `start` and
 * plays in the same frame; a new label renames it.
 */
export function wireVideoClip(id, opts, onClip) {
    if (typeof document === 'undefined')
        return false;
    sweep();
    const o = {
        provider: String(opts?.provider ?? ''),
        video: String(opts?.video ?? ''),
        start: seconds(opts?.start),
        end: seconds(opts?.end),
        autoplay: opts?.autoplay !== false,
        restart: Number(opts?.restart) || 0,
        label: String(opts?.label ?? ''),
    };
    const known = wires.get(id);
    if (known && key(known.opts) === key(o)) {
        const before = known.opts;
        known.opts = o;
        known.onClip = onClip;
        if (known.frame)
            known.frame.title = o.label ?? '';
        const moved = before.start !== o.start || before.end !== o.end || before.restart !== o.restart;
        if (moved && known.ready)
            replay(known);
        // Not playing yet: the frame's URL still holds the old start, so build it again.
        else if (moved && known.frame?.parentElement)
            build(known, known.frame.parentElement);
        return true;
    }
    if (known) {
        known.frame?.remove();
        drop(id);
    }
    if (o.video === '')
        return true; // nothing to play: inert
    const provider = providerOf(o.provider);
    if (!provider || !isVideoId(provider, o.video)) {
        later(() => onClip('failed', 'error'));
        return true;
    }
    const w = {
        id, opts: o, onClip, frame: null, ready: false, answered: false,
        ended: false, replaying: false, lastTime: -1, sentAt: 0, timers: [], attach: null,
    };
    wires.set(id, w);
    listen();
    // Shows the host block again after a failure, and the loading cover.
    later(() => { if (wires.get(id) === w)
        onClip('loading'); });
    attach(w);
    return true;
}
//# sourceMappingURL=video-clip.js.map