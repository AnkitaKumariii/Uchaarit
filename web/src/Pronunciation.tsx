import { type FormEvent, type ReactNode, useState } from 'react'
import type { Mood } from './character'
import { Company } from './CoachFace'
import { Mascot } from './Mascot'
import { bare, ownSet, type SoundSet, useSoundSets, wordsOf } from './sounds'
import { useSounds } from './useSounds'
import { VoiceGrid } from './VoiceGrid'

type PractiseSoundsProps = { onOpen: () => void; onChat?: () => void } // onChat only if they have a chat left.

/** On the start page, if this website offers it. */
export function PractiseSounds({ onOpen, onChat }: PractiseSoundsProps) {
  if (!useSoundSets().length) return null

  return (
    <section className="today" aria-label="Pronunciation">
      <h2>
        <svg viewBox="0 0 20 20" aria-hidden="true">
          <path d="M3 8v4m3.5-7v10M10 2v16m3.5-13v10M17 8v4" />
        </svg>
        Pronunciation
      </h2>
      <p>Practise sentences or your own words, or just chat and find out which words were unclear.</p>
      <div>
        <button onClick={onOpen}>Practise</button>
        {onChat && <button onClick={onChat}>Chat with checking on</button>}
      </div>
      {onChat && <p className="small">In that chat, your answers also go to Microsoft Azure. You can switch it off in the settings.</p>}
    </section>
  )
}

type SoundsProps = {
  sets: SoundSet[]
  open: 'choose' | SoundSet
  onOpen: (open: 'choose' | SoundSet) => void
  onChat?: () => void // Only if they have a chat left.
  onLeave: () => void
}

/** Choose what to practise, then say its sentences one by one. */
export function Sounds({ sets, open, onOpen, onChat, onLeave }: SoundsProps) {
  const [chose, setChose] = useState(false) // Otherwise a report opened the set, and they go back there.
  if (open !== 'choose') return <Practice key={open.id} set={open} onLeave={chose ? () => onOpen('choose') : onLeave} />

  const pick = (set: SoundSet) => {
    setChose(true)
    onOpen(set)
  }
  const pairs = sets.filter((one) => one.tip)
  const themes = sets.filter((one) => !one.tip)

  return (
    <Page onLeave={onLeave}>
      <div className="choose">
        <h1 className="topic">What would you like to say more clearly?</h1>
        <OwnWords onPick={pick} />
        <h2>Sentences for everyday life</h2>
        <nav className="themes" aria-label="Choose a subject">
          {themes.map((one) => (
            <button key={one.id} onClick={() => pick(one)}>
              {one.name}
            </button>
          ))}
        </nav>
        <h2>Sounds that people mix up</h2>
        <nav className="goals" aria-label="Choose a sound">
          {pairs.map((one) => (
            <button key={one.id} onClick={() => pick(one)}>
              {one.name}
              <span>{examples(one)}</span>
            </button>
          ))}
        </nav>
      </div>
      <div className="panel">
        <Mascot />
        <ol className="steps">
          <li>Hear a sentence, then say it.</li>
          <li>If you mix up two sounds, you hear that word slowly and try again.</li>
          <li>There is no score, and you don't need to change your accent.</li>
          <li>Microsoft Azure checks your recording and does not keep it.</li>
        </ol>
        {onChat && (
          <div className="or-chat">
            <p>Or just chat, and find out which words were unclear.</p>
            <button onClick={onChat}>Chat with checking on</button>
            <p className="small">In that chat, your answers also go to Microsoft Azure. You can switch it off in the settings.</p>
          </div>
        )}
      </div>
    </Page>
  )
}

function OwnWords({ onPick }: { onPick: (set: SoundSet) => void }) {
  const [text, setText] = useState('')
  const [problem, setProblem] = useState('')
  const [busy, setBusy] = useState(false)

  async function submit(event: FormEvent) {
    event.preventDefault()
    setBusy(true)
    setProblem('')
    try {
      // Each line is one thing to say.
      onPick(await ownSet(text.split('\n').map((line) => line.trim()).filter(Boolean)))
    } catch (error) {
      setProblem((error as Error).message)
      setBusy(false)
    }
  }

  return (
    <form className="own-words" onSubmit={submit}>
      <label htmlFor="own-words">Your own words or sentences</label>
      <textarea
        id="own-words"
        rows={2}
        maxLength={1000}
        placeholder="Type a word or a sentence. Start a new line for the next one."
        value={text}
        onChange={(event) => setText(event.target.value)}
      />
      {problem && <p className="notice">{problem}</p>}
      <button disabled={busy || !text.trim()}>Practise these</button>
    </form>
  )
}

function Practice({ set, onLeave }: { set: SoundSet; onLeave: () => void }) {
  const practice = useSounds(set)
  const { number, place, queue, stage, playing, result, yours, problem, unclear } = practice

  if (number === undefined) {
    const again = queue.filter((n) => n in unclear)
    const words = again.map((n) => bare(set.sentences[n].text.split(' ')[unclear[n]]))
    return (
      <Page onLeave={onLeave}>
        <div className="choose">
          <h1 className="topic">{again.length ? 'Good work. These words need a little more practice.' : 'You finished the set.'}</h1>
          {again.length > 0 && (
            <p className="better">
              <mark>{[...new Set(words)].join(', ')}</mark>
            </p>
          )}
          <div className="ready">
            {again.length > 0 && (
              <button className="main" onClick={practice.repeat}>
                Practise them again
              </button>
            )}
            <button className={again.length ? '' : 'main'} onClick={onLeave}>
              Practise something else
            </button>
          </div>
        </div>
        <div className="panel">
          <Mascot />
          <div className="notes">
            <h2>{set.name}</h2>
            <p>{set.tip || 'Say the words slowly first, then at your usual speed.'}</p>
          </div>
        </div>
      </Page>
    )
  }

  const sentence = set.sentences[number]
  const word = result?.word ?? null
  const words = sentence.text.split(' ')
  const name = word === null ? '' : bare(words[word])
  const recording = stage === 'recording'
  const busy = stage !== 'ready'

  return (
    <main className="talk" data-turn={recording ? 'listening' : playing === 'sentence' || playing === 'word' ? 'speaking' : 'thinking'}>
      <header>
        <p className="status" role="status">
          {recording
            ? 'Say it now'
            : stage === 'opening'
              ? 'Connecting'
              : stage === 'checking'
                ? 'Checking'
                : `${set.name}, ${place + 1} of ${queue.length}`}
        </p>
        <button className="end" onClick={onLeave}>
          Stop
        </button>
      </header>
      <section className="stage">
        <ol className="dots" aria-hidden="true">
          {queue.map((n, i) => (
            <li key={n} data-is={i < place ? 'done' : i === place ? 'now' : undefined} />
          ))}
        </ol>
        <div className="coach">
          <p className="say">
            {wordsOf(sentence, word).map(({ word, target, unclear }, i) => (
              <span key={i}>
                {i > 0 && ' '}
                <span className={unclear ? 'unclear' : target ? 'target' : undefined}>{word}</span>
              </span>
            ))}
          </p>
        </div>
        <div className="voices">
          <VoiceGrid level={practice.level} speaker={recording ? 'you' : 'coach'} />
          <Company mood={moodFor(practice)} level={practice.level} />
        </div>
        <div className="you" role="status">
          {problem ? (
            <p className="notice">{problem}</p>
          ) : !result ? (
            <p className="hint">{set.tip}</p>
          ) : !result.heard ? (
            <p>We didn't hear the sentence. Say it a little louder, close to the microphone.</p>
          ) : word === null ? (
            <p>
              {sentence.targets.length
                ? `${list(sentence.targets.map((place) => `"${bare(words[place])}"`))} came through clearly.`
                : 'That was clear. We heard no mixed-up sounds.'}
            </p>
          ) : (
            <>
              <p>{result.swap ? `In "${name}", we heard ${result.swap.heard} instead of ${result.swap.wanted}.` : `We didn't hear "${name}".`} Listen to it, then say the sentence again.</p>
              <p className="hint">{result.swap?.tip ?? set.tip}</p>
            </>
          )}
        </div>
        <div className="actions">
          {recording ? (
            <button className="main" onClick={practice.finish}>
              I'm done
            </button>
          ) : (
            <>
              <button onClick={() => practice.hear(word ?? undefined)} disabled={busy}>
                {word === null ? 'Hear it' : `Hear "${name}"`}
              </button>
              {result?.heard && word === null ? (
                <button className="main" onClick={practice.next} disabled={busy}>
                  {place + 1 < queue.length ? 'Next sentence' : 'Finish'}
                </button>
              ) : (
                <button className="main" onClick={practice.say} disabled={busy}>
                  {result ? 'Say it again' : 'Say it'}
                </button>
              )}
            </>
          )}
        </div>
        <div className="actions extra">
          {yours && !busy && (
            <button className="quiet" onClick={practice.hearYours}>
              Hear yourself
            </button>
          )}
          {!busy &&
            (result?.heard && word === null ? (
              <button className="quiet" onClick={practice.say}>
                Say it again
              </button>
            ) : (
              <button className="quiet" onClick={practice.next}>
                {place + 1 < queue.length ? 'Skip to the next' : 'Finish'}
              </button>
            ))}
        </div>
      </section>
    </main>
  )
}

/** It smiles about clear words, and never frowns about others. */
function moodFor({ stage, playing, result }: ReturnType<typeof useSounds>): Mood {
  if (stage === 'recording') return 'listening'
  if (stage !== 'ready') return 'thinking'
  if (playing === 'sentence' || playing === 'word') return 'speaking'
  if (playing) return 'listening' // To their own voice.
  return !result?.heard ? 'calm' : result.word === null ? 'happy' : 'encouraging'
}

function Page({ onLeave, children }: { onLeave: () => void; children: ReactNode }) {
  return (
    <main className="start">
      <header>
        <p className="title">Pronunciation</p>
        <button className="end" onClick={onLeave}>
          Back
        </button>
      </header>
      <div className="split">{children}</div>
    </main>
  )
}

/** "a", "b" and "c". */
const list = (names: string[]) => (names.length < 2 ? names.join() : `${names.slice(0, -1).join(', ')} and ${names.at(-1)}`)

/** Two of its words, such as "she, shop". */
function examples({ sentences: [first] }: SoundSet): string {
  const words = first.text.split(' ')
  return [first.targets[0], first.targets.at(-1)!]
    .map((place) => {
      const word = bare(words[place])
      return place === 0 ? word.toLowerCase() : word // Names such as January keep their capital.
    })
    .join(', ')
}
