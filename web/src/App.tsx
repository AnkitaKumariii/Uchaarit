import { useCallback, useState, useSyncExternalStore } from 'react'
import { useAccount } from './account'
import { allowanceOf } from './allowance'
import { Helping } from './Briefing'
import { Challenge } from './Challenge'
import type { Topic } from './topics'
import { CoachFace } from './CoachFace'
import { countFreeChallenge, countFreeChat } from './freeChats'
import { LastAnswer, type TakeName } from './LastAnswer'
import { myLanguage, nameOf, rememberLanguage } from './languages'
import { Extras } from './Extras'
import { NewYear } from './NewYear'
import { OwnLanguage } from './OwnLanguage'
import type { Place } from './places'
import { Progress } from './Progress'
import type { Report as Made } from './reports'
import { Report } from './Report'
import { afterTalk } from './resolution'
import { Sounds } from './Pronunciation'
import { SaidWrong } from './SaidWrong'
import { ownSet, type SoundSet, useSoundSets } from './sounds'
import { SettingsMenu } from './SettingsMenu'
import { follow, keep, settings } from './settings'
import { INTERVIEWER, othersIn } from './situations'
import { Side } from './Side'
import { Start } from './Start'
import { Translate } from './Translate'
import { useReports } from './useReports'
import { type Answer, type Result, type Turn, type View, coachWords, useConversation } from './useConversation'
import { Table } from './Table'
import { VoiceGrid } from './VoiceGrid'

const STATUS: Record<Turn, string> = {
  connecting: 'Connecting',
  speaking: 'Coach is talking',
  listening: 'Your turn. Take your time.',
  thinking: 'Coach is thinking',
  reporting: 'The chat is over',
}

// While other people take part, as in a group discussion.
const WITH_OTHERS = { ...STATUS, speaking: 'Listen. You can cut in.', thinking: 'One moment' }

// Open the page with ?details to see what was measured in each answer.
const SHOW_DETAILS = new URLSearchParams(location.search).has('details')

export default function App() {
  const people = useAccount()
  const visitor = people.registration !== null && !people.account
  const onFirstAnswer = useCallback(() => {
    if (visitor) countFreeChat()
  }, [visitor])
  const onFirstTalk = useCallback(() => {
    if (visitor) countFreeChallenge()
  }, [visitor])
  const talk = useConversation(onFirstAnswer)
  const { setDeaf } = talk
  const [playing, setPlaying] = useState<TakeName | null>(null)
  const onPlaying = useCallback(
    (take: TakeName | null) => {
      setDeaf(take !== null)
      setPlaying(take)
    },
    [setDeaf],
  )
  const [language, setLanguage] = useState(myLanguage)
  /** Does it in this language, and remembers the language for all the buttons. */
  const inLanguage = (use: (code: string) => void) => (code: string) => {
    rememberLanguage(code)
    setLanguage(code)
    use(code)
  }
  const saved = useReports(people.account?.email)
  const [page, setPage] = useState<Exclude<Place, 'sounds'> | Made>('home')
  const [joining, setJoining] = useState(false) // They want to join the New Year challenge once they are signed in.
  const [challenge, setChallenge] = useState<{ topic?: Topic } | null>(null)
  const soundSets = useSoundSets()
  const [practising, setPractising] = useState<'choose' | SoundSet | null>(null)
  const checksSounds = useSyncExternalStore(follow, settings).sounds === 'on' && soundSets.length > 0
  const [seen, setSeen] = useState<Made | null>(null) // The last chat's report, once they have moved on.

  if (!talk.mode) {
    const { result } = talk
    const { registration, account } = people
    const run = account?.new_year
    const allowance = allowanceOf(people)

    const start: typeof talk.start = (mode, options) => {
      setPage('home') // For when they come back.
      return talk.start(mode, options)
    }
    const open = (place: Place) => {
      setPractising(place === 'sounds' ? 'choose' : null)
      const toChallenge = place === 'challenge' && allowance.challengesLeft > 0
      setChallenge(toChallenge ? {} : null)
      setPage(place === 'sounds' || toChallenge ? 'home' : place)
      setJoining(false)
      if (place === 'progress') saved.load()
      window.scrollTo(0, 0)
    }
    const chatWithSounds = () => {
      setPractising(null)
      keep({ sounds: 'on' })
      start('everyday')
    }

    const afterReport = ({ report, kept, new_year }: Result, leave: () => void) => {
      const go = (next: Place) => {
        leave()
        open(next)
        if (kept) saved.load()
      }
      const now = challenge && (new_year ?? run)
      const newYear = now && registration && afterTalk(now, registration.new_year)
      return (
        <>
          {newYear && <p className="counted">{newYear}</p>}
          <button className={challenge ? '' : 'main'} onClick={() => go('home')}>
            Done
          </button>
          {kept ? (
            <button onClick={() => go('progress')}>See your progress</button>
          ) : visitor ? (
            <button
              onClick={() => {
                saved.keep(report)
                go('sign-in')
              }}
            >
              Sign in to keep this report
            </button>
          ) : (
            account && <p className="notice">This report could not be saved.</p>
          )}
        </>
      )
    }
    const practiseWords = soundSets.length ? async (words: string[]) => setPractising(await ownSet(words)) : undefined

    const shown = () => {
      if (practising)
        return (
          <Sounds
            sets={soundSets}
            open={practising}
            onOpen={setPractising}
            onChat={allowance.usedUp || allowance.doneToday ? undefined : chatWithSounds}
            onLeave={() => setPractising(null)}
          />
        )
      if (challenge)
        return (
          <Challenge
            today={challenge.topic}
            counts={run?.state === 'on' && run.starts_in === 0 && !run.today}
            onFirstTalk={onFirstTalk}
            onLeave={() => setChallenge(null)}
            afterReport={(result) => afterReport(result, () => setChallenge(null))}
          />
        )
      if (result && result.report !== seen)
        return (
          <Report report={result.report} earlier={saved.reports} fresh message={talk.ending} onPractise={practiseWords}>
            {afterReport(result, () => setSeen(result.report))}
          </Report>
        )
      if (typeof page === 'object')
        return (
          <Report report={page} earlier={saved.reports.slice(saved.reports.indexOf(page) + 1)} onPractise={practiseWords}>
            <button onClick={() => setPage('progress')}>Back to your progress</button>
          </Report>
        )
      if (page === 'progress' && account)
        return <Progress reports={saved.reports} problem={saved.problem} onOpen={setPage} onDelete={saved.removeAll} />
      if (page === 'extras') return <Extras />
      const place = page === 'progress' || (page === 'sign-in' && account) ? 'home' : page
      return (
        <Start
          key={place}
          page={place}
          message={place === 'home' ? saved.problem || (seen ? '' : talk.ending) : ''}
          people={people}
          allowance={allowance}
          joining={joining}
          onNotNow={() => {
            saved.keep(null)
            open('home')
          }}
          onOpen={open}
          onStart={start}
          onChallenge={(topic) => setChallenge({ topic })}
          onChatWithSounds={chatWithSounds}
        />
      )
    }

    return (
      <div className="app">
        {people.strip && (
          <NewYear
            {...people.strip}
            ready={registration !== null}
            name={account?.name ?? ''}
            onJoin={() => {
              if (account) return void people.joinNewYear()
              open('sign-in')
              setJoining(true)
            }}
            onSpeak={allowance.challengesLeft > 0 ? () => open('challenge') : undefined}
            onShoutout={people.setShoutout}
          />
        )}
        <Side
          here={practising ? 'sounds' : challenge ? 'challenge' : typeof page === 'object' ? 'progress' : page}
          left={allowance.left}
          account={account}
          canSignIn={allowance.canRegister}
          canPractise={!allowance.usedUp}
          onOpen={open}
          onSignOut={() => {
            open('home')
            void people.signOut()
          }}
          onDelete={people.remove}
        />
        {shown()}
      </div>
    )
  }

  const { view } = talk
  const latest = view.answers.at(-1)
  const words = coachWords(view)
  const seated = talk.mode === 'interview' ? INTERVIEWER : othersIn(talk.mode, talk.listener) // With the learner, at a table.
  if (view.turn === 'reporting')
    return (
      <main className="talk">
        <section className="stage" role="status">
          <div className="coach">
            <p>Writing your report</p>
          </div>
          <div className="voices">
            <VoiceGrid level={talk.level} speaker="coach" />
            {seated.length ? <Table names={seated} view={view} level={talk.level} /> : <CoachFace view={view} level={talk.level} />}
          </div>
        </section>
      </main>
    )
  const listening = view.turn === 'listening'
  const idle = listening && !view.you
  const hearing = view.comparing && playing && latest ? (playing === 'Before' ? latest.first : latest.second) : null

  return (
    <main className="talk" data-turn={view.turn}>
      <header>
        <p className="status" role="status">
          {listening ? yourTurn(view) : view.name && view.turn !== 'connecting' ? WITH_OTHERS[view.turn] : STATUS[view.turn]}
        </p>
        <div className="controls">
          <SettingsMenu short note="Changes start with the coach's next words." />
          <button onClick={talk.end}>End chat</button>
        </div>
        {checksSounds && <p className="checking">Checking pronunciation</p>}
      </header>

      <section className="stage">
        {view.about && <p className="about">{view.about}</p>}
        <div className="coach">
          {view.name && !view.again && <p className="speaker">{view.name}</p>}
          {view.said && <p className="said">{view.said}</p>}
          {hearing && <p className="said">{playing}</p>}
          {hearing?.text || !words ? (
            <p>{hearing?.text}</p>
          ) : (
            <Translate
              text={words}
              mine={language}
              translation={view.translation?.of === words ? view.translation : null}
              onTranslate={inLanguage(talk.translate)}
              onHide={talk.hideTranslation}
            />
          )}
        </div>
        <div className="voices">
          <VoiceGrid level={talk.level} speaker={listening ? 'you' : 'coach'} />
          {seated.length ? <Table names={seated} view={view} level={talk.level} /> : <CoachFace view={view} level={talk.level} />}
        </div>
        <div className="you">
          <p className="live">
            <span>{view.you}</span>
          </p>
          {view.faint ? (
            <p className="hint">That sounded far away, so the coach is still waiting for you. If it was you, press "I'm done".</p>
          ) : view.hint ? (
            <Hint text={view.hint} carryOn={!!view.you} />
          ) : view.starters.length > 0 && !view.language && !view.said ? (
            <Starters texts={view.starters} />
          ) : talk.help && idle && !view.language && !view.said && !view.again && !view.nudge ? (
            <Helping help={talk.help} />
          ) : (
            view.retaking === 'tapped' && !view.language ? (
              <p className="hint">Next time you can also say "let me start again".</p>
            ) : (
              // In a discussion, the others do go on without them.
              listening && view.you && talk.mode !== 'discussion' && <p className="hint patient">A short pause is fine. The coach waits for you to finish.</p>
            )
          )}
        </div>
        {view.notice && (
          <p className="notice" role="alert">
            {view.notice} {view.you && `Your answer is still here, so press "I'm done" to retry.`}
          </p>
        )}
      </section>

      <div className="slot">
        {latest ? (
          <>
            <LastAnswer
              key={latest.number}
              answer={latest}
              checking={view.turn === 'thinking'}
              fixing={view.nudge === latest.number}
              again={view.again !== null}
              canAct={idle || view.turn === 'speaking'}
              canPlay={idle}
              playBoth={view.comparing}
              language={language}
              onExplain={inLanguage((code) => talk.explainIn(latest.number, code))}
              onAgain={talk.again}
              onPlaying={onPlaying}
              onHeardBoth={talk.heardBoth}
            />
            {latest.sounds && view.nudge === null && (
              <SaidWrong
                key={`sounds ${latest.number}`}
                sounds={latest.sounds}
                canPlay={idle && playing === null && !view.comparing}
                onPlaying={setDeaf}
              />
            )}
          </>
        ) : (
          <p className="calm">Your corrections will show here.</p>
        )}
      </div>

      <div className="dock">
        {view.comparing && idle ? (
          <button className="main" onClick={talk.skip}>
            Keep talking
          </button>
        ) : (view.again || view.language || view.nudge) && idle ? (
          <button className="quiet" onClick={talk.skip}>
            {view.nudge ? 'Tell me the answer' : view.again ? 'Skip this' : 'Back to English'}
          </button>
        ) : (
          <>
            <button onClick={talk.retake} disabled={!view.you || !(listening || view.turn === 'thinking')}>
              Retake
            </button>
            <button className="main" onClick={talk.done} disabled={!listening || !view.you || view.finishing}>
              I'm done
            </button>
          </>
        )}
        <OwnLanguage
          mine={language}
          disabled={!listening || !!view.again || !!view.language || view.comparing || !!view.nudge}
          onChoose={inLanguage(talk.sayIn)}
        />
      </div>

      {SHOW_DETAILS && <Details answers={view.answers} />}
    </main>
  )
}

function yourTurn({ again, language, said, comparing, nudge, retaking, finishing }: View): string {
  if (finishing) return 'Got it. One moment.'
  if (comparing) return 'Listen to yourself, before and after.'
  if (nudge) return 'Your turn to fix it. Take your time.'
  if (language) return `Say it in ${nameOf(language)}. Take your time.`
  if (said) return 'Now you say it. Take your time.'
  if (again) return 'Say it again. Take your time.'
  return retaking ? 'Start again. Take your time.' : STATUS.listening
}

function Starters({ texts }: { texts: string[] }) {
  return (
    <p className="hint starters">
      You could start with:
      {texts.map((text) => (
        <em key={text}>{text}</em>
      ))}
    </p>
  )
}

function Hint({ text, carryOn }: { text: string; carryOn: boolean }) {
  return (
    <p className="hint">
      {carryOn ? 'You could go on with' : 'You could start with'}: <em>{text}</em>
    </p>
  )
}

/** For testing only. */
function Details({ answers }: { answers: Answer[] }) {
  return (
    <ol className="details">
      {answers.toReversed().map(({ number, first: { text, delivery }, replySeconds, fix }) => (
        <li key={number}>
          <p>{text}</p>
          <p className="small">
            {delivery
              ? `${delivery.seconds}s, ${delivery.words} words, ${delivery.long_pauses} long pauses (longest ${delivery.longest_pause}s), ${delivery.words_between_pauses} words between pauses, ${delivery.fillers} fillers. `
              : 'Sarvam sent no word times. '}
            {replySeconds !== null && `Coach replied after ${replySeconds}s. `}
            {fix === undefined ? 'Fix not ready yet.' : fix === null && 'Nothing to fix.'}
          </p>
        </li>
      ))}
    </ol>
  )
}
