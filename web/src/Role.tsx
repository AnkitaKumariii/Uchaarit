// The server has the same list, in server/interview.py.
const ROLES = [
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

export function RolePicker({ onPick, onBack }: { onPick: (role: Role) => void; onBack: () => void }) {
  return (
    <section className="roles">
      <h2 id="roles">Which job is the interview for?</h2>
      <nav aria-labelledby="roles">
        {ROLES.map(({ role, name }) => (
          <button key={role} onClick={() => onPick(role)}>
            {name}
          </button>
        ))}
      </nav>
      <button className="quiet" onClick={onBack}>
        Back
      </button>
    </section>
  )
}
