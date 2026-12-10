import { Icon } from '@/design-system/icons/Icon';

export default function DashboardPage() {
  return (
    <section>
      <h1>Officer dashboard</h1>
      <img src="/chart.png" alt="Grievances by status" />
      <h2>Recent grievances</h2>
      <button aria-label="Refresh dashboard" onClick={refresh}>
        <Icon name="refresh-cw" />
      </button>
      <label htmlFor="search">Search</label>
      <input id="search" type="text" className="outline-none focus-visible:ring-2" />
      <div role="button" tabIndex={0} onClick={openFilters}>
        Filters
      </div>
    </section>
  );
}
