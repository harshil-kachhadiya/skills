/**
 * Works out what a form field is for, from explicit hints first, then HTML semantics, then text signals.
 * Priority: data-autofill attribute > autocomplete attribute > input type > label/name/placeholder regexes.
 */

export type FieldKind =
  | 'fullName' | 'firstName' | 'lastName' | 'email' | 'phone' | 'password' | 'otp'
  | 'addressLine' | 'city' | 'district' | 'state' | 'pincode' | 'country'
  | 'organisation' | 'designation' | 'department' | 'employeeId'
  | 'dob' | 'date' | 'startDate' | 'endDate' | 'datetime' | 'time' | 'month'
  | 'amount' | 'quantity' | 'percentage' | 'number' | 'age'
  | 'url' | 'aadhaarMasked' | 'pan' | 'gstin' | 'ifsc' | 'referenceNo'
  | 'subject' | 'description' | 'remarks' | 'reason'
  | 'search' | 'text';

export type ControlType =
  | 'text' | 'textarea' | 'number' | 'email' | 'tel' | 'url' | 'password'
  | 'date' | 'datetime-local' | 'time' | 'month' | 'select' | 'select-multiple'
  | 'checkbox' | 'radio' | 'file' | 'range' | 'color' | 'custom' | 'unsupported';

export interface FieldInfo {
  el: HTMLElement;
  control: ControlType;
  kind: FieldKind;
  label: string;
  required: boolean;
  min?: string;
  max?: string;
  step?: string;
  minLength?: number;
  maxLength?: number;
  pattern?: string;
  accept?: string;
  context: string; // data-autofill-context of the nearest form/scope, e.g. "grievance"
}

const AUTOCOMPLETE_MAP: Record<string, FieldKind> = {
  name: 'fullName', 'given-name': 'firstName', 'family-name': 'lastName', email: 'email', tel: 'phone',
  'tel-national': 'phone', 'street-address': 'addressLine', 'address-line1': 'addressLine',
  'address-level2': 'city', 'address-level1': 'state', 'postal-code': 'pincode', country: 'country',
  'country-name': 'country', organization: 'organisation', 'organization-title': 'designation',
  bday: 'dob', 'one-time-code': 'otp', 'new-password': 'password', 'current-password': 'password', url: 'url',
};

/** Ordered: first match wins. Patterns run against "label name id placeholder" lower-cased. */
const TEXT_RULES: Array<[RegExp, FieldKind]> = [
  [/\b(otp|one.?time)\b/, 'otp'],
  [/e-?mail/, 'email'],
  [/(mobile|phone|contact no|whatsapp|\btel\b)/, 'phone'],
  [/(date of birth|\bdob\b|birth ?date)/, 'dob'],
  [/(start|from|commenc|effective) ?date|date ?from/, 'startDate'],
  [/(end|to|till|expiry|completion) ?date|date ?to/, 'endDate'],
  [/first ?name|given ?name/, 'firstName'],
  [/(last|sur|family) ?name/, 'lastName'],
  [/(full ?name|applicant name|citizen name|employee name|participant name|patient name|trainee name|contact person|your name)/, 'fullName'],
  [/(course|program|programme|scheme|project|batch|module|report|page) ?(name|title)/, 'subject'],
  [/(pin ?code|postal|zip)/, 'pincode'],
  [/district/, 'district'],
  [/\bstate\b/, 'state'],
  [/(city|town|village|taluka)/, 'city'],
  [/country/, 'country'],
  [/address/, 'addressLine'],
  [/(company|organi[sz]ation|institution|hospital|vendor|supplier)/, 'organisation'],
  [/(designation|job title|position)/, 'designation'],
  [/department|division/, 'department'],
  [/(employee|staff) ?(id|code|no)/, 'employeeId'],
  [/\bpan\b/, 'pan'],
  [/gstin|gst no/, 'gstin'],
  [/ifsc/, 'ifsc'],
  [/aadhaar|aadhar/, 'aadhaarMasked'],
  [/(reference|ref\.?|ticket|application|invoice|po) ?(no|number|#|id)/, 'referenceNo'],
  [/(amount|cost|price|budget|fee|salary|\brs\.?\b|\binr\b|₹)/, 'amount'],
  [/(percent|%)/, 'percentage'],
  [/\bage\b/, 'age'],
  [/(qty|quantity|count|no\.? of|number of|seats|capacity|hours|days)/, 'quantity'],
  [/(website|url|link)/, 'url'],
  [/(reason|justification|grounds)/, 'reason'],
  [/(remark|comment|note|feedback)/, 'remarks'],
  [/(subject|title|heading|summary)/, 'subject'],
  [/(description|details|explain|grievance|complaint|issue)/, 'description'],
  [/search/, 'search'],
  // Generic "name" last, so "Hospital name" / "Department name" match their specific rules first.
  [/\bname\b/, 'fullName'],
];

export function labelFor(el: HTMLElement): string {
  const parts: string[] = [];
  const aria = el.getAttribute('aria-label');
  if (aria) parts.push(aria);
  const labelledBy = el.getAttribute('aria-labelledby');
  if (labelledBy) {
    labelledBy.split(/\s+/).forEach((id) => {
      const t = el.ownerDocument.getElementById(id)?.textContent;
      if (t) parts.push(t);
    });
  }
  if (el.id) {
    const l = el.ownerDocument.querySelector(`label[for="${CSS.escape(el.id)}"]`);
    if (l?.textContent) parts.push(l.textContent);
  }
  const wrapping = el.closest('label');
  if (wrapping?.textContent) parts.push(wrapping.textContent);
  // Fieldset legend helps radio/checkbox groups ("Gender", "Mode of training").
  const legend = el.closest('fieldset')?.querySelector('legend')?.textContent;
  if (legend) parts.push(legend);
  return parts.join(' ').replace(/\s+/g, ' ').replace(/\*/g, '').trim();
}

export function controlTypeOf(el: HTMLElement): ControlType {
  if (el.hasAttribute('data-autofill-control')) return 'custom';
  if (el instanceof HTMLTextAreaElement) return 'textarea';
  if (el instanceof HTMLSelectElement) return el.multiple ? 'select-multiple' : 'select';
  if (el instanceof HTMLInputElement) {
    const t = (el.getAttribute('type') || 'text').toLowerCase();
    const supported: ControlType[] = ['text', 'number', 'email', 'tel', 'url', 'password', 'date', 'datetime-local', 'time', 'month', 'checkbox', 'radio', 'file', 'range', 'color'];
    if (t === 'search') return 'text';
    return (supported as string[]).includes(t) ? (t as ControlType) : 'unsupported';
  }
  return 'unsupported';
}

export function classify(el: HTMLElement): FieldInfo {
  const control = controlTypeOf(el);
  const label = labelFor(el);
  const input = el as HTMLInputElement;
  const signals = [label, input.name, el.id, input.placeholder].filter(Boolean).join(' ').toLowerCase();
  const scope = el.closest('[data-autofill-context]');

  let kind: FieldKind | undefined = el.getAttribute('data-autofill') as FieldKind | null ?? undefined;
  if (!kind) {
    const ac = (el.getAttribute('autocomplete') || '').toLowerCase().split(/\s+/).pop() || '';
    kind = AUTOCOMPLETE_MAP[ac];
  }
  if (!kind) {
    if (control === 'email') kind = 'email';
    else if (control === 'tel') kind = 'phone';
    else if (control === 'url') kind = 'url';
    else if (control === 'password') kind = 'password';
    else if (control === 'datetime-local') kind = 'datetime';
    else if (control === 'time') kind = 'time';
    else if (control === 'month') kind = 'month';
  }
  if (!kind) kind = TEXT_RULES.find(([re]) => re.test(signals))?.[1];
  if (!kind) kind = control === 'textarea' ? 'description' : control === 'number' ? 'number' : control === 'date' ? 'date' : 'text';
  // A "date" control with a text-derived kind that is not date-like → treat as generic date.
  if (control === 'date' && !['dob', 'date', 'startDate', 'endDate'].includes(kind)) kind = 'date';

  const num = (v: string | null) => (v !== null && v !== '' && Number(v) >= 0 ? Number(v) : undefined);
  return {
    el, control, kind, label: label || input.name || el.id || 'field',
    required: input.required || el.getAttribute('aria-required') === 'true',
    min: input.min || undefined, max: input.max || undefined, step: input.step || undefined,
    minLength: num(el.getAttribute('minlength')), maxLength: num(el.getAttribute('maxlength')),
    pattern: input.pattern || undefined, accept: input.accept || undefined,
    context: scope?.getAttribute('data-autofill-context') || '',
  };
}
