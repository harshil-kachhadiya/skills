/**
 * Centralized keyboard shortcut manager.
 * One window-level listener for the whole app; features register handlers by id.
 * Safe to call install() many times (HMR, React StrictMode double effects, re-mounts).
 */

export interface ShortcutDef {
  id: string;
  /** KeyboardEvent.code, layout-independent (e.g. 'KeyZ'). Using code avoids macOS Option producing 'Ω' in e.key. */
  code: string;
  alt?: boolean;
  shift?: boolean;
  ctrl?: boolean;
  meta?: boolean;
  /** Fire even when focus is inside a rich-text / code editor. Default false. */
  allowInEditors?: boolean;
  description: string;
  handler: (e: KeyboardEvent) => void;
}

/** Selectors for editors where a shortcut must never interfere with text editing. */
const EDITOR_SELECTORS = [
  '[contenteditable=""]',
  '[contenteditable="true"]',
  '.ProseMirror',
  '.cm-editor',
  '.monaco-editor',
  '.ql-editor',
  '[data-shortcuts="off"]',
].join(',');

type Registry = Map<string, ShortcutDef>;
const GLOBAL_KEY = '__appShortcutManager__';

interface ManagerState {
  registry: Registry;
  installed: boolean;
  listener?: (e: KeyboardEvent) => void;
}

function state(): ManagerState {
  const g = globalThis as unknown as Record<string, ManagerState>;
  if (!g[GLOBAL_KEY]) g[GLOBAL_KEY] = { registry: new Map(), installed: false };
  return g[GLOBAL_KEY];
}

export function isInsideEditor(target: EventTarget | null): boolean {
  if (!(target instanceof Element)) return false;
  return target.closest(EDITOR_SELECTORS) !== null;
}

function matches(def: ShortcutDef, e: KeyboardEvent): boolean {
  return (
    e.code === def.code &&
    e.altKey === !!def.alt &&
    e.shiftKey === !!def.shift &&
    e.ctrlKey === !!def.ctrl &&
    e.metaKey === !!def.meta
  );
}

export function installShortcutManager(target: Window = window): void {
  const s = state();
  if (s.installed) return; // prevents duplicate listeners
  s.listener = (e: KeyboardEvent) => {
    if (e.isComposing || e.repeat) return; // IME composition, key auto-repeat
    for (const def of s.registry.values()) {
      if (!matches(def, e)) continue;
      if (!def.allowInEditors && isInsideEditor(e.target)) return;
      e.preventDefault();
      e.stopPropagation();
      def.handler(e);
      return;
    }
  };
  // Capture phase: runs before component-level handlers, so pages cannot accidentally swallow it.
  target.addEventListener('keydown', s.listener, { capture: true });
  s.installed = true;
}

export function uninstallShortcutManager(target: Window = window): void {
  const s = state();
  if (s.listener) target.removeEventListener('keydown', s.listener, { capture: true });
  s.installed = false;
  s.listener = undefined;
}

/** Registers (or replaces) a shortcut. Returns an unregister function. */
export function registerShortcut(def: ShortcutDef): () => void {
  const s = state();
  s.registry.set(def.id, def);
  return () => {
    if (s.registry.get(def.id) === def) s.registry.delete(def.id);
  };
}

export function listShortcuts(): ShortcutDef[] {
  return [...state().registry.values()];
}
