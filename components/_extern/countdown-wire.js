/**
 * countdown-wire: CountdownTimer's alarm sound on the web (bwoody77/menu#17).
 *
 * The countdown itself is Spec (a `delay` tick and `nowMs()`), so it runs on
 * every target; only the sound needs the platform. `countdownBeep()` plays one
 * short two-tone chime through Web Audio, and the component calls it every
 * other second while the timer is up, so the alarm repeats until the user
 * stops it, and stops when the component goes (its `delay` timers are cleared
 * on unmount). On iOS the same call is `specCountdownBeep` (a system sound).
 *
 * A browser lets a page make sound only after the user has tapped or typed in
 * it, so `countdownArm()` (called when a timer mounts) unlocks the audio on the
 * next tap or key anywhere on the page: the tap that started the timer has
 * usually already happened, and the next one (any button) counts.
 *
 * Both return `null` so they can stand as statements in an action.
 */
let ctx = null;
let armed = false;
function context() {
    if (ctx)
        return ctx;
    const Make = globalThis.AudioContext
        ?? globalThis.webkitAudioContext;
    if (typeof Make !== 'function')
        return null;
    try {
        ctx = new Make();
    }
    catch {
        return null;
    }
    return ctx;
}
function wake(c) {
    if (c.state === 'suspended') {
        try {
            void c.resume().catch(() => { });
        }
        catch { /* not allowed yet */ }
    }
}
/** One chime: a tone, then a higher one. */
export function countdownBeep() {
    const c = context();
    if (!c)
        return null;
    wake(c);
    const t0 = c.currentTime;
    [[880, 0], [1175, 0.22]].forEach(([freq, at]) => {
        const start = t0 + at;
        const stop = start + 0.18;
        const osc = c.createOscillator();
        const gain = c.createGain();
        osc.type = 'sine';
        osc.frequency.setValueAtTime(freq, start);
        gain.gain.setValueAtTime(0.0001, start);
        gain.gain.linearRampToValueAtTime(0.35, start + 0.02);
        gain.gain.exponentialRampToValueAtTime(0.0001, stop);
        osc.connect(gain).connect(c.destination);
        osc.start(start);
        osc.stop(stop);
    });
    return null;
}
/** Unlock the sound on the page's next tap or key; once per page. */
export function countdownArm() {
    if (armed || typeof document === 'undefined')
        return null;
    armed = true;
    const unlock = () => {
        const c = context();
        if (c)
            wake(c);
    };
    document.addEventListener('pointerdown', unlock, { capture: true });
    document.addEventListener('keydown', unlock, { capture: true });
    return null;
}
/** Tests only: forget the context and the arming. */
export function resetCountdownAudio() {
    ctx = null;
    armed = false;
}
//# sourceMappingURL=countdown-wire.js.map