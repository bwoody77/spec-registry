/**
 * file-pick.ts — `pickFiles(accept)`: open the system's file picker and answer
 * with what the person chose, as `[{ name, type, size, file }]`, or `[]` when
 * they backed out. A .spec reads it with
 *
 *   @extern { pickFiles } from "@spec/components/file-pick.js"
 *   let picked = await pickFiles('')
 *
 * One file per pick. `accept` is the browser's (".pdf,image/*"; '' any).
 *
 * On the web `file` is the browser's File, for the app to upload. iOS and
 * Android have their own (SWIFT_RUNTIME_EXTERNS, COMPOSE_RUNTIME_EXTERNS): the
 * document picker, each file `{ name, type, size, uri }`, where `uri` is what
 * the app reads it through. SendEmailDialog's "Attach a file" is the first user.
 */
/** Open the picker; resolves once, with the chosen file or with nothing. */
export function pickFiles(accept) {
    return new Promise((resolve) => {
        if (typeof document === 'undefined') {
            resolve([]);
            return;
        }
        const input = document.createElement('input');
        input.type = 'file';
        if (accept)
            input.accept = accept;
        input.style.position = 'fixed';
        input.style.left = '-9999px';
        input.setAttribute('aria-hidden', 'true');
        input.tabIndex = -1;
        let done = false;
        const finish = (files) => {
            if (done)
                return;
            done = true;
            input.remove();
            resolve(files);
        };
        input.addEventListener('change', () => {
            const f = input.files && input.files[0];
            finish(f ? [{ name: f.name, type: f.type, size: f.size, file: f }] : []);
        });
        // A closed picker says so in current browsers; nothing else would.
        input.addEventListener('cancel', () => finish([]));
        document.body.appendChild(input);
        input.click();
    });
}
//# sourceMappingURL=file-pick.js.map