import { type ReactNode, useEffect, useState } from 'react'
import { bare, type SoundSet, soundSets, wordsOf } from './sounds'
import { useSounds } from './useSounds'
import { VoiceGrid } from './VoiceGrid'
import { Wordmark } from './Wordmark'

/** On the start page, if this website offers it. */
export function PractiseSounds({ onOpen }: { onOpen: (sets: SoundSet[]) => void }) {
  const [sets, setSets] = useState<SoundSet[]>([])
  useEffect(() => {
    let gone = false
    soundSets().then(
      (found) => gone || setSets(found),
      (error) => console.warn(error),
    )
    return () => {
      gone = true
    }
  }, [])
  if (!sets.length) return null

  return (
    <section className="today" aria-label="Pronunciation practice">
      <h2>
        <svg viewBox="0 0 20 20" aria-hidden="true">
          <path d="M3 8v4m3.5-7v10M10 2v16m3.5-13v10M17 8v4" />
        </svg>
        Pronunciation practice
      </h2>
      <p>Sounds that people often mix up</p>
      <div>
        <button onClick={() => onOpen(sets)}>Practise pronunciation</button>
      </div>
    </section>
  )
}

/** Choose a sound, then say its sentences one by one. */
export function Sounds({ sets, onLeave }: { sets: SoundSet[]; onLeave: () => void }) {
  const [set, setSet] = useState<SoundSet | null>(null)
  if (set) return <Practice key={set.id} set={set} onLeave={() => setSet(null)} />

  return (
    <Page onLeave={onLeave}>
      <div className="choose">
        <h1 className="topic">What would you like to say more clearly?</h1>
        <nav className="goals" aria-label="Choose a sound">
          {sets.map((one) => (
            <button key={one.id} onClick={() => setSet(one)}>
              {one.name}
              <span>{examples(one)}</span>
            </button>
          ))}
        </nav>
      </div>
      <div className="panel">
        <ol className="steps">
          <li>Hear a sentence, then say it.</li>
          <li>If you mix up two sounds, you hear that word slowly and try again.</li>
          <li>There is no score, and you don't need to change your accent.</li>
          <li>Microsoft Azure checks your recording and does not keep it.</li>
        </ol>
      </div>
    </Page>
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
              Choose another sound
            </button>
          </div>
        </div>
        <div className="panel">
          <div className="notes">
            <h2>{set.name}</h2>
            <p>{set.tip}</p>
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
        <VoiceGrid level={practice.level} speaker={recording ? 'you' : 'coach'} />
        <div className="you" role="status">
          {problem ? (
            <p className="notice">{problem}</p>
          ) : !result ? (
            <p className="hint">{set.tip}</p>
          ) : !result.heard ? (
            <p>We didn't hear the sentence. Say it a little louder, close to the microphone.</p>
          ) : word === null ? (
            <p>{list(sentence.targets.map((place) => `"${bare(words[place])}"`))} came through clearly.</p>
          ) : (
            <>
              <p>{result.swap ? `In "${name}", we heard ${result.swap.heard} instead of ${result.swap.wanted}.` : `We didn't hear "${name}".`} Listen to it, then say the sentence again.</p>
              <p className="hint">{set.tip}</p>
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

function Page({ onLeave, children }: { onLeave: () => void; children: ReactNode }) {
  return (
    <main className="start">
      <header>
        <Wordmark />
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
