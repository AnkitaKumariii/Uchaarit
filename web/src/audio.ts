import { voiceHeight } from './loudness'

export const MIC_RATE = 16_000
const VOICE_RATE = 24_000
const SAME_FRAME = 5 // Milliseconds.

/** How high the voice stands right now, from 0 to 1. It is 0 when nobody speaks. */
export type Level = () => number

function levelOf(analyser: AnalyserNode): Level {
  analyser.fftSize = 1024 // Short, so that the end of a word shows at once.
  const samples = new Float32Array(analyser.fftSize)
  const height = voiceHeight()
  let now = 0
  let measuredAt = -Infinity
  return () => {
    const time = performance.now()
    if (time - measuredAt < SAME_FRAME) return now // The waves and the mascot both ask for it.
    measuredAt = time
    analyser.getFloatTimeDomainData(samples)
    const power = samples.reduce((sum, s) => sum + s * s, 0) / samples.length
    now = height(Math.sqrt(power), time)
    return now
  }
}

/** Sends the microphone as 16 kHz, 16-bit mono audio in 100 ms blocks. */
export class Mic {
  private stream: MediaStream
  private context: AudioContext
  readonly level: Level

  private constructor(stream: MediaStream, context: AudioContext, level: Level) {
    this.stream = stream
    this.context = context
    this.level = level
  }

  static async open(onAudio: (block: ArrayBuffer) => void): Promise<Mic> {
    const stream = await navigator.mediaDevices.getUserMedia({
      audio: { channelCount: 1, echoCancellation: true, noiseSuppression: true, autoGainControl: true },
    })
    const context = new AudioContext({ sampleRate: MIC_RATE })
    try {
      await context.audioWorklet.addModule('/mic-worklet.js')
      const source = context.createMediaStreamSource(stream)
      const worklet = new AudioWorkletNode(context, 'mic', {
        numberOfOutputs: 0,
        channelCount: 1,
        channelCountMode: 'explicit',
      })
      const analyser = context.createAnalyser()
      worklet.port.onmessage = (event: MessageEvent<ArrayBuffer>) => onAudio(event.data)
      source.connect(worklet)
      source.connect(analyser)
      return new Mic(stream, context, levelOf(analyser))
    } catch (error) {
      stream.getTracks().forEach((track) => track.stop())
      void context.close()
      throw error
    }
  }

  /** For the live log. A Bluetooth headset's microphone often sounds poor, for one. */
  describe(): string {
    const track = this.stream.getAudioTracks()[0]
    const { echoCancellation, noiseSuppression, sampleRate } = track.getSettings()
    return `microphone: ${track.label}, ${sampleRate} Hz, echo cancelling ${echoCancellation}, noise removal ${noiseSuppression}`
  }

  close() {
    this.stream.getTracks().forEach((track) => track.stop())
    void this.context.close()
  }
}

/** Plays the coach's voice as it arrives, with no gaps between pieces. */
export class Speaker {
  private context = new AudioContext()
  private analyser = this.context.createAnalyser()
  private playing = new Set<AudioBufferSourceNode>()
  private endsAt = 0
  private timer = 0
  readonly level = levelOf(this.analyser)

  constructor() {
    this.analyser.connect(this.context.destination)
  }

  play(audio: ArrayBuffer) {
    const samples = new Int16Array(audio)
    const buffer = this.context.createBuffer(1, samples.length, VOICE_RATE)
    const channel = buffer.getChannelData(0)
    samples.forEach((sample, i) => (channel[i] = sample / 32768))

    const source = this.context.createBufferSource()
    source.buffer = buffer
    source.connect(this.analyser)
    // A small head start hides uneven arrival over the network.
    this.endsAt = Math.max(this.endsAt, this.context.currentTime + 0.08)
    source.onended = () => this.playing.delete(source)
    this.playing.add(source)
    source.start(this.endsAt)
    this.endsAt += buffer.duration
  }

  whenFinished(done: () => void) {
    const left = Math.max(0, this.endsAt - this.context.currentTime)
    this.timer = window.setTimeout(done, left * 1000)
  }

  stop() {
    window.clearTimeout(this.timer)
    this.playing.forEach((source) => source.stop())
    this.playing.clear()
    this.endsAt = 0
  }

  close() {
    this.stop()
    void this.context.close()
  }
}
