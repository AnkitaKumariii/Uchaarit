import { type ReactNode, useCallback, useEffect, useRef, useState } from 'react'
import type { Level } from './audio'
import { inTone, sayFluently, type Spoken, type Tone, writeMessage } from './spoken'
import { findGuide, type GuideAgent, useGuide } from './useGuide'
import { useRecorder } from './useRecorder'

// Seconds. The server takes a little more than the longest. See server/config.py.
const LONGEST_MESSAGE = 28
const LONGEST_TALK = 14
const SHORTEST_TALK = 6

const TONES: Record<Tone, string> = { plain: 'My own words', formal: 'Formal', friendly: 'Friendly', short: 'Shorter' }

/** Smaller things to do with your voice, outside a chat. */
export function Extras() {
  const [guide, setGuide] = useState<GuideAgent | null>(null)
  useEffect(() => void findGuide().then(setGuide), [])
  return (
    <main className="start">
      <div className="choose pane extra-features">
        <h1 className="topic">Other features (beta)</h1>
        <p>New things to try. They are still being tested, so they may make mistakes.</p>
        <Message />
        <Fluent />
        {guide && <Guide agent={guide} />}
        <Cowork />
      </div>
      <footer className="small">
        <p>
          Your voice goes to Sarvam. <a href="/privacy.html#beta">What we keep</a>
        </p>
      </footer>
    </main>
  )
}

function Message() {
  const [spoken, setSpoken] = useState<Spoken | null>(null)
  const [text, setText] = useState('')
  const [tone, setTone] = useState<Tone>('plain')
  const [copied, setCopied] = useState(false)
  const box = useRef<HTMLTextAreaElement>(null)
  const { busy, problem, run, tell } = useWork()

  const show = (better: string, tone: Tone) => {
    setText(better)
    setTone(tone)
    setCopied(false)
  }
  const onSound = useCallback(
    (sound: Blob) =>
      run(async () => {
        const made = await writeMessage(sound)
        return () => {
          setSpoken(made)
          show(made.better, 'plain')
        }
      }),
    [run],
  )
  const recorder = useRecorder(LONGEST_MESSAGE, onSound)

  const change = (next: Tone) =>
    spoken &&
    run(async () => {
      const { better } = next === 'plain' ? spoken : await inTone(spoken.said, next)
      return () => show(better, next)
    })

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(text)
      setCopied(true)
    } catch {
      box.current?.select()
      tell('Your browser did not allow copying. The message is selected, so you can copy it yourself.')
    }
  }

  return (
    <Feature
      title="Say it, send it"
      about="Say a message the way it comes to you, in English or in your own language. You get clear English to copy, such as a reply to HR."
      recorder={recorder}
      longest={LONGEST_MESSAGE}
      busy={busy && 'Writing your message'}
      problem={problem}
      again={spoken !== null}
      onStart={() => setSpoken(null)}
    >
      {spoken && (
        <>
          <label htmlFor="message">Your message</label>
          <textarea
            id="message"
            ref={box}
            rows={5}
            value={text}
            onChange={(event) => {
              setText(event.target.value)
              setCopied(false)
            }}
          />
          <div className="tones" role="group" aria-label="Tone">
            {(Object.keys(TONES) as Tone[]).map((name) => (
              <button key={name} aria-pressed={tone === name} disabled={busy} onClick={() => change(name)}>
                {TONES[name]}
              </button>
            ))}
          </div>
          <details>
            <summary className="small">What we heard</summary>
            <p>{spoken.said}</p>
          </details>
          <button className="main" onClick={copy} disabled={busy || !text.trim()}>
            {copied ? 'Copied' : 'Copy the message'}
          </button>
        </>
      )}
    </Feature>
  )
}

function Fluent() {
  const [agreed, setAgreed] = useState(false)
  const [made, setMade] = useState<(Spoken & { yours: string; fluent: string }) | null>(null)
  const [playing, setPlaying] = useState<'yours' | 'fluent' | null>(null)
  const player = useRef<HTMLAudioElement | null>(null)
  const { busy, problem, run, tell } = useWork()

  const stop = () => {
    player.current?.pause()
    setPlaying(null)
  }
  useEffect(() => () => player.current?.pause(), [])

  const onSound = useCallback(
    (sound: Blob, yours: string) =>
      run(async () => {
        const { audio, ...spoken } = await sayFluently(sound)
        return () => setMade({ ...spoken, yours, fluent: `data:audio/mpeg;base64,${audio}` })
      }),
    [run],
  )
  const recorder = useRecorder(LONGEST_TALK, onSound)

  const play = (which: 'yours' | 'fluent') => {
    if (!made) return
    stop()
    const audio = (player.current = new Audio(made[which]))
    audio.onended = () => player.current === audio && setPlaying(null)
    audio.play().catch(() => {
      if (player.current !== audio) return
      setPlaying(null)
      tell('The sound did not play. Please try again.')
    })
    setPlaying(which)
  }

  return (
    <Feature
      title="Hear your fluent self"
      about={`Talk about your day for ${SHORTEST_TALK} to ${LONGEST_TALK} seconds. Then hear the same thing in better English, in a copy of your own voice.`}
      recorder={recorder}
      longest={LONGEST_TALK}
      shortest={SHORTEST_TALK}
      busy={busy && 'Making your fluent version. This can take a few seconds.'}
      problem={problem}
      again={made !== null}
      ready={agreed}
      onStart={() => {
        stop()
        setMade(null)
      }}
      before={
        <label className="agree">
          <input type="checkbox" checked={agreed} onChange={(event) => setAgreed(event.target.checked)} />
          <span>This is my own voice, and Sarvam may copy it once to make this sound. We do not save it.</span>
        </label>
      }
    >
      {made && (
        <>
          <p className="better">{made.better}</p>
          <details>
            <summary className="small">What we heard</summary>
            <p>{made.said}</p>
          </details>
          <div className="actions">
            <button className="main" onClick={() => (playing === 'fluent' ? stop() : play('fluent'))}>
              {playing === 'fluent' ? 'Stop' : 'Hear your fluent self'}
            </button>
            <button onClick={() => (playing === 'yours' ? stop() : play('yours'))}>{playing === 'yours' ? 'Stop' : 'Hear what you said'}</button>
          </div>
          <p className="small">The computer made this voice. Now try saying it yourself.</p>
        </>
      )}
    </Feature>
  )
}

function Guide({ agent }: { agent: GuideAgent }) {
  const { stage, left, lines, problem, start, stop } = useGuide(agent)
  return (
    <section className="feature" aria-label="Ask our guide">
      <h2>Ask our guide</h2>
      <p>Not sure what to practise? Tell our guide what you need English for, and it suggests where to start. A call can take {agent.seconds / 60} minutes.</p>
      {lines.length > 0 && (
        <ul className="call" aria-live="polite">
          {lines.map(({ from, text }, i) => (
            <li key={i}>
              <b>{from === 'you' ? 'You' : 'Guide'}</b> {text}
            </li>
          ))}
        </ul>
      )}
      {stage === 'talking' ? (
        <>
          <p role="status">You are talking to our guide. {left} seconds left.</p>
          <button className="main" onClick={stop}>
            End the call
          </button>
        </>
      ) : stage === 'opening' ? (
        <>
          <p role="status">Calling our guide</p>
          <button className="quiet" onClick={stop}>
            Cancel
          </button>
        </>
      ) : (
        <button className="main" onClick={() => void start()}>
          {lines.length ? 'Call again' : 'Call our guide'}
        </button>
      )}
      {problem && (
        <p className="notice" role="alert">
          {problem}
        </p>
      )}
      <p className="small">Our guide is a computer. Sarvam saves these calls, and our team can read or hear them.</p>
    </section>
  )
}

function Cowork() {
  const [copied, setCopied] = useState(false)
  const box = useRef<HTMLInputElement>(null)
  const address = `${location.origin}/cowork`
  const copy = async () => {
    try {
      await navigator.clipboard.writeText(address)
      setCopied(true)
    } catch {
      box.current?.select()
    }
  }
  return (
    <section className="feature" aria-label="Use it in Sarvam Cowork">
      <h2>Use it in Sarvam Cowork</h2>
      <p>
        Do you work in Cowork, Sarvam's app for AI agents? Your agents there can get today's speaking topic from us, or put your message into good
        English.
      </p>
      <label htmlFor="cowork">Add your own connector in Cowork, with this address and no sign-in</label>
      <input id="cowork" ref={box} readOnly value={address} onFocus={(event) => event.target.select()} />
      <button className="main" onClick={copy}>
        {copied ? 'Copied' : 'Copy the address'}
      </button>
      <p className="small">Then ask an agent: “Give me today's speaking topic from Uchaarit.”</p>
    </section>
  )
}

/** One request at a time. The work gives back what to show, which is skipped if they have left. */
function useWork() {
  const [busy, setBusy] = useState(false)
  const [problem, setProblem] = useState('')
  const gone = useRef(false)
  useEffect(() => {
    gone.current = false
    return () => {
      gone.current = true
    }
  }, [])
  const run = useCallback(async (work: () => Promise<() => void>) => {
    setBusy(true)
    setProblem('')
    try {
      const show = await work()
      if (!gone.current) show()
    } catch (error) {
      if (!gone.current) setProblem((error as Error).message)
    }
    if (!gone.current) setBusy(false)
  }, [])
  return { busy, problem, run, tell: setProblem }
}

type FeatureProps = {
  title: string
  about: string
  recorder: ReturnType<typeof useRecorder>
  longest: number
  shortest?: number
  busy: string | false // What it is doing.
  problem: string
  again: boolean // They have a result already.
  ready?: boolean
  onStart: () => void
  before?: ReactNode // Between the text and the button.
  children: ReactNode // The result.
}

function Feature({ title, about, recorder, longest, shortest = 1, busy, problem, again, ready = true, onStart, before, children }: FeatureProps) {
  const { stage, seconds, level } = recorder
  return (
    <section className="feature" aria-label={title}>
      <h2>{title}</h2>
      <p>{about}</p>
      {children}
      {before}
      {stage === 'recording' ? (
        <>
          <p role="status">Speak now.</p>
          <Loudness level={level} />
          <p className="small">
            {seconds} of {longest} seconds
          </p>
          <button className="main" onClick={recorder.finish} disabled={seconds < shortest}>
            I'm done
          </button>
        </>
      ) : busy ? (
        <p role="status">{busy}</p>
      ) : (
        <button
          className={again ? 'quiet' : 'main'}
          disabled={!ready || stage === 'opening'}
          onClick={() => {
            onStart()
            void recorder.start()
          }}
        >
          {again ? 'Record again' : 'Start speaking'}
        </button>
      )}
      {(problem || recorder.problem) && (
        <p className="notice" role="alert">
          {problem || recorder.problem}
        </p>
      )}
    </section>
  )
}

function Loudness({ level }: { level: Level }) {
  const bar = useRef<HTMLSpanElement>(null)
  useEffect(() => {
    let height = 0
    let frame = 0
    const look = () => {
      height += (level() - height) * 0.3
      bar.current?.style.setProperty('scale', `${Math.max(0.02, height)} 1`)
      frame = requestAnimationFrame(look)
    }
    look()
    return () => cancelAnimationFrame(frame)
  }, [level])
  return (
    <div className="loudness">
      <span ref={bar} />
    </div>
  )
}
