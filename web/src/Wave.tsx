/** A take as bars: how loud the voice was, from start to end. */
export function Wave({ bars = [] }: { bars?: number[] }) {
  return (
    <span className="wave" aria-hidden="true">
      {bars.map((height, i) => (
        <span key={i} style={{ height: `${Math.max(12, Math.round(height * 100))}%` }} />
      ))}
    </span>
  )
}
