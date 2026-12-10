export const ROLES = {
  officer: { id: 'officer', label: 'Officer', home: 'dashboard' },
  clerk: { id: 'clerk', label: 'Clerk', home: 'dashboard' },
} as const;
export type RoleId = keyof typeof ROLES;
