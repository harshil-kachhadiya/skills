export const ROUTES = {
  dashboard: { path: '/dashboard', label: 'Dashboard', icon: 'layout-dashboard' },
  grievances: { path: '/grievances', label: 'Grievances', icon: 'inbox' },
  masters: { path: '/masters', label: 'Masters', icon: 'building-2' },
} as const;
export type PageKey = keyof typeof ROUTES;
