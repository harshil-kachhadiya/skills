import { Icon } from '@/design-system/icons/Icon';

export default function DashboardPage() {
  return (
    <section>
      <h1>Officer dashboard</h1>
      <img src="/chart.png" />
      <h3>Recent grievances</h3>
      <button onClick={refresh}>
        <Icon name="refresh-cw" />
      </button>
      <input id="search" type="text" className="outline-none" />
      <div onClick={openFilters}>
        Filters
      </div>
    </section>
  );
}
