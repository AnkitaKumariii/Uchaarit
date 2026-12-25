import { type Role, ROLES } from './roles'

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
