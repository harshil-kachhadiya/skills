/**
 * Realistic value generation per FieldKind, respecting HTML constraints.
 * Default pools target an Indian deployment; projects override or extend them with registerPools()
 * using the SAME pools as the seed data (src/data/generators/pools) so autofilled values look native.
 */
import type { FieldInfo, FieldKind } from './field-classifier';

export type Rand = () => number;
export interface Pools {
  firstNames: string[]; lastNames: string[]; cities: Array<{ city: string; district: string; state: string; pin: string }>;
  streets: string[]; organisations: string[]; designations: string[]; departments: string[];
  emailDomain: string;
  /** context ("grievance", "claim", "training") → realistic subjects / descriptions / remarks */
  subjects: Record<string, string[]>; descriptions: Record<string, string[]>; remarks: Record<string, string[]>; reasons: Record<string, string[]>;
  /** context → [min, max] amount range in whole currency units */
  amountRanges: Record<string, [number, number]>;
  /** Demo OTP, injected from config/demo.config.ts at app start. Empty = OTP fields are left for the user. */
  demoOtp: string;
}

export const DEFAULT_POOLS: Pools = {
  firstNames: ['Aarav', 'Diya', 'Hetal', 'Nirav', 'Priyanka', 'Rakesh', 'Kavya', 'Jignesh', 'Ananya', 'Vikram', 'Meera', 'Harsh', 'Sneha', 'Rohan', 'Pooja', 'Imran', 'Farah', 'Gurpreet', 'Lakshmi', 'Arjun'],
  lastNames: ['Patel', 'Shah', 'Desai', 'Mehta', 'Joshi', 'Trivedi', 'Parmar', 'Chauhan', 'Iyer', 'Nair', 'Reddy', 'Sharma', 'Verma', 'Khan', 'Singh', 'Bhatt', 'Solanki', 'Rao'],
  cities: [
    { city: 'Ahmedabad', district: 'Ahmedabad', state: 'Gujarat', pin: '380015' },
    { city: 'Gandhinagar', district: 'Gandhinagar', state: 'Gujarat', pin: '382010' },
    { city: 'Vadodara', district: 'Vadodara', state: 'Gujarat', pin: '390007' },
    { city: 'Surat', district: 'Surat', state: 'Gujarat', pin: '395007' },
    { city: 'Rajkot', district: 'Rajkot', state: 'Gujarat', pin: '360005' },
    { city: 'Mehsana', district: 'Mehsana', state: 'Gujarat', pin: '384002' },
    { city: 'Pune', district: 'Pune', state: 'Maharashtra', pin: '411004' },
    { city: 'Jaipur', district: 'Jaipur', state: 'Rajasthan', pin: '302017' },
  ],
  streets: ['12, Shivalik Residency, Satellite Road', 'B-404, Shyam Complex, Near Gurukul', '7, Sardar Patel Nagar, Navrangpura', 'Plot 88, GIDC Estate, Sector 25', '21, Laxmi Society, Alkapuri', 'C-17, Sun Valley Apartments, Bopal'],
  organisations: ['District Civil Hospital', 'Gujarat Industrial Development Corporation', 'Sardar Patel Institute of Public Administration', 'Gujarat Informatics Ltd', 'Regional Transport Office', 'Municipal Corporation Health Department'],
  designations: ['Section Officer', 'Deputy Director', 'Assistant Engineer', 'Medical Officer', 'Training Coordinator', 'Accounts Officer', 'Nodal Officer', 'Programme Manager'],
  departments: ['Health & Family Welfare', 'Revenue', 'Urban Development', 'Education', 'Finance', 'Human Resources'],
  emailDomain: 'example.gov.in',
  subjects: {
    default: ['Delay in processing of submitted application', 'Request for correction in issued certificate', 'Clarification required on eligibility criteria'],
  },
  descriptions: {
    default: [
      'The application was submitted on the portal along with all required documents. The status has not changed for more than three weeks and no communication has been received. Kindly look into the matter and update the expected timeline.',
      'There is a mismatch between the details entered and the details printed on the issued document. The correct details are available in the attached proof. Request correction at the earliest.',
    ],
  },
  remarks: { default: ['Verified the submitted documents; details are in order.', 'Forwarded with relevant records for necessary action.', 'Discussed with the applicant over phone; matter clarified.'] },
  reasons: { default: ['Supporting documents are incomplete; the address proof is not legible.', 'Request falls outside the jurisdiction of this office as per the applicable rules.'] },
  amountRanges: { default: [1500, 250000] },
  demoOtp: '',
};

let pools: Pools = DEFAULT_POOLS;
export function registerPools(partial: Partial<Pools>): void {
  pools = { ...pools, ...partial };
}
export function currentPools(): Pools { return pools; }

const pick = <T>(arr: readonly T[], r: Rand): T => arr[Math.floor(r() * arr.length)];
const int = (min: number, max: number, r: Rand) => Math.floor(min + r() * (max - min + 1));
const pad = (n: number, w = 2) => String(n).padStart(w, '0');
const ctxPick = (map: Record<string, string[]>, ctx: string, r: Rand) => pick(map[ctx] ?? map.default ?? [''], r);

export const isoDate = (d: Date) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
const parseIso = (s?: string) => (s ? new Date(`${s.slice(0, 10)}T00:00:00`) : undefined);
const addDays = (d: Date, n: number) => { const x = new Date(d); x.setDate(x.getDate() + n); return x; };

/** Clamp a date to [min, max] from the field's attributes. */
function clampDate(d: Date, f: FieldInfo): Date {
  const min = parseIso(f.min); const max = parseIso(f.max);
  if (min && d < min) return min;
  if (max && d > max) return max;
  return d;
}

function fitLength(s: string, f: FieldInfo): string {
  let v = s;
  if (f.maxLength !== undefined && v.length > f.maxLength) v = v.slice(0, f.maxLength).trimEnd();
  if (f.minLength !== undefined && v.length < f.minLength) {
    const filler = ' Additional details are available in the attached documents.';
    while (v.length < f.minLength) v += filler;
    if (f.maxLength !== undefined) v = v.slice(0, f.maxLength);
  }
  return v;
}

function numberInRange(f: FieldInfo, fallback: [number, number], r: Rand): string {
  const min = f.min !== undefined ? Number(f.min) : fallback[0];
  const max = f.max !== undefined ? Number(f.max) : Math.max(fallback[1], min);
  const step = f.step && f.step !== 'any' ? Number(f.step) : 1;
  const steps = Math.floor((max - min) / step);
  const v = min + int(0, Math.max(steps, 0), r) * step;
  const decimals = (String(step).split('.')[1] || '').length;
  return v.toFixed(decimals);
}

export interface GenContext {
  rand: Rand;
  /** Value of the paired start-date field in the same scope, used for end dates. */
  pairedStart?: string;
  /** Already generated person in this form, so name / email / first+last stay consistent. */
  person: { first: string; last: string };
  place: Pools['cities'][number];
  today: Date;
}

export function newGenContext(rand: Rand = Math.random, today = new Date()): GenContext {
  return { rand, today, person: { first: pick(pools.firstNames, rand), last: pick(pools.lastNames, rand) }, place: pick(pools.cities, rand) };
}

export function generate(f: FieldInfo, g: GenContext): string {
  const r = g.rand; const p = g.person; const ctx = f.context;
  const k: FieldKind = f.kind;
  let v: string;
  switch (k) {
    case 'fullName': v = `${p.first} ${p.last}`; break;
    case 'firstName': v = p.first; break;
    case 'lastName': v = p.last; break;
    case 'email': v = `${p.first}.${p.last}${int(1, 99, r)}@${pools.emailDomain}`.toLowerCase(); break;
    case 'phone': {
      // Plain 10 digits when the field constrains length/pattern; otherwise formatted with country code.
      const digits = `${pick(['98', '97', '94', '90', '81', '70'], r)}${int(10000000, 99999999, r)}`;
      const strict = f.maxLength === 10 || (f.pattern ?? '').includes('{10}');
      v = strict ? digits : `+91 ${digits.slice(0, 5)} ${digits.slice(5)}`; break;
    }
    case 'password': v = 'Demo@2026Secure'; break;
    case 'otp': v = pools.demoOtp; break; // set via registerPools({ demoOtp: DEMO.otp }) in demo mode only
    case 'addressLine': v = `${pick(pools.streets, r)}, ${g.place.city}`; break;
    case 'city': v = g.place.city; break;
    case 'district': v = g.place.district; break;
    case 'state': v = g.place.state; break;
    case 'pincode': v = g.place.pin; break;
    case 'country': v = 'India'; break;
    case 'organisation': v = `${pick(pools.organisations, r)}, ${g.place.city}`; break;
    case 'designation': v = pick(pools.designations, r); break;
    case 'department': v = pick(pools.departments, r); break;
    case 'employeeId': v = `EMP-${int(10000, 99999, r)}`; break;
    case 'dob': v = isoDate(clampDate(addDays(g.today, -int(23 * 365, 58 * 365, r)), f)); break;
    case 'startDate': v = isoDate(clampDate(addDays(g.today, int(1, 21, r)), f)); break;
    case 'endDate': {
      const base = parseIso(g.pairedStart) ?? addDays(g.today, int(1, 21, r));
      v = isoDate(clampDate(addDays(base, int(1, 30, r)), f)); break;
    }
    case 'date': v = isoDate(clampDate(addDays(g.today, -int(0, 60, r)), f)); break;
    case 'datetime': { const d = clampDate(addDays(g.today, int(1, 14, r)), f); v = `${isoDate(d)}T${pad(int(9, 17, r))}:${pick(['00', '15', '30', '45'], r)}`; break; }
    case 'time': v = `${pad(int(9, 17, r))}:${pick(['00', '30'], r)}`; break;
    case 'month': v = isoDate(clampDate(addDays(g.today, -int(0, 180, r)), f)).slice(0, 7); break;
    case 'amount': v = numberInRange(f, pools.amountRanges[ctx] ?? pools.amountRanges.default, r); break;
    case 'quantity': v = numberInRange(f, [1, 40], r); break;
    case 'percentage': v = numberInRange(f, [5, 95], r); break;
    case 'age': v = numberInRange(f, [21, 60], r); break;
    case 'number': v = numberInRange(f, [1, 500], r); break;
    case 'url': v = `https://www.${pools.emailDomain}/services`; break;
    case 'aadhaarMasked': v = `XXXX XXXX ${int(1000, 9999, r)}`; break;
    case 'pan': v = `${'ABCDEFGHJKLMNPQRSTUVWXYZ'[int(0, 23, r)]}${'ABCDEFGHJK'[int(0, 9, r)]}${'ABCDEFGHJK'[int(0, 9, r)]}P${p.last[0].toUpperCase()}${int(1000, 9999, r)}${'ABCDEFGHJK'[int(0, 9, r)]}`; break;
    case 'gstin': v = `24AAACG${int(1000, 9999, r)}K1Z${int(1, 9, r)}`; break;
    case 'ifsc': v = `${pick(['SBIN', 'BARB', 'HDFC', 'ICIC'], r)}0${int(100000, 999999, r)}`; break;
    case 'referenceNo': v = `REF/${g.today.getFullYear()}/${int(10000, 99999, r)}`; break;
    case 'subject': v = ctxPick(pools.subjects, ctx, r); break;
    case 'description': v = ctxPick(pools.descriptions, ctx, r); break;
    case 'remarks': v = ctxPick(pools.remarks, ctx, r); break;
    case 'reason': v = ctxPick(pools.reasons, ctx, r); break;
    case 'search': v = g.place.city; break;
    default: v = f.control === 'textarea' ? ctxPick(pools.descriptions, ctx, r) : ctxPick(pools.subjects, ctx, r);
  }
  if (f.control === 'number') return v.replace(/[^\d.-]/g, '') || numberInRange(f, [1, 100], r);
  return fitLength(v, f);
}
