const HEADER = 44 // Bytes before the sound in our own WAV files. See tape.ts.
const MOST = 28 // Bars, for the longest take.
const FEWEST = 5

/** The height of each bar, from 0 to 1: how loud the voice was in that part of the take. */
export function barsOf(samples: Int16Array, bars: number): number[] {
  const size = samples.length / bars
  const loud = Array.from({ length: bars }, (_, i) => {
    const part = samples.subarray(Math.floor(i * size), Math.floor((i + 1) * size))
    return Math.sqrt(part.reduce((sum, s) => sum + s * s, 0) / Math.max(1, part.length))
  })
  const highest = Math.max(...loud)
  return loud.map((l) => (highest ? l / highest : 0))
}

/** One bar stands for the same time in every take, so a shorter take has fewer. */
export function together(takes: Int16Array[]): number[][] {
  const longest = Math.max(1, ...takes.map((t) => t.length))
  return takes.map((take) => barsOf(take, Math.max(FEWEST, Math.round((MOST * take.length) / longest))))
}

export async function soundOf(url: string): Promise<Int16Array> {
  return new Int16Array(await (await fetch(url)).arrayBuffer(), HEADER)
}
