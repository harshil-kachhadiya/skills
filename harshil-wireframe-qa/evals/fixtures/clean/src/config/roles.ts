export const ROLES = {
  officer: { id: 'officer', label: 'Officer', home: 'dashboard' },
  supervisor: { id: 'supervisor', label: 'Supervisor', home: 'dashboard' },
  citizen: { id: 'citizen', label: 'Citizen', home: 'publicTrack' },
} as const;
export type RoleId = keyof typeof ROLES;
