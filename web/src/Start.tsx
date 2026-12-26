import { useEffect, useState } from 'react'
import type { useAccount } from './account'
import { PractiseSounds } from './Pronunciation'
import type { SoundSet } from './sounds'
import { SpeakToday } from './SpeakToday'
import type { Topic } from './topics'
import { Briefing } from './Briefing'
import { Example } from './Example'
import { freeChallengesUsed, freeChatsUsed, notNow, saidNotNow } from './freeChats'
import { isNew, next, streak } from './memory'
import { NextTime } from './NextTime'
import { Register } from './Register'
import { RolePicker } from './Role'
import { CoachSettings } from './Settings'
import { SignedIn } from './SignedIn'
import { SITUATIONS } from './situations'
import type { Mode, Options, Situation } from './useConversation'
import { Welcome } from './Welcome'

type Props = {
  message: string
  people: ReturnType<typeof useAccount>
  keeping: boolean // They want to sign in to keep the report they just saw.
  onNotNow: () => void
  onProgress: () => void
  onStart: (mode: Mode, options?: Options) => void
  onChallenge: (topic?: Topic) => void
  onSounds: (sets: SoundSet[]) => void
}

export function Start({ message, people, keeping, onNotNow, onProgress, onStart, onChallenge, onSounds }: Props) {
  const { registration, account, watch } = people
  const [registering, setRegistering] = useState(keeping)
  const [pickingRole, setPickingRole] = useState(false)
  const [situation, setSituation] = useState<Situation | null>(null)
  const [skipped, setSkipped] = useState(saidNotNow)
  const [, setForgotten] = useState(false)
  useEffect(watch, [watch]) // This page also opens after each chat, so the number of chats left is right.

  const freeLeft = registration && !account ? Math.max(0, registration.free_chats - freeChatsUsed()) : null
  const challengesLeft = account
    ? account.challenges_left
    : registration
      ? registration.free_challenges - freeChallengesUsed()
      : Infinity
  const usedUp = freeLeft === 0
  const doneToday = account?.chats_left === 0
  const canTalk = !usedUp && !doneToday
  const canRegister = freeLeft !== null && !usedUp && !registering
  const offerToSave = canRegister && !skipped && freeChatsUsed() + freeChallengesUsed() > 0 && streak().days > 0
  const choosing = !registering && !pickingRole && !situation
  const comesBack = next() !== undefined || streak().days > 0

  const later = () => {
    notNow()
    onNotNow()
    setSkipped(true)
    setRegistering(false)
  }

  return (
    <main className="start">
      <header>
        <p className="wordmark">Uchaarit</p>
        {canRegister && (
          <p className="sign-in">
            <span>{chats(freeLeft, 'free chat')} left</span>
            <button onClick={() => setRegistering(true)}>Sign in</button>
          </p>
        )}
        {account && (
          <p className="sign-in">
            <span>{chats(account.chats_left, 'chat')} left today</span>
            <button onClick={onProgress}>Progress</button>
          </p>
        )}
      </header>

      <div className="split">
        <div className="choose">
          <h1>Speak English with a coach who lets you finish.</h1>
          {(message || people.problem) && (
            <p className="notice" role="alert">
              {people.problem || message}
            </p>
          )}
          {registration && !account && (usedUp || registering) ? (
            <Register
              registration={registration}
              usedUp={usedUp}
              onSignIn={people.signIn}
              onBack={usedUp ? undefined : later}
            />
          ) : doneToday ? (
            <h2>You've had all your chats for today. Come back tomorrow!</h2>
          ) : isNew() ? (
            <Welcome onStart={onStart} />
          ) : pickingRole ? (
            <RolePicker onPick={(role) => onStart('interview', { role })} onBack={() => setPickingRole(false)} />
          ) : situation ? (
            <Briefing
              situation={situation}
              onStart={(options) => onStart(situation, options)}
              onBack={() => setSituation(null)}
            />
          ) : (
            <nav aria-label="Choose a conversation">
              <button className="main" onClick={() => onStart('everyday')}>
                Everyday chat
              </button>
              <button onClick={() => setPickingRole(true)}>Job interview</button>
              {(Object.keys(SITUATIONS) as Situation[]).map((name) => (
                <button key={name} onClick={() => setSituation(name)}>
                  {SITUATIONS[name].name}
                </button>
              ))}
            </nav>
          )}
          {canTalk && !registering && <CoachSettings />}
          {choosing &&
            (challengesLeft > 0 ? (
              <SpeakToday onChallenge={onChallenge} />
            ) : (
              <p className="small">
                {account
                  ? "You've had your 45-second challenges for today. New ones come tomorrow."
                  : 'You have used your free 45-second challenges. Sign in for more every day.'}
              </p>
            ))}
          {!usedUp && choosing && <PractiseSounds onOpen={onSounds} />}
          {offerToSave && (
            <section className="invite" aria-label="Save your streak">
              <p>Save your streak and your reports, and see how your English changes. It's free.</p>
              <div>
                <button onClick={() => setRegistering(true)}>Save your streak</button>
                <button className="quiet" onClick={later}>
                  Not now
                </button>
              </div>
            </section>
          )}
        </div>

        <div className="panel">
          {comesBack ? (
            <NextTime
              onForget={() => setForgotten((now) => !now)}
              onTry={canTalk ? (phrase) => onStart(phrase.mode, { phrase }) : undefined}
            />
          ) : (
            <Example />
          )}
        </div>
      </div>

      <footer>
        <p className="small">
          Your voice is sent to Sarvam to be understood. Your takes stay in this tab and are gone when you end the
          conversation. {account ? 'Your account keeps your reports, phrases and streak.' : 'Only this browser remembers your phrases and streak.'}{' '}
          <a href="/privacy.html">What we keep</a>
        </p>
        {account && (
          <SignedIn name={account.name} email={account.email} onSignOut={people.signOut} onDelete={people.remove} />
        )}
      </footer>
    </main>
  )
}

const chats = (count: number, name: string) => (count === 1 ? `1 ${name}` : `${count} ${name}s`)
