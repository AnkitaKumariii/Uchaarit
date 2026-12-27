import { useEffect, useState } from 'react'
import { soundOf, together } from './shapes'

/** The bars of each take, once they are ready. A take without sound has none. */
export function useWaves(first: string | null | undefined, second: string | null | undefined): number[][] {
  const [waves, setWaves] = useState<number[][]>([])
  useEffect(() => {
    let gone = false
    const load = async (url?: string | null) => (url ? soundOf(url) : new Int16Array())
    Promise.all([load(first), load(second)]).then(
      (sounds) => {
        const bars = together(sounds)
        if (!gone) setWaves(sounds.map((sound, i) => (sound.length ? bars[i] : [])))
      },
      (error) => console.warn(error),
    )
    return () => {
      gone = true
    }
  }, [first, second])
  return waves
}
