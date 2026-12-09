/**
 * Writes values into DOM controls in a way React, react-hook-form, Formik, Angular and Vue all observe.
 * React tracks input values through the prototype setter; assigning el.value directly is ignored,
 * so the native setter is called and then real 'input' + 'change' events are dispatched.
 */

function nativeSetter(el: HTMLElement): ((v: string) => void) | undefined {
  const proto = el instanceof HTMLTextAreaElement ? HTMLTextAreaElement.prototype
    : el instanceof HTMLSelectElement ? HTMLSelectElement.prototype
    : HTMLInputElement.prototype;
  const desc = Object.getOwnPropertyDescriptor(proto, 'value');
  return desc?.set ? (v: string) => desc.set!.call(el, v) : undefined;
}

function fire(el: HTMLElement, type: 'input' | 'change' | 'blur') {
  const ev = type === 'blur' ? new FocusEvent('blur', { bubbles: false }) : new Event(type, { bubbles: true });
  el.dispatchEvent(ev);
}

export function setTextValue(el: HTMLInputElement | HTMLTextAreaElement, value: string): void {
  const set = nativeSetter(el);
  if (set) set(value); else el.value = value;
  fire(el, 'input');
  fire(el, 'change');
}

/** Picks a random real option (skips disabled and empty-value placeholder options). Returns chosen label or null. */
export function setSelectValue(el: HTMLSelectElement, rand: () => number): string | null {
  const options = [...el.options].filter((o) => !o.disabled && o.value !== '');
  if (!options.length) return null;
  if (el.multiple) {
    const count = Math.min(options.length, 1 + Math.floor(rand() * Math.min(3, options.length)));
    const shuffled = [...options].sort(() => rand() - 0.5).slice(0, count);
    options.forEach((o) => { o.selected = shuffled.includes(o); });
    fire(el, 'input'); fire(el, 'change');
    return shuffled.map((o) => o.text).join(', ');
  }
  const chosen = options[Math.floor(rand() * options.length)];
  const set = nativeSetter(el);
  if (set) set(chosen.value); else el.value = chosen.value;
  fire(el, 'input'); fire(el, 'change');
  return chosen.text;
}

/** Uses click() so frameworks receive the same events as a real user toggle. */
export function checkBox(el: HTMLInputElement): void {
  if (!el.checked) el.click();
}

export function chooseRadio(group: HTMLInputElement[], rand: () => number): HTMLInputElement | null {
  const enabled = group.filter((r) => !r.disabled);
  if (!enabled.length) return null;
  const chosen = enabled[Math.floor(rand() * enabled.length)];
  chosen.click();
  return chosen;
}

/** Minimal valid files so uploads, previews and size checks behave like real ones. */
const DEMO_FILES: Record<string, { name: string; type: string; bytes: () => BlobPart }> = {
  pdf: { name: 'supporting-document.pdf', type: 'application/pdf', bytes: () => '%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n2 0 obj<</Type/Pages/Count 0/Kids[]>>endobj\ntrailer<</Root 1 0 R>>\n%%EOF' },
  png: { name: 'scanned-proof.png', type: 'image/png', bytes: () => Uint8Array.from(atob('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg=='), (c) => c.charCodeAt(0)) },
  csv: { name: 'participants.csv', type: 'text/csv', bytes: () => 'Name,Email\nHetal Desai,hetal.desai@example.gov.in\n' },
  docx: { name: 'covering-letter.docx', type: 'application/vnd.openxmlformats-officedocument.wordprocessingml.document', bytes: () => 'PK' },
};

function pickDemoFile(accept = ''): (typeof DEMO_FILES)[string] {
  const a = accept.toLowerCase();
  if (!a || a.includes('pdf')) return DEMO_FILES.pdf;
  if (a.includes('image') || a.includes('png') || a.includes('jpg') || a.includes('jpeg')) return DEMO_FILES.png;
  if (a.includes('csv') || a.includes('excel') || a.includes('sheet')) return DEMO_FILES.csv;
  if (a.includes('doc')) return DEMO_FILES.docx;
  return DEMO_FILES.pdf;
}

/** Returns false where the browser does not allow programmatic FileList assignment. */
export function setFile(el: HTMLInputElement): string | false {
  try {
    const spec = pickDemoFile(el.accept);
    const file = new File([spec.bytes()], spec.name, { type: spec.type });
    const dt = new DataTransfer();
    dt.items.add(file);
    el.files = dt.files;
    fire(el, 'input'); fire(el, 'change');
    return spec.name;
  } catch {
    return false;
  }
}
