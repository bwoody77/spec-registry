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
 * A browser lets a page make sound only once the user has tapped or typed in
 * it, and iPhone Safari counts only the end of a tap (touchend, pointerup,
 * click) or a key, not its start. So from the moment this module loads, the
 * page listens for those and unlocks the audio on the first one: the tap that
 * starts the first timer unlocks it, and after a reload the first tap anywhere
 * does. Once the audio runs it stops listening. `countdownArm()` (called when a
 * timer mounts) makes sure it is listening.
 *
 * Both return `null` so they can stand as statements in an action.
 */
let ctx = null;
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
const GESTURES = ['touchend', 'pointerup', 'click', 'keydown'];
let listening = false;
/** Unlock the audio inside the user's gesture: resume it, and play a silent sample, as older Safari asks. */
function unlock() {
    const c = context();
    if (!c)
        return;
    wake(c);
    try {
        const source = c.createBufferSource();
        source.buffer = c.createBuffer(1, 1, 22050);
        source.connect(c.destination);
        source.start(0);
    }
    catch { /* the resume is enough here */ }
    if (c.state === 'running')
        stopListening();
}
function listen() {
    if (listening || typeof document === 'undefined')
        return;
    listening = true;
    for (const type of GESTURES)
        document.addEventListener(type, unlock, { capture: true });
}
function stopListening() {
    if (!listening || typeof document === 'undefined')
        return;
    listening = false;
    for (const type of GESTURES)
        document.removeEventListener(type, unlock, { capture: true });
}
// From load: the tap that starts the first timer is already heard.
listen();
/** Make sure the page unlocks the sound on its next tap or key; once per page. */
export function countdownArm() {
    listen();
    return null;
}
/** Tests only: forget the context, and listen again. */
export function resetCountdownAudio() {
    stopListening();
    ctx = null;
    listen();
}
//# sourceMappingURL=countdown-wire.js.map