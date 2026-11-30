/**
 * carousel-wire.ts — the part of Carousel that touches the DOM (spec#203).
 *
 * Three jobs, all about one element, the slide track:
 *
 *   1. SCROLL it. A dot, `next()` or autoplay names a slide; the wire scrolls
 *      the track there with `track.scrollTo`, which moves that one box and never
 *      the page. Not `scroll-to:` (runtime/src/scroll-to.ts), whose
 *      `scrollIntoView({ block: 'nearest' })` scrolls every scrollable ancestor
 *      too: under autoplay a carousel below the fold would drag the page to it
 *      every few seconds.
 *   2. READ the index back from the track's scroll position, so a trackpad, a
 *      touch swipe or a keyboard scroll moves the dots. While a programmatic
 *      smooth scroll is in flight the target is reported once, up front, and
 *      the positions it passes on the way are not, so a jump from slide 1 to 3
 *      neither flickers the dot through 2 nor reports 3 twice.
 *   3. AUTOPLAY: every `interval` ms, wrapping from the last slide to the
 *      first. It waits while the pointer is over the carousel, a finger is on
 *      it or focus is inside it; any manual change restarts the wait; it never
 *      runs with fewer than two slides or under prefers-reduced-motion; and it
 *      stops for good once the carousel leaves the document.
 *
 * Swipes are the browser's own: the track scrolls natively with mandatory snap
 * and `scroll-snap-stop: always` on each slide (set here, since Spec has no
 * property for it), so one swipe moves exactly one slide. The old
 * `on swipe-left: next()` on the track double-moved on touch, because the
 * native scroll had already gone one slide when the gesture handler asked for
 * the next one.
 *
 * Every index the wire reports goes through `onIndex`, the component's action,
 * which sets `currentIndex` and emits `slideChange` only when it moved.
 */
const wires = new Map();
/** The shortest autoplay wait, so a 0 or negative interval cannot spin. */
const MIN_INTERVAL = 250;
/** How long a programmatic scroll may hold the reported index before reading the position again. */
const PENDING_MS = 1000;
/** With no `scrollend` event, the track counts as settled this long after its last scroll. */
const SETTLE_MS = 150;
const ATTACH_ATTEMPTS = 125; // ~2s at 16ms
let seq = 0;
/** A DOM-unique id for one Carousel instance, minted in `@state`. */
export function genCarouselId() {
    seq += 1;
    return `carousel-${seq}-${Math.random().toString(36).slice(2, 8)}`;
}
function prefersReducedMotion() {
    return typeof matchMedia === 'function' && matchMedia('(prefers-reduced-motion: reduce)').matches;
}
/** Drop the wires of carousels that left the document without a tick to notice. */
function sweep() {
    for (const w of Array.from(wires.values()))
        if (w.isDetached())
            w.destroy();
}
/**
 * Wire the Carousel stamped `data-carousel=id`. Returns a teardown. Calling it
 * again for the same id (Carousel's `@computed` re-runs when the slide count,
 * `autoPlay` or `interval` changes) destroys the previous wire first.
 */
export function wireCarousel(id, options, onIndex) {
    releaseCarousel(id);
    sweep();
    const count = Math.max(0, Math.floor(Number(options?.count) || 0));
    const autoPlay = !!options?.autoPlay;
    const intervalMs = Math.max(MIN_INTERVAL, Number(options?.interval) || 0);
    let destroyed = false;
    let root = null;
    let track = null;
    /** The index last reported, -1 before the first. */
    let last = -1;
    /** The target of a programmatic scroll still in flight, or null. */
    let pending = null;
    let pendingTimer = null;
    let settleTimer = null;
    let autoTimer = null;
    let attachTimer = null;
    let attempts = 0;
    let hovered = false;
    let touching = false;
    let focused = false;
    const cleanups = [];
    function listen(el, type, fn, opts) {
        el.addEventListener(type, fn, opts);
        cleanups.push(() => el.removeEventListener(type, fn, opts));
    }
    function report(i) {
        if (destroyed || i === last)
            return;
        last = i;
        onIndex(i);
    }
    /** The slide the track's scroll position shows, or null when it has no width yet. */
    function derived() {
        if (!track || count === 0)
            return null;
        const w = track.clientWidth;
        if (!(w > 0))
            return null;
        // Math.abs: in a right-to-left page scrollLeft runs negative.
        const i = Math.round(Math.abs(track.scrollLeft) / w);
        return Math.min(Math.max(i, 0), count - 1);
    }
    function clearPending() {
        pending = null;
        if (pendingTimer !== null) {
            clearTimeout(pendingTimer);
            pendingTimer = null;
        }
    }
    /** Report where the track came to rest, once nothing is driving it. */
    function settle() {
        if (destroyed)
            return;
        clearPending();
        const d = derived();
        if (d !== null && d !== last) {
            report(d);
            restartAutoplay();
        }
    }
    function onScroll() {
        if (destroyed)
            return;
        const d = derived();
        if (settleTimer !== null)
            clearTimeout(settleTimer);
        settleTimer = setTimeout(() => { settleTimer = null; settle(); }, SETTLE_MS);
        if (d === null)
            return;
        if (pending !== null) {
            // On the way to a target already reported: say nothing until it lands.
            if (d === pending)
                clearPending();
            return;
        }
        if (d !== last) {
            report(d);
            restartAutoplay();
        }
    }
    function scrollTrackTo(i) {
        if (!track)
            return;
        const left = i * track.clientWidth;
        const behavior = prefersReducedMotion() ? 'auto' : 'smooth';
        if (typeof track.scrollTo === 'function')
            track.scrollTo({ left, behavior });
        else
            track.scrollLeft = left;
    }
    function goTo(index, manual) {
        if (destroyed || count === 0)
            return;
        const i = Math.min(Math.max(Math.floor(Number(index) || 0), 0), count - 1);
        if (track) {
            const d = derived();
            if (d !== i) {
                pending = i;
                if (pendingTimer !== null)
                    clearTimeout(pendingTimer);
                pendingTimer = setTimeout(() => { pendingTimer = null; settle(); }, PENDING_MS);
                scrollTrackTo(i);
            }
        }
        report(i);
        if (manual)
            restartAutoplay();
    }
    // ── Autoplay ──────────────────────────────────────────────────────────────
    function paused() {
        return hovered || touching || focused || count < 2 || prefersReducedMotion();
    }
    function tick() {
        autoTimer = null;
        if (destroyed)
            return;
        // The one place a carousel with autoplay notices it was removed: stop for
        // good, so nothing fires for a carousel nobody can see.
        if (root && !root.isConnected) {
            wire.destroy();
            return;
        }
        if (!paused())
            goTo(((last < 0 ? 0 : last) + 1) % count, false);
        schedule();
    }
    function schedule() {
        if (autoTimer !== null) {
            clearTimeout(autoTimer);
            autoTimer = null;
        }
        if (destroyed || !autoPlay || count < 2)
            return;
        autoTimer = setTimeout(tick, intervalMs);
    }
    /** A manual change, or the end of a pause, waits a whole interval again. */
    function restartAutoplay() {
        if (autoPlay)
            schedule();
    }
    // ── Attach ────────────────────────────────────────────────────────────────
    function findTrack(r) {
        for (const c of Array.from(r.children))
            if (c.hasAttribute('data-carousel-track'))
                return c;
        return null;
    }
    function snapEachSlide() {
        if (!track)
            return;
        for (const c of Array.from(track.children))
            c.style.scrollSnapStop = 'always';
    }
    function tryAttach() {
        if (destroyed)
            return false;
        if (root)
            return true;
        const r = document.querySelector(`[data-carousel="${id}"]`);
        const t = r ? findTrack(r) : null;
        if (!r || !t)
            return false;
        root = r;
        track = t;
        snapEachSlide();
        // Slides come and go with `items`; each new one needs the stop too.
        if (typeof MutationObserver !== 'undefined') {
            const mo = new MutationObserver(snapEachSlide);
            mo.observe(t, { childList: true });
            cleanups.push(() => mo.disconnect());
        }
        listen(t, 'scroll', onScroll, { passive: true });
        listen(t, 'scrollend', settle);
        // A hand on the track takes over from a programmatic scroll in flight.
        listen(t, 'wheel', clearPending, { passive: true });
        listen(t, 'pointerdown', clearPending, { passive: true });
        listen(r, 'pointerenter', (e) => {
            if (e.pointerType === 'touch')
                return;
            hovered = true;
        });
        listen(r, 'pointerleave', (e) => {
            if (e.pointerType === 'touch')
                return;
            hovered = false;
            restartAutoplay();
        });
        listen(r, 'touchstart', () => { touching = true; clearPending(); }, { passive: true });
        const untouch = () => { touching = false; restartAutoplay(); };
        listen(r, 'touchend', untouch, { passive: true });
        listen(r, 'touchcancel', untouch, { passive: true });
        listen(r, 'focusin', () => { focused = true; });
        listen(r, 'focusout', (e) => {
            const next = e.relatedTarget;
            if (next && r.contains(next))
                return;
            focused = false;
            restartAutoplay();
        });
        const d = derived();
        if (d !== null)
            report(d);
        schedule();
        return true;
    }
    function pollAttach() {
        attachTimer = null;
        if (destroyed || root)
            return;
        if (tryAttach())
            return;
        // An instance that never reached the document (unmounted before its first
        // frame) stops asking and lets go of everything.
        if (attempts++ >= ATTACH_ATTEMPTS) {
            wire.destroy();
            return;
        }
        attachTimer = setTimeout(pollAttach, 16);
    }
    const wire = {
        goTo,
        isDetached: () => !!root && !root.isConnected,
        destroy: () => {
            if (destroyed)
                return;
            destroyed = true;
            for (const t of [pendingTimer, settleTimer, autoTimer, attachTimer])
                if (t !== null)
                    clearTimeout(t);
            pendingTimer = settleTimer = autoTimer = attachTimer = null;
            while (cleanups.length)
                cleanups.pop()();
            root = null;
            track = null;
            if (wires.get(id) === wire)
                wires.delete(id);
        },
    };
    wires.set(id, wire);
    // Always a microtask later, never during this call: Carousel calls this from
    // a `@computed`, which runs above the mount's DOM section (so the element is
    // not in the document yet), and the first report calls back into the
    // component, which must not write its state from inside a computed.
    if (typeof queueMicrotask === 'function')
        queueMicrotask(pollAttach);
    else
        attachTimer = setTimeout(pollAttach, 0);
    return wire.destroy;
}
/**
 * Scroll Carousel `id` to slide `index` (clamped) and report it. A dot, a
 * swipe-free `next()` / `prev()` and anything else manual restarts autoplay's
 * wait. Returns null so it can stand as a statement in an action.
 */
export function carouselGoTo(id, index) {
    const w = wires.get(id);
    if (w)
        w.goTo(index, true);
    return null;
}
/** Destroy the wire for `id`, if any. Returns null. */
export function releaseCarousel(id) {
    const w = wires.get(id);
    if (w)
        w.destroy();
    return null;
}
//# sourceMappingURL=carousel-wire.js.map