# Reporting and Analytics

## Contents
1. Report inventory first
2. Report definition schema
3. Report page layout
4. Filters
5. Drill-down
6. Export to Excel and PDF
7. Consistency rules
8. Tests

## 1. Report inventory first

List each report from the requirement in `docs/analysis/project-analysis.md` §Reports: name, audience roles, question it answers, dimensions, measures, filters, default period, export formats, source section. If the requirement names no reports, derive a minimal set from role KPIs (e.g. volume by month, status distribution, SLA compliance, ageing, unit-wise performance) and list them as Assumptions.

## 2. Report definition schema

Reports are declared, then rendered by one generic `ReportPage`:

```ts
export interface ReportDef<R> {
  key: PageKey;                    // permission key, e.g. 'reportSlaCompliance'
  title: string; description: string;
  roles: RoleId[];
  source: () => R[];               // scoped merged dataset (role data scope applied)
  filters: FilterDef[];            // dateRange, department, status, category, role...
  kpis: Array<{ label: string; compute: (rows: R[]) => number | string; format?: 'int' | 'pct' | 'inr' | 'days' }>;
  charts: Array<{ type: 'bar' | 'line' | 'area' | 'donut' | 'stackedBar' | 'groupedBar'; title: string; series: (rows: R[]) => ChartDatum[]; drill: (d: ChartDatum) => Record<string, string> }>;
  table: { columns: ColumnDef<R>[]; defaultSort: string };
  export: { excel: boolean; pdf: boolean; fileName: (f: FilterState) => string };
}
```

KPIs, charts and table all compute from the same filtered rows, so they always agree.

## 3. Report page layout

1. Header: title, description, last refreshed timestamp, Export menu (permission-gated).
2. Filter bar (one row; overflow into "More filters" drawer). Applied filters shown as removable chips.
3. KPI strip (3–5).
4. Charts grid (1–3 charts with a business question each; chart choice per enterprise-ui-ux.md §4 and the `dataviz` skill if installed).
5. Detail table (shared DataTable) with search, sort, pagination.
6. Reports index page `/reports`: cards grouped by audience, each with description and last-used filters.

## 4. Filters

- Date range presets: Today, Last 7 days, This month, Last month, This quarter, Financial year (Apr–Mar for India), Custom.
- Role, department, district, status, category — options from masters, multi-select.
- Filters live in the URL (`?from=&to=&dept=`) so a dashboard KPI can deep-link into a pre-filtered report.
- Role scope is applied before filters and cannot be widened by the user.

## 5. Drill-down

- Clicking a chart mark adds its dimension as a filter (chip appears) and scrolls to the table — or navigates to the transactional list pre-filtered, configured per chart.
- Clicking a table row opens the record detail.
- Breadcrumb of drill steps with "Reset drill".

## 6. Export to Excel and PDF

Both dynamically imported on click.

```ts
export async function exportExcel(def, rows, filters) {
  const XLSX = await import('xlsx');
  const data = rows.map(r => Object.fromEntries(def.table.columns.map(c => [c.header, c.exportValue?.(r) ?? c.accessor(r)])));
  const ws = XLSX.utils.json_to_sheet(data);
  ws['!cols'] = def.table.columns.map(c => ({ wch: c.exportWidth ?? 18 }));
  const wb = XLSX.utils.book_new();
  XLSX.utils.book_append_sheet(wb, ws, 'Data');
  XLSX.utils.book_append_sheet(wb, XLSX.utils.aoa_to_sheet(describeFilters(filters)), 'Filters');
  XLSX.writeFile(wb, def.export.fileName(filters) + '.xlsx');
}

export async function exportPdf(def, rows, filters, kpis) {
  const { jsPDF } = await import('jspdf'); const autoTable = (await import('jspdf-autotable')).default;
  const doc = new jsPDF({ orientation: def.table.columns.length > 6 ? 'landscape' : 'portrait' });
  doc.setFontSize(14); doc.text(def.title, 14, 16);
  doc.setFontSize(9); doc.text(`${describeFiltersInline(filters)} · Generated ${formatDateTime(new Date())}`, 14, 22);
  autoTable(doc, { startY: 28, head: [def.table.columns.map(c => c.header)], body: rows.map(r => def.table.columns.map(c => String(c.exportValue?.(r) ?? c.accessor(r)))) , styles: { fontSize: 8 } });
  doc.save(def.export.fileName(filters) + '.pdf');
}
```

- Export the **filtered** rows (all pages, not just the visible page) and state the filters in the file.
- Numbers exported as numbers (not formatted strings) in Excel; dates as ISO or real dates.
- PDF fonts: jsPDF's default fonts cannot render Devanagari/Gujarati or ₹; for regional scripts embed a Noto font (`addFileToVFS` + `addFont`) or export "INR" text.
- Toast `loading` → `success` "Report exported"; audit entry `EXPORT`.

## 7. Consistency rules

- Every figure traceable: a KPI's tooltip states its definition ("Disposed within SLA ÷ total disposed, selected period").
- Report totals equal dashboard totals for the same scope and period (unit test).
- No figures that the data model cannot produce.

## 8. Tests

- Unit: each KPI compute against a fixture; filter → row count; drill adds filter.
- Integration: dashboard KPI link opens report with matching total.
- E2E: export Excel → file downloaded (Playwright `waitForEvent('download')`) → parse with xlsx → row count equals table count.
