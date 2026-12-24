// Collects mic samples into 100 ms blocks of 16-bit audio.
class Mic extends AudioWorkletProcessor {
  block = new Int16Array(sampleRate / 10)
  filled = 0

  process([input]) {
    for (const sample of input[0] ?? []) {
      const s = Math.max(-1, Math.min(1, sample))
      this.block[this.filled++] = s * 32767
      if (this.filled === this.block.length) {
        this.port.postMessage(this.block.slice().buffer)
        this.filled = 0
      }
    }
    return true
  }
}

registerProcessor('mic', Mic)
