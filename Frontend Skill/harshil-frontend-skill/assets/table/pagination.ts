/**
 * Page-item model for the pattern:  << < 1 … 4 5 6 … 12 > >>  Go to [ ] Go
 * Pure function: the Pagination component renders whatever this returns.
 */
export type PageItem = { type: 'page'; page: number; current: boolean } | { type: 'ellipsis'; key: 'start' | 'end' };

/**
 * Always shows first, last, and current ± siblings. A gap of one page is shown as that page
 * (an ellipsis never hides a single number); a gap of two or more becomes "…".
 * siblings = pages either side of the current page (1 → "4 5 6" around 5).
 */
export function getPageItems(current: number, totalPages: number, siblings = 1): PageItem[] {
  const total = Math.max(1, Math.floor(totalPages));
  const cur = Math.min(Math.max(1, Math.floor(current)), total);
  const page = (p: number): PageItem => ({ type: 'page', page: p, current: p === cur });
  // first + last + current + 2*siblings + 2 ellipsis slots
  const slots = 2 * siblings + 5;
  if (total <= slots) return Array.from({ length: total }, (_, i) => page(i + 1));

  const left = Math.max(cur - siblings, 2);
  const right = Math.min(cur + siblings, total - 1);
  const showStartEllipsis = left > 3;
  const showEndEllipsis = right < total - 2;
  const items: PageItem[] = [page(1)];

  if (showStartEllipsis) items.push({ type: 'ellipsis', key: 'start' });
  else for (let p = 2; p < left; p++) items.push(page(p));

  for (let p = left; p <= right; p++) items.push(page(p));

  if (showEndEllipsis) items.push({ type: 'ellipsis', key: 'end' });
  else for (let p = right + 1; p < total; p++) items.push(page(p));

  items.push(page(total));
  return items;
}

/** Parses the "Go to" input. Returns a valid page or null (component shows inline error, keeps page). */
export function parseGoToPage(input: string, totalPages: number): number | null {
  if (!/^\s*\d+\s*$/.test(input)) return null;
  const n = Number(input);
  return n >= 1 && n <= totalPages ? n : null;
}

/** Keeps the page valid after filters/sort/page-size change shrink the result set. */
export function clampPage(page: number, totalItems: number, pageSize: number): number {
  const pages = Math.max(1, Math.ceil(totalItems / pageSize));
  return Math.min(Math.max(1, page), pages);
}
