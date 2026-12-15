/**
 * The keyboard's Next on the web (bwoody77/discgolf#116).
 *
 * A TextInput with `enterKeyHint: "next"` carries `enterkeyhint="next"`, so a
 * phone keyboard that has an action key labels it Next, and calls this from its
 * keydown. Android Chrome's Next and a desktop's Return both arrive as Enter:
 * the cursor moves to the following text box in document order, which is
 * reading order (a two-column list reads down the first column, then the
 * second), skipping buttons, chips, checkboxes and any box that is disabled,
 * read-only or not drawn. With no box after it, Enter is left to do what it
 * did, so the last field behaves as a field that never asked.
 *
 * iPhone Safari's number pad has no action key at all, and its own arrows over
 * the keyboard are the browser's; nothing here changes them. iOS and Android
 * apps do the move in their runtimes (SpecKeyboardDone's Next, NextField.kt),
 * and lower this extern to them (SWIFT_RUNTIME_EXTERNS, COMPOSE_RUNTIME_EXTERNS).
 */
/** Input types a person types into; every other <input> (a checkbox, a button) is skipped. */
const TEXT_TYPES = new Set(['', 'text', 'search', 'tel', 'url', 'email', 'password', 'number']);
function isTextBox(el) {
    if (el instanceof HTMLTextAreaElement)
        return !el.disabled && !el.readOnly;
    if (!(el instanceof HTMLInputElement))
        return false;
    const type = (el.getAttribute('type') ?? '').toLowerCase();
    return TEXT_TYPES.has(type) && !el.disabled && !el.readOnly;
}
function isDrawn(el) {
    if (typeof getComputedStyle !== 'function')
        return true;
    for (let n = el; n; n = n.parentElement) {
        const s = getComputedStyle(n);
        if (s.display === 'none' || s.visibility === 'hidden')
            return false;
    }
    return true;
}
/** The text box after `from` in reading order, or null. */
export function nextTextBox(from) {
    const doc = from.ownerDocument;
    if (!doc)
        return null;
    const all = doc.querySelectorAll('input, textarea');
    let past = false;
    for (const el of all) {
        if (el === from) {
            past = true;
            continue;
        }
        if (past && isTextBox(el) && isDrawn(el))
            return el;
    }
    return null;
}
/**
 * A TextInput's keydown when it asked for Next: on a plain Enter, focus the next
 * text box and keep Enter from doing anything else (a form's submit). Any other
 * key, a key an IME is composing, a modified Enter or one a handler already
 * took, is left alone.
 */
export function focusNextField(e) {
    if (!e || e.key !== 'Enter' || e.isComposing || e.defaultPrevented)
        return;
    if (e.shiftKey || e.ctrlKey || e.altKey || e.metaKey)
        return;
    const from = e.target;
    if (!(from instanceof Element))
        return;
    const next = nextTextBox(from);
    if (!next)
        return;
    e.preventDefault();
    // Focus scrolls the box into view; a phone keeps it above its keyboard.
    next.focus();
}
/**
 * Select the whole text of the focused box after the click or Tab that focused
 * it, so the next keystroke REPLACES a filled TimePicker's time instead of
 * adding to it (Vector's selectActiveInputAfterRender, input-focus.js).
 *
 * Called from the box's focus handler, where two things would undo a selection
 * made at once: the runtime's render after the handler (a macrotask, setTimeout
 * 0, is late enough), and a mouse click, which focuses on mousedown and places
 * the caret on mouseup. That one mouseup is prevented and re-selects; it is
 * dropped after half a second, so a later click meant to place the caret still
 * does. iOS and Android lower this extern to a no-op (SWIFT_RUNTIME_EXTERNS,
 * COMPOSE_RUNTIME_EXTERNS).
 */
export function selectFocusedText() {
    const el = typeof document !== 'undefined' ? document.activeElement : null;
    if (!(el instanceof HTMLInputElement) && !(el instanceof HTMLTextAreaElement))
        return;
    const select = () => { if (document.activeElement === el)
        el.select(); };
    setTimeout(select, 0);
    const onMouseUp = (e) => { e.preventDefault(); select(); };
    el.addEventListener('mouseup', onMouseUp, { once: true });
    setTimeout(() => el.removeEventListener('mouseup', onMouseUp), 500);
}
//# sourceMappingURL=field-next.js.map