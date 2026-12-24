import { MIC_RATE } from './audio'

/** The learner's voice, kept only in this tab, so they can hear their own takes. */
export class Tape {
  private blocks: Int16Array[] = []
  private startsAt = 0 // Samples already dropped from the front.
  private urls: string[] = []

  add(block: ArrayBuffer) {
    this.blocks.push(new Int16Array(block.slice(0)))
  }

  /** Cut out one answer. Times are seconds since the first block. */
  cut({ start, end }: { start: number; end: number }): string {
    const all = new Int16Array(this.blocks.reduce((sum, b) => sum + b.length, 0))
    let filled = 0
    for (const block of this.blocks) {
      all.set(block, filled)
      filled += block.length
    }
    const from = Math.max(0, Math.round(start * MIC_RATE) - this.startsAt)
    const to = Math.max(from, Math.round(end * MIC_RATE) - this.startsAt)

    const url = URL.createObjectURL(toWav(all.slice(from, to)))
    this.urls.push(url)

    this.blocks = [all.slice(to)]
    this.startsAt += Math.min(to, all.length)
    return url
  }

  erase() {
    this.urls.forEach((url) => URL.revokeObjectURL(url))
    this.urls = []
    this.blocks = []
  }
}

function toWav(samples: Int16Array<ArrayBuffer>): Blob {
  const header = new DataView(new ArrayBuffer(44))
  const text = (at: number, value: string) => [...value].forEach((c, i) => header.setUint8(at + i, c.charCodeAt(0)))
  text(0, 'RIFF')
  header.setUint32(4, 36 + samples.byteLength, true)
  text(8, 'WAVEfmt ')
  header.setUint32(16, 16, true)
  header.setUint16(20, 1, true) // PCM
  header.setUint16(22, 1, true) // One channel
  header.setUint32(24, MIC_RATE, true)
  header.setUint32(28, MIC_RATE * 2, true)
  header.setUint16(32, 2, true)
  header.setUint16(34, 16, true)
  text(36, 'data')
  header.setUint32(40, samples.byteLength, true)
  return new Blob([header, samples], { type: 'audio/wav' })
}
