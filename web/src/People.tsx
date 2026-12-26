/** The first letter of a name, in a circle. */
export function Face({ name }: { name: string }) {
  return (
    <span className="face" data-name={name} aria-hidden="true">
      {name[0]}
    </span>
  )
}

/** Who takes part, and whose turn it is. */
export function People({ names, turn }: { names: readonly string[]; turn: string }) {
  return (
    <ul className="people" aria-label="Who is here">
      {[...names, 'You'].map((name) => (
        <li key={name} aria-current={name === turn}>
          <Face name={name} />
          {name}
        </li>
      ))}
    </ul>
  )
}
