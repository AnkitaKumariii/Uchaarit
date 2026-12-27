const RADIUS = 54
const AROUND = 2 * Math.PI * RADIUS

/** The seconds left, in a ring that empties. */
export function Ring({ left, of, nearly }: { left: number; of: number; nearly: boolean }) {
  return (
    <div className="ring" role="timer" aria-label={`${left} seconds left`} data-nearly={nearly}>
      <svg viewBox="0 0 120 120" aria-hidden="true">
        <circle cx="60" cy="60" r={RADIUS} />
        <circle cx="60" cy="60" r={RADIUS} strokeDasharray={AROUND} strokeDashoffset={AROUND * (1 - Math.min(1, left / of))} />
      </svg>
      <p className="clock">{left}</p>
      <p className="small">seconds</p>
    </div>
  )
}
