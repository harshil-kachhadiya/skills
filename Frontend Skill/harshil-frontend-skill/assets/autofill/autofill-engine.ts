/**
 * Alt+Z demo-data autofill engine.
 *
 * Press 1: fills the focused field (or, if nothing is focused, the first empty field) and moves focus
 * to the next empty field. Each further press fills the focused field, so a whole form completes by
 * repeating Alt+Z. Alt+Shift+Z replaces the value of the focused field.
 *
 * Scope: the focused field's form / [data-autofill-scope]; else the top-most open modal; else <main>.
 * Custom controls (searchable select, date picker, file dropzone) opt in via registerAutofillAdapter().
 */
import { classify, type FieldInfo } from './field-classifier';
import { generate, newGenContext, type GenContext, type Rand } from './generators';
import { checkBox, chooseRadio, setFile, setSelectValue, setTextValue } from './value-setter';

export type NotifyLevel = 'success' | 'info' | 'warning';
export type Notify = (level: NotifyLevel, message: string, el?: HTMLElement) => void;

export interface AutofillAdapter {
  label?: string;
  isFilled(): boolean;
  /** Return the human-readable value written, or false if it could not be filled. */
  fill(g: GenContext): string | false | Promise<string | false>;
}

export interface RunResult {
  status: 'filled' | 'already-filled' | 'complete' | 'not-fillable' | 'disabled' | 'no-scope';
  label?: string;
  value?: string;
}

const FIELD_SELECTOR = 'input, select, textarea, [data-autofill-control]';
const NON_DATA_INPUT_TYPES = new Set(['hidden', 'submit', 'button', 'reset', 'image', 'color']);
/** Time to wait for a dependent field's options to load after its parent changed (ms). */
const DEPENDENT_OPTIONS_TIMEOUT_MS = 1500;
/** Attempts to regenerate a value that fails native constraint validation (e.g. custom pattern). */
const MAX_VALIDITY_RETRIES = 3;

const adapters = new WeakMap<HTMLElement, AutofillAdapter>();
const genContexts = new WeakMap<Element, GenContext>();
const touchedCheckboxes = new WeakSet<HTMLInputElement>();

export function registerAutofillAdapter(el: HTMLElement, adapter: AutofillAdapter): () => void {
  el.setAttribute('data-autofill-control', el.getAttribute('data-autofill-control') || 'custom');
  adapters.set(el, adapter);
  return () => adapters.delete(el);
}

function isHiddenByAncestors(el: Element): boolean {
  for (let n: Element | null = el; n; n = n.parentElement) {
    if (n.hasAttribute('hidden') || n.getAttribute('aria-hidden') === 'true' || n.hasAttribute('inert')) return true;
    const cs = n.ownerDocument.defaultView?.getComputedStyle(n);
    if (cs && (cs.display === 'none' || cs.visibility === 'hidden')) return true;
  }
  return false;
}

export function isEligible(el: HTMLElement): boolean {
  if (el.closest('[data-autofill="off"]')) return false;
  if (adapters.has(el)) return !isHiddenByAncestors(el) && el.getAttribute('aria-disabled') !== 'true';
  if (el instanceof HTMLInputElement && NON_DATA_INPUT_TYPES.has(el.type)) return false;
  if (!(el instanceof HTMLInputElement || el instanceof HTMLSelectElement || el instanceof HTMLTextAreaElement)) return false;
  if (el.matches(':disabled') || el.getAttribute('aria-disabled') === 'true') return false;
  if ((el instanceof HTMLInputElement || el instanceof HTMLTextAreaElement) && el.readOnly) return false;
  return !isHiddenByAncestors(el);
}

function radioGroup(el: HTMLInputElement, scope: Element): HTMLInputElement[] {
  if (!el.name) return [el];
  return [...scope.querySelectorAll<HTMLInputElement>(`input[type="radio"][name="${CSS.escape(el.name)}"]`)];
}

function checkboxGroup(el: HTMLInputElement, scope: Element): HTMLInputElement[] {
  if (!el.name) return [el];
  const g = [...scope.querySelectorAll<HTMLInputElement>(`input[type="checkbox"][name="${CSS.escape(el.name)}"]`)];
  return g.length ? g : [el];
}

export function isFilled(el: HTMLElement, scope: Element): boolean {
  const a = adapters.get(el);
  if (a) return a.isFilled();
  if (el instanceof HTMLInputElement) {
    if (el.type === 'radio') return radioGroup(el, scope).some((r) => r.checked);
    if (el.type === 'checkbox') return checkboxGroup(el, scope).some((c) => c.checked || touchedCheckboxes.has(c));
    if (el.type === 'file') return (el.files?.length ?? 0) > 0;
  }
  if (el instanceof HTMLSelectElement) return el.multiple ? el.selectedOptions.length > 0 : el.value !== '';
  return ((el as HTMLInputElement).value ?? '').trim() !== '';
}

/** A select with only placeholder options is waiting for its parent field (e.g. District after State). */
function isReady(el: HTMLElement, scope: Element): boolean {
  const dependsOn = el.getAttribute('data-autofill-depends');
  if (dependsOn) {
    const parent = scope.querySelector<HTMLElement>(`[name="${CSS.escape(dependsOn)}"], #${CSS.escape(dependsOn)}`);
    if (parent && !isFilled(parent, scope)) return false;
  }
  if (el instanceof HTMLSelectElement) return [...el.options].some((o) => !o.disabled && o.value !== '');
  return true;
}

export function resolveScope(doc: Document, active: Element | null): Element | null {
  const fromField = active?.closest('[data-autofill-scope], form');
  if (fromField) return fromField;
  const modals = doc.querySelectorAll('[role="dialog"][aria-modal="true"], dialog[open]');
  if (modals.length) {
    const top = modals[modals.length - 1];
    return active && top.contains(active) ? top : top.querySelector('form, [data-autofill-scope]') ?? top;
  }
  return doc.querySelector('main') ?? doc.body;
}

/** Eligible fields in DOM order, one entry per radio/checkbox group. */
export function eligibleFields(scope: Element): HTMLElement[] {
  const seenGroups = new Set<string>();
  const out: HTMLElement[] = [];
  scope.querySelectorAll<HTMLElement>(FIELD_SELECTOR).forEach((el) => {
    if (!isEligible(el)) return;
    if (el instanceof HTMLInputElement && (el.type === 'radio' || el.type === 'checkbox') && el.name) {
      const key = `${el.type}:${el.name}`;
      if (seenGroups.has(key)) return;
      seenGroups.add(key);
    }
    // A native control inside a custom adapter control belongs to the adapter.
    const host = el.parentElement?.closest('[data-autofill-control]') as HTMLElement | null;
    if (host && adapters.has(host)) return;
    out.push(el);
  });
  return out;
}

function waitForOptions(el: HTMLSelectElement): Promise<boolean> {
  return new Promise((resolve) => {
    if ([...el.options].some((o) => o.value !== '')) return resolve(true);
    const obs = new MutationObserver(() => {
      if ([...el.options].some((o) => o.value !== '')) { obs.disconnect(); resolve(true); }
    });
    obs.observe(el, { childList: true, subtree: true });
    setTimeout(() => { obs.disconnect(); resolve(false); }, DEPENDENT_OPTIONS_TIMEOUT_MS);
  });
}

function pairedStartValue(scope: Element): string | undefined {
  for (const el of eligibleFields(scope)) {
    if (el instanceof HTMLInputElement && classify(el).kind === 'startDate' && el.value) return el.value;
  }
  return undefined;
}

async function fillOne(el: HTMLElement, scope: Element, g: GenContext): Promise<string | false> {
  const adapter = adapters.get(el);
  if (adapter) return adapter.fill(g);

  if (el instanceof HTMLSelectElement) {
    if (!isReady(el, scope) && !(await waitForOptions(el))) return false;
    return setSelectValue(el, g.rand) ?? false;
  }
  if (el instanceof HTMLInputElement && el.type === 'radio') {
    return chooseRadio(radioGroup(el, scope), g.rand)?.value ?? false;
  }
  if (el instanceof HTMLInputElement && el.type === 'checkbox') {
    const group = checkboxGroup(el, scope).filter((c) => !c.disabled);
    // Single checkbox (consent/declaration): tick it. Group: tick 1-2 options for a realistic multi-choice.
    const toTick = group.length === 1 ? group : [...group].sort(() => g.rand() - 0.5).slice(0, 1 + Math.floor(g.rand() * 2));
    toTick.forEach(checkBox);
    group.forEach((c) => touchedCheckboxes.add(c));
    return toTick.length ? 'checked' : false;
  }
  if (el instanceof HTMLInputElement && el.type === 'file') return setFile(el);

  const info: FieldInfo = classify(el);
  if (info.kind === 'otp' && !generate(info, g)) return false; // no demo OTP configured → leave for user
  g.pairedStart = info.kind === 'endDate' ? pairedStartValue(scope) : undefined;
  const target = el as HTMLInputElement | HTMLTextAreaElement;
  for (let attempt = 0; attempt < MAX_VALIDITY_RETRIES; attempt++) {
    const value = generate(info, g);
    setTextValue(target, value);
    if (typeof target.checkValidity !== 'function' || target.checkValidity()) return value;
  }
  setTextValue(target, '');
  return false;
}

export interface EngineOptions {
  /** Engine runs only when this returns true. Wire to isDemo(). */
  enabled: () => boolean;
  notify: Notify;
  rand?: Rand;
  today?: () => Date;
  doc?: Document;
}

export function createAutofillEngine(opts: EngineOptions) {
  const doc = opts.doc ?? document;
  const rand = opts.rand ?? Math.random;

  function contextFor(scope: Element): GenContext {
    let g = genContexts.get(scope);
    if (!g) { g = newGenContext(rand, opts.today?.() ?? new Date()); genContexts.set(scope, g); }
    return g;
  }

  function focusNextEmpty(scope: Element, after: HTMLElement | null): void {
    const fields = eligibleFields(scope);
    const start = after ? fields.indexOf(after) + 1 : 0;
    const next = [...fields.slice(start), ...fields.slice(0, Math.max(start - 1, 0))].find((f) => !isFilled(f, scope));
    next?.focus();
  }

  async function run(opt: { overwrite?: boolean } = {}): Promise<RunResult> {
    if (!opts.enabled()) return { status: 'disabled' };
    let active = doc.activeElement as HTMLElement | null;
    // Focus inside a custom control (e.g. the text box of a searchable select) → the control itself.
    const host = active?.closest('[data-autofill-control]') as HTMLElement | null;
    if (host && adapters.has(host)) active = host;
    const scope = resolveScope(doc, active);
    if (!scope) return { status: 'no-scope' };
    const g = contextFor(scope);

    const activeIsField = !!active && active !== doc.body && active.matches(FIELD_SELECTOR) && scope.contains(active);
    let target: HTMLElement | undefined;

    if (activeIsField) {
      // Focused field always wins; never fill a different field behind the user's back.
      if (!isEligible(active!)) {
        const label = classify(active!).label;
        opts.notify('warning', `"${label}" is read-only or disabled and cannot be autofilled.`, active!);
        return { status: 'not-fillable', label };
      }
      if (isFilled(active!, scope) && !opt.overwrite) {
        if (!eligibleFields(scope).some((f) => !isFilled(f, scope))) {
          opts.notify('info', 'All fields in this form are already filled.');
          return { status: 'complete' };
        }
        const label = classify(active!).label;
        opts.notify('info', `"${label}" already has a value. Press Alt+Shift+Z to replace it.`, active!);
        return { status: 'already-filled', label };
      }
      target = active!;
    } else {
      const fields = eligibleFields(scope).filter((f) => !isFilled(f, scope));
      target = fields.find((f) => isReady(f, scope)) ?? fields[0];
      if (!target) {
        opts.notify('info', 'All fields in this form are already filled.');
        return { status: 'complete' };
      }
    }

    const label = adapters.get(target)?.label ?? classify(target).label;
    if (opt.overwrite && target instanceof HTMLInputElement && target.type === 'checkbox') touchedCheckboxes.delete(target);
    const value = await fillOne(target, scope, g);
    if (value === false) {
      opts.notify('warning', `Could not autofill "${label}". Please fill it manually.`, target);
      return { status: 'not-fillable', label };
    }
    opts.notify('success', `Filled "${label}"`, target);
    focusNextEmpty(scope, target);
    return { status: 'filled', label, value };
  }

  return { run };
}
