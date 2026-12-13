/**
 * html-frame.ts — the part of HtmlFrame that touches the DOM: a sandboxed
 * iframe that shows HTML the app's server made (a finished email) as it is.
 *
 * Why a frame: the HTML's styles cannot reach the app, the app's cannot reach
 * it, and nothing in it runs. The sandbox has no `allow-scripts`, so scripts
 * and inline handlers are dead. `allow-same-origin` is there so this module can
 * measure the content and fit the frame to it, which is safe only while scripts
 * stay off: never add `allow-scripts` beside it. A link opens in a new tab.
 *
 * iOS and Android have no such frame: there both functions are the runtime's
 * (SWIFT_RUNTIME_EXTERNS, COMPOSE_RUNTIME_EXTERNS), and `canFrameHtml` says no.
 */
const SANDBOX = 'allow-same-origin allow-popups allow-popups-to-escape-sandbox';
const MIN_HEIGHT = 40;
/** Room for a horizontal scrollbar under content too wide for the frame. */
const SCROLLBAR = 16;
const ATTACH_ATTEMPTS = 125; // ~2s at 16ms
// What a mail reader gives an email that sets nothing: no margin, a plain sans font.
// `flow-root` keeps the first and last paragraph's margins inside the body: without it
// they fall outside `scrollHeight` and the last line is cut off.
const HEAD = '<base target="_blank"><style>html{overflow-x:auto;overflow-y:hidden}'
    + 'body{display:flow-root;margin:0;font:14px/1.5 Arial,Helvetica,sans-serif;color:#222;background:#fff;overflow-wrap:break-word}</style>';
const wires = new Map();
/** Can this platform show HTML in a frame? Yes on the web; the native runtimes answer no. */
export function canFrameHtml() {
    return true;
}
/** The whole document for the frame: a fragment is wrapped, a full document keeps its own head after ours. */
export function frameDocument(html) {
    if (!/<html[\s>]|<!doctype/i.test(html)) {
        return `<!doctype html><html><head><meta charset="utf-8">${HEAD}</head><body>${html}</body></html>`;
    }
    return html.replace(/<head(\s[^>]*)?>/i, (head) => head + HEAD);
}
function drop(id) {
    const w = wires.get(id);
    if (!w)
        return;
    w.observer?.disconnect();
    wires.delete(id);
}
/** Make the frame as tall as its content, so the page scrolls and the frame never does. */
function fit(frame) {
    const doc = frame.contentDocument;
    if (!doc?.body)
        return;
    const root = doc.documentElement;
    const wide = root.scrollWidth > root.clientWidth;
    frame.style.height = `${Math.max(MIN_HEIGHT, Math.ceil(Math.max(doc.body.scrollHeight, doc.body.getBoundingClientRect().height)) + (wide ? SCROLLBAR : 0))}px`;
}
function draw(id, w, host) {
    if (!w.frame || w.frame.parentElement !== host) {
        const frame = document.createElement('iframe');
        frame.setAttribute('sandbox', SANDBOX);
        frame.setAttribute('referrerpolicy', 'no-referrer');
        frame.style.cssText = `display:block;width:100%;height:${MIN_HEIGHT}px;border:0;background:#fff`;
        frame.addEventListener('load', () => fit(frame));
        w.observer?.disconnect();
        if (typeof ResizeObserver === 'function') {
            // The host, not the frame: fitting changes the frame's own height.
            let width = -1;
            w.observer = new ResizeObserver(() => {
                if (!host.isConnected) {
                    drop(id);
                    return;
                }
                if (host.clientWidth === width)
                    return;
                width = host.clientWidth;
                fit(frame);
            });
            w.observer.observe(host);
        }
        w.frame = frame;
    }
    w.frame.title = w.label;
    const doc = frameDocument(w.html);
    if (w.frame.getAttribute('srcdoc') !== doc)
        w.frame.setAttribute('srcdoc', doc);
    // After its content is set, so it never loads a blank page first.
    if (w.frame.parentElement !== host)
        host.replaceChildren(w.frame);
}
/**
 * Show `html` in the HtmlFrame stamped `data-html-frame=id`. HtmlFrame's
 * `@computed` calls it again when the HTML or the label changes, and the same
 * frame takes the new content.
 */
export function wireHtmlFrame(id, html, label) {
    if (typeof document === 'undefined')
        return false;
    for (const [key, w] of wires)
        if (key !== id && w.frame && !w.frame.isConnected)
            drop(key);
    const known = wires.get(id);
    const w = known ?? { html: '', label: '', frame: null, observer: null };
    w.html = String(html ?? '');
    w.label = String(label ?? '');
    wires.set(id, w);
    if (w.frame?.isConnected && w.frame.parentElement) {
        draw(id, w, w.frame.parentElement);
        return true;
    }
    if (known && !known.frame)
        return true; // still waiting for its block: the poll reads the newest html
    let attempts = 0;
    const attach = () => {
        if (wires.get(id) !== w)
            return;
        const host = document.querySelector(`[data-html-frame="${id}"]`);
        if (host) {
            draw(id, w, host);
            return;
        }
        if (attempts++ >= ATTACH_ATTEMPTS) {
            drop(id);
            return;
        }
        setTimeout(attach, 16);
    };
    // The computed runs before its block is in the page.
    setTimeout(attach, 0);
    return true;
}
//# sourceMappingURL=html-frame.js.map