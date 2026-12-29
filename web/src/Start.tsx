import { useEffect, useState } from 'react'
import type { useAccount } from './account'
import type { Allowance } from './allowance'
import { Briefing } from './Briefing'
import { freeChallengesUsed, freeChatsUsed, notNow, saidNotNow } from './freeChats'
import { Forget, Home } from './Home'
import { isNew, streak } from './memory'
import { Face } from './People'
import { Mascot } from './Mascot'
import type { Place } from './places'
import { PractiseSounds } from './Pronunciation'
import { Register } from './Register'
import { RolePicker } from './Role'
import { SITUATIONS } from './situations'
import { SpeakToday } from './SpeakToday'
import type { Topic } from './topics'
import type { Mode, Options, Situation } from './useConversation'
import { Welcome } from './Welcome'

type Props = {
  page: Exclude<Place, 'sounds' | 'extras' | 'progress'>
  message: string
  people: ReturnType<typeof useAccount>
  allowance: Allowance
  joining: boolean // They want to join the New Year challenge once they are signed in.
  onNotNow: () => void
  onOpen: (place: Place) => void
  onStart: (mode: Mode, options?: Options) => void
  onChallenge: (topic?: Topic) => void
  onChatWithSounds: () => void
}

/** Home, and what comes before each kind of chat. */
export function Start({ page, message, people, allowance, joining, onNotNow, onOpen, onStart, onChallenge, onChatWithSounds }: Props) {
  const { registration, account, watch } = people
  const { left, usedUp, doneToday, canRegister, challengesLeft } = allowance
  const [welcoming, setWelcoming] = useState(false)
  const [skipped, setSkipped] = useState(saidNotNow)
  const [, setForgotten] = useState(false)
  useEffect(watch, [watch]) // This page also opens after each chat, so the number of chats left is right.

  const offerToSave =
    page === 'home' && canRegister && !usedUp && !skipped && freeChatsUsed() + freeChallengesUsed() > 0 && streak().days > 0
  const later = () => {
    notNow()
    setSkipped(true)
    onNotNow()
  }

  const pane = () => {
    if (registration && !account && (page === 'sign-in' || (usedUp && page !== 'challenge')))
      return (
        <Register
          registration={registration}
          usedUp={usedUp}
          joining={joining}
          onSignIn={joining ? people.signInAndJoin : people.signIn}
          onBack={page === 'sign-in' ? later : undefined}
        />
      )
    if (page === 'challenge')
      return (
        <h2>
          {account
            ? "You've used all your 45-second challenges for today. You'll get more tomorrow."
            : "You've used your free 45-second challenges. Sign in to get more every day."}
        </h2>
      )
    if (page === 'modes')
      return (
        <>
          <Mascot />
          <h1 className="topic">What would you like to practise?</h1>
          <nav className="cards" aria-label="Choose a conversation">
            <Card name="Everyday chat" short="An easy talk about anything" tag="Solo" onClick={() => onOpen('everyday')} />
            <Card name="Job interview" short="Questions for the job you want" tag="Any job" onClick={() => onOpen('interview')} />
            {(Object.keys(SITUATIONS) as Situation[]).map((name) => (
              <Card key={name} {...SITUATIONS[name]} onClick={() => onOpen(name)} />
            ))}
          </nav>
          <div className="extras">
            {challengesLeft > 0 && <SpeakToday onChallenge={onChallenge} />}
            <PractiseSounds onOpen={() => onOpen('sounds')} onChat={doneToday ? undefined : onChatWithSounds} />
          </div>
        </>
      )
    if (doneToday) return <h2>You've used all your chats for today. Come back tomorrow!</h2>
    if (page === 'interview') return <RolePicker onPick={(role, resume) => onStart('interview', { role, resume })} onBack={() => onOpen('home')} />
    if (page === 'everyday')
      return (
        <section className="briefing">
          <Mascot />
          <h2>Everyday chat</h2>
          <p>An easy talk about your day, your plans or anything you like. The coach asks, and you answer in your own time.</p>
          <p className="small">Your browser may ask for the microphone.</p>
          <nav aria-label="Start">
            <button className="main" onClick={() => onStart('everyday', isNew() ? { goal: 'everyday' } : undefined)}>
              Start speaking
            </button>
          </nav>
        </section>
      )
    if (page in SITUATIONS)
      return (
        <Briefing key={page} situation={page as Situation} onStart={(options) => onStart(page as Situation, options)} onBack={() => onOpen('home')} />
      )
    return <Welcome onStart={onStart} />
  }

  const atHome = page === 'home' || (page === 'sign-in' && account !== null)
  return (
    <main className="start">
      {(message || people.problem) && (
        <p className="notice" role="alert">
          {people.problem || message}
        </p>
      )}
      {atHome && !usedUp && !welcoming ? (
        <Home
          left={left}
          doneToday={doneToday}
          canChallenge={challengesLeft > 0}
          onStart={onStart}
          onWelcome={() => setWelcoming(true)}
          onOpen={onOpen}
        />
      ) : (
        <div className="choose pane">{pane()}</div>
      )}
      {offerToSave && !welcoming && (
        <section className="invite" aria-label="Save your streak">
          <p>Save your streak and your reports, and see how your English changes over time. It's free.</p>
          <div>
            <button onClick={() => onOpen('sign-in')}>Save your streak</button>
            <button className="quiet" onClick={later}>
              Not now
            </button>
          </div>
        </section>
      )}
      <footer className="small">
        <p>
          Your voice goes to Sarvam, which turns it into text. Your recordings stay in this tab and are deleted when you end the
          chat. {account ? 'Your account keeps your reports, phrases and streak.' : 'Only this browser remembers your phrases and streak.'}{' '}
          <a href="/privacy.html">What we keep</a>
        </p>
        <Forget onForget={() => setForgotten((now) => !now)} />
      </footer>
    </main>
  )
}

type CardProps = { name: string; short: string; tag?: string; people?: readonly string[]; onClick: () => void }

function Card({ name, short, tag, people = [], onClick }: CardProps) {
  return (
    <button onClick={onClick}>
      <span>{name}</span>
      <span className="small">{short}</span>
      {tag && <span className="badge">{tag}</span>}
      {people.length > 0 && (
        <span className="faces" aria-hidden="true">
          {people.map((person) => (
            <Face key={person} name={person} />
          ))}
        </span>
      )}
    </button>
  )
}
