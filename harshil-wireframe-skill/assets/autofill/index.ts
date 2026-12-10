/**
 * Public entry. Call installAutofill() once in the root client layout (demo mode only).
 *
 *   'use client';
 *   useEffect(() => installAutofill({ enabled: isDemo, notify: autofillNotify }), []);
 *
 * where autofillNotify maps 'warning'/'info' to the central toast service and 'success' to a
 * polite live-region announcement plus a brief field highlight (a toast per keypress is noise).
 */
import { installShortcutManager, registerShortcut } from './shortcut-manager';
import { createAutofillEngine, type EngineOptions } from './autofill-engine';

export function installAutofill(opts: EngineOptions): () => void {
  const engine = createAutofillEngine(opts);
  installShortcutManager();
  const offFill = registerShortcut({
    id: 'autofill.fill', code: 'KeyZ', alt: true,
    description: 'Fill the focused field (or next empty field) with realistic demo data',
    handler: () => { void engine.run(); },
  });
  const offReplace = registerShortcut({
    id: 'autofill.replace', code: 'KeyZ', alt: true, shift: true,
    description: 'Replace the focused field value with new demo data',
    handler: () => { void engine.run({ overwrite: true }); },
  });
  return () => { offFill(); offReplace(); };
}

export { registerAutofillAdapter } from './autofill-engine';
export { registerPools } from './generators';
export type { AutofillAdapter, Notify } from './autofill-engine';
