export const ROUTES = {
  dashboard: { path: '/dashboard', label: 'Dashboard', icon: 'layout-dashboard' },
  masters: { path: '/masters', label: 'Masters', icon: 'building-2' },
  billing: { path: '/billing', label: 'Billing', icon: 'credit-card' },
} as const;
export type PageKey = keyof typeof ROUTES;
