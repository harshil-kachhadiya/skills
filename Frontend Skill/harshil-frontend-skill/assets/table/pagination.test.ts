import { describe, expect, it } from 'vitest';
import { clampPage, getPageItems, parseGoToPage } from './pagination';

const render = (cur: number, total: number) =>
  getPageItems(cur, total).map((i) => (i.type === 'ellipsis' ? '…' : i.current ? `[${i.page}]` : String(i.page))).join(' ');

describe('getPageItems', () => {
  it('matches the required pattern in the middle', () => expect(render(5, 12)).toBe('1 … 4 [5] 6 … 12'));
  it('no ellipsis when all pages fit', () => expect(render(3, 7)).toBe('1 2 [3] 4 5 6 7'));
  it('near the start', () => expect(render(2, 12)).toBe('1 [2] 3 … 12'));
  it('near the end', () => expect(render(11, 12)).toBe('1 … 10 [11] 12'));
  it('never shows an ellipsis hiding a single page', () => {
    expect(render(4, 12)).toBe('1 2 3 [4] 5 … 12');
    expect(render(9, 12)).toBe('1 … 8 [9] 10 11 12');
  });
  it('handles one page and out-of-range input', () => {
    expect(render(1, 1)).toBe('[1]');
    expect(render(99, 12)).toBe('1 … 11 [12]');
    expect(render(0, 0)).toBe('[1]');
  });
});

describe('go to page and clamping', () => {
  it('parses only valid pages', () => {
    expect(parseGoToPage('5', 12)).toBe(5);
    expect(parseGoToPage(' 12 ', 12)).toBe(12);
    expect(parseGoToPage('0', 12)).toBeNull();
    expect(parseGoToPage('13', 12)).toBeNull();
    expect(parseGoToPage('2.5', 12)).toBeNull();
    expect(parseGoToPage('abc', 12)).toBeNull();
  });
  it('clamps after filtering', () => {
    expect(clampPage(8, 25, 10)).toBe(3);
    expect(clampPage(2, 0, 10)).toBe(1);
  });
});
