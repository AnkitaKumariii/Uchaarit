// The server has the same list, in server/interview.py.
export const ROLES = [
  { role: 'software', name: 'Software developer' },
  { role: 'data', name: 'Data analyst' },
  { role: 'sales', name: 'Sales' },
  { role: 'bank', name: 'Banking' },
  { role: 'support', name: 'Customer support' },
  { role: 'marketing', name: 'Marketing' },
  { role: 'hr', name: 'Human resources' },
  { role: 'accounts', name: 'Accounts and finance' },
  { role: 'teacher', name: 'Teaching' },
  { role: 'any', name: 'Any job' },
] as const

export type Role = (typeof ROLES)[number]['role']
