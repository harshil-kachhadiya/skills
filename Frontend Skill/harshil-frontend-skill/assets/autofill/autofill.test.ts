// @vitest-environment jsdom
/**
 * Keyboard-shortcut and autofill behaviour tests. Copy next to the engine in the project
 * (tests/unit/autofill.test.ts) and adjust import paths.
 */
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { createAutofillEngine, registerAutofillAdapter } from './autofill-engine';
import { classify } from './field-classifier';
import { installAutofill } from './index';
import { listShortcuts, uninstallShortcutManager } from './shortcut-manager';
import { registerPools } from './generators';

if (!(globalThis as any).CSS?.escape) (globalThis as any).CSS = { escape: (s: string) => s.replace(/[^a-zA-Z0-9_-]/g, (c) => `\\${c}`) };

/** Deterministic PRNG so expectations are stable. */
const seeded = (s = 42) => () => { s = (s * 16807) % 2147483647; return (s - 1) / 2147483646; };
const notify = vi.fn();
const engine = () => createAutofillEngine({ enabled: () => true, notify, rand: seeded(), today: () => new Date('2026-12-09T10:00:00') });
const press = (shift = false) => document.activeElement!.dispatchEvent(new KeyboardEvent('keydown', { code: 'KeyZ', key: 'z', altKey: true, shiftKey: shift, bubbles: true }));

const FORM = `
<main>
  <form id="f" data-autofill-context="grievance">
    <label for="name">Full Name *</label><input id="name" name="fullName" required />
    <label for="email">Email</label><input id="email" type="email" name="email" />
    <label for="mobile">Mobile Number</label><input id="mobile" name="mobile" maxlength="10" pattern="[6-9][0-9]{9}" />
    <label for="dept">Department</label>
    <select id="dept" name="dept"><option value="">Select</option><option value="D1">Revenue</option><option value="D2">Health</option></select>
    <label for="from">Start Date</label><input id="from" type="date" name="startDate" min="2026-12-01" />
    <label for="to">End Date</label><input id="to" type="date" name="endDate" />
    <label for="amt">Claim Amount (INR)</label><input id="amt" type="number" name="amount" min="1000" max="5000" step="100" />
    <fieldset><legend>Priority</legend>
      <label><input type="radio" name="priority" value="Low" />Low</label>
      <label><input type="radio" name="priority" value="High" />High</label>
    </fieldset>
    <label for="ro">Reference</label><input id="ro" name="ref" readonly value="" />
    <label for="dis">Locked</label><input id="dis" name="locked" disabled />
    <label for="desc">Grievance Details</label><textarea id="desc" name="description" minlength="40" maxlength="300"></textarea>
    <label><input type="checkbox" name="declaration" required />I declare the information is correct</label>
    <button type="submit">Submit</button>
  </form>
</main>`;

beforeEach(() => { document.body.innerHTML = FORM; notify.mockReset(); });

describe('field classifier', () => {
  it('classifies by label text, type and attributes', () => {
    const k = (id: string) => classify(document.getElementById(id)!).kind;
    expect(k('name')).toBe('fullName');
    expect(k('email')).toBe('email');
    expect(k('mobile')).toBe('phone');
    expect(k('from')).toBe('startDate');
    expect(k('to')).toBe('endDate');
    expect(k('amt')).toBe('amount');
    expect(k('desc')).toBe('description');
  });
  it('does not treat "Hospital Name" as a person name', () => {
    document.body.innerHTML = '<label for="h">Hospital Name</label><input id="h" />';
    expect(classify(document.getElementById('h')!).kind).toBe('organisation');
  });
  it('honours explicit data-autofill override', () => {
    document.body.innerHTML = '<input id="x" data-autofill="pincode" aria-label="Something" />';
    expect(classify(document.getElementById('x')!).kind).toBe('pincode');
  });
});

describe('autofill engine', () => {
  it('fills the focused field first, then advances focus to the next empty field', async () => {
    const e = engine();
    (document.getElementById('email') as HTMLInputElement).focus();
    const r = await e.run();
    expect(r.status).toBe('filled');
    expect((document.getElementById('email') as HTMLInputElement).value).toMatch(/^[a-z]+\.[a-z]+\d+@/);
    expect((document.getElementById('name') as HTMLInputElement).value).toBe(''); // did not touch another field
    expect(document.activeElement?.id).toBe('mobile');
  });

  it('never overwrites a focused filled field unless overwrite is requested', async () => {
    const e = engine();
    const name = document.getElementById('name') as HTMLInputElement;
    name.value = 'Hetal Desai'; name.focus();
    expect((await e.run()).status).toBe('already-filled');
    expect(name.value).toBe('Hetal Desai');
    expect((await e.run({ overwrite: true })).status).toBe('filled');
    expect(name.value).not.toBe('Hetal Desai');
  });

  it('completes the whole form by repeated runs and respects every constraint', async () => {
    const e = engine();
    for (let i = 0; i < 20; i++) { const r = await e.run(); if (r.status === 'complete') break; }
    const v = (id: string) => (document.getElementById(id) as HTMLInputElement).value;
    expect(v('name')).toMatch(/^[A-Z][a-z]+ [A-Z][a-z]+$/);
    expect(v('mobile')).toMatch(/^[6-9]\d{9}$/);
    expect(['D1', 'D2']).toContain(v('dept'));
    expect(v('from') >= '2026-12-01').toBe(true);
    expect(v('to') > v('from')).toBe(true);
    const amt = Number(v('amt'));
    expect(amt).toBeGreaterThanOrEqual(1000); expect(amt).toBeLessThanOrEqual(5000); expect(amt % 100).toBe(0);
    expect(document.querySelector<HTMLInputElement>('input[name="priority"]:checked')).not.toBeNull();
    expect(v('desc').length).toBeGreaterThanOrEqual(40); expect(v('desc').length).toBeLessThanOrEqual(300);
    expect(document.querySelector<HTMLInputElement>('input[name="declaration"]')!.checked).toBe(true);
    expect(v('ro')).toBe(''); expect(v('dis')).toBe(''); // read-only and disabled untouched
    expect((document.getElementById('f') as HTMLFormElement).checkValidity()).toBe(true);
    const last = await e.run();
    expect(last.status).toBe('complete');
  });

  it('keeps one consistent person across name and email', async () => {
    const e = engine();
    (document.getElementById('name') as HTMLInputElement).focus();
    await e.run(); await e.run();
    const [first, last] = (document.getElementById('name') as HTMLInputElement).value.toLowerCase().split(' ');
    expect((document.getElementById('email') as HTMLInputElement).value.startsWith(`${first}.${last}`)).toBe(true);
  });

  it('reports a read-only focused field instead of filling something else', async () => {
    const e = engine();
    (document.getElementById('ro') as HTMLInputElement).focus();
    const r = await e.run();
    expect(r.status).toBe('not-fillable');
    expect(notify).toHaveBeenCalledWith('warning', expect.stringContaining('read-only'), expect.anything());
    expect((document.getElementById('name') as HTMLInputElement).value).toBe('');
  });

  it('scopes to the open modal when focus is outside any form', async () => {
    document.body.innerHTML = `${FORM}<div role="dialog" aria-modal="true"><form><label for="r">Reason for rejection</label><textarea id="r" minlength="10"></textarea></form></div>`;
    (document.activeElement as HTMLElement | null)?.blur();
    const r = await engine().run();
    expect(r.status).toBe('filled');
    expect((document.getElementById('r') as HTMLTextAreaElement).value.length).toBeGreaterThan(10);
    expect((document.getElementById('name') as HTMLInputElement).value).toBe('');
  });

  it('waits for a dependent select to receive options', async () => {
    document.body.innerHTML = `<form>
      <label for="s">State</label><select id="s" name="state"><option value="">Select</option><option value="GJ">Gujarat</option></select>
      <label for="d">District</label><select id="d" name="district" data-autofill-depends="state"><option value="">Select</option></select></form>`;
    const s = document.getElementById('s') as HTMLSelectElement;
    const d = document.getElementById('d') as HTMLSelectElement;
    s.addEventListener('change', () => setTimeout(() => { d.innerHTML = '<option value="">Select</option><option value="AHD">Ahmedabad</option>'; }, 50));
    const e = engine();
    await e.run();                  // fills State, focus moves to District
    expect(s.value).toBe('GJ');
    const r = await e.run();        // District options arrive after 50 ms
    expect(r.status).toBe('filled');
    expect(d.value).toBe('AHD');
  });

  it('uses a registered adapter for custom controls', async () => {
    document.body.innerHTML = '<form><div id="combo" tabindex="0"><input id="inner" /></div></form>';
    let selected = '';
    registerAutofillAdapter(document.getElementById('combo')!, { label: 'Hospital', isFilled: () => !!selected, fill: () => (selected = 'District Civil Hospital, Mehsana') });
    (document.getElementById('inner') as HTMLInputElement).focus();
    const r = await engine().run();
    expect(r).toMatchObject({ status: 'filled', label: 'Hospital' });
    expect(selected).toContain('Civil Hospital');
  });

  it('leaves OTP empty unless a demo OTP is configured', async () => {
    document.body.innerHTML = '<form><label for="o">Enter OTP</label><input id="o" autocomplete="one-time-code" /></form>';
    (document.getElementById('o') as HTMLInputElement).focus();
    expect((await engine().run()).status).toBe('not-fillable');
    registerPools({ demoOtp: '000111' });
    (document.getElementById('o') as HTMLInputElement).focus();
    await engine().run();
    expect((document.getElementById('o') as HTMLInputElement).value).toBe('000111');
    registerPools({ demoOtp: '' });
  });

  it('does nothing when disabled (production mode)', async () => {
    const e = createAutofillEngine({ enabled: () => false, notify });
    expect((await e.run()).status).toBe('disabled');
  });
});

describe('shortcut manager', () => {
  it('installs one listener even when installed repeatedly, and Alt+Z fills', async () => {
    uninstallShortcutManager();
    const add = vi.spyOn(window, 'addEventListener');
    const off1 = installAutofill({ enabled: () => true, notify, rand: seeded() });
    const off2 = installAutofill({ enabled: () => true, notify, rand: seeded() });
    expect(add.mock.calls.filter(([t]) => t === 'keydown')).toHaveLength(1);
    expect(listShortcuts().map((s) => s.id).sort()).toEqual(['autofill.fill', 'autofill.replace']);
    (document.getElementById('name') as HTMLInputElement).focus();
    press();
    await new Promise((r) => setTimeout(r, 0));
    expect((document.getElementById('name') as HTMLInputElement).value).not.toBe('');
    off1(); off2(); add.mockRestore();
  });

  it('ignores Alt+Z inside rich-text editors', async () => {
    uninstallShortcutManager();
    const off = installAutofill({ enabled: () => true, notify, rand: seeded() });
    document.body.innerHTML = `${FORM}<div class="ProseMirror" contenteditable="true" tabindex="0" id="ed"></div>`;
    (document.getElementById('ed') as HTMLElement).focus();
    press();
    await new Promise((r) => setTimeout(r, 0));
    expect((document.getElementById('name') as HTMLInputElement).value).toBe('');
    off();
  });
});
