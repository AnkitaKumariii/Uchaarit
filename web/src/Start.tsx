import { useEffect, useState } from 'react'
import type { useAccount } from './account'
import { freeChatsUsed, notNow, saidNotNow } from './freeChats'
import { isNew, type Phrase, streak } from './memory'
import { NextTime } from './NextTime'
import { Register } from './Register'
import { SignedIn } from './SignedIn'
import type { Mode } from './useConversation'
import { type Goal, Welcome } from './Welcome'

type Props = {
  message: string
  people: ReturnType<typeof useAccount>
  onStart: (mode: Mode, options?: { phrase?: Phrase; goal?: Goal }) => void
}

export function Start({ message, people, onStart }: Props) {
  const { registration, account, watch } = people
  const [registering, setRegistering] = useState(false)
  const [, setForgotten] = useState(false)
  useEffect(watch, [watch]) // This page also opens after each chat, so the number of chats left is right.

  const freeLeft = registration && !account ? Math.max(0, registration.free_chats - freeChatsUsed()) : null
  const usedUp = freeLeft === 0
  const doneToday = account?.chats_left === 0
  const canTalk = !usedUp && !doneToday

  return (
    <main className="start">
      <h1>Uchaarit</h1>
      <p className="lead">Speak English with a coach who lets you finish.</p>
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
          onBack={
            usedUp
              ? undefined
              : () => {
                  notNow()
                  setRegistering(false)
                }
          }
        />
      ) : doneToday ? (
        <h2>You've had all your chats for today. Come back tomorrow!</h2>
      ) : isNew() ? (
        <Welcome onStart={(mode, goal) => onStart(mode, { goal })} />
      ) : (
        <nav aria-label="Choose a conversation">
          <button className="main" onClick={() => onStart('everyday')}>
            Everyday chat
          </button>
          <button onClick={() => onStart('interview')}>Job interview</button>
        </nav>
      )}
      {!isNew() && (
        <NextTime
          onForget={() => setForgotten((now) => !now)}
          onTry={canTalk ? (phrase) => onStart(phrase.mode, { phrase }) : undefined}
        />
      )}
      {freeLeft !== null && !usedUp && !registering && (
        <Invite left={freeLeft} onRegister={() => setRegistering(true)} />
      )}
      {account && (
        <SignedIn
          name={account.name}
          email={account.email}
          chatsLeft={account.chats_left}
          onSignOut={people.signOut}
          onDelete={people.remove}
        />
      )}
      <p className="small">
        Your voice is sent to Sarvam to be understood. Your takes stay in this tab and are gone when you end the
        conversation. {account ? 'Your account' : 'Only this browser'} remembers your phrases and streak.{' '}
        {registration && <a href="/privacy.html">What we keep</a>}
      </p>
    </main>
  )
}

/** For a visitor with free chats left: an offer to save the streak, once they have one, or a quiet way to sign in. */
function Invite({ left, onRegister }: { left: number; onRegister: () => void }) {
  const [skipped, setSkipped] = useState(saidNotNow)

  if (!skipped && freeChatsUsed() > 0 && streak().days > 0)
    return (
      <section className="invite" aria-label="Save your streak">
        <p>Save your streak, so that it stays with you on any device. It's free.</p>
        <div>
          <button onClick={onRegister}>Save your streak</button>
          <button
            className="quiet"
            onClick={() => {
              notNow()
              setSkipped(true)
            }}
          >
            Not now
          </button>
        </div>
      </section>
    )

  return (
    <p className="small sign-in">
      {left === 1 ? '1 free chat' : `${left} free chats`} left.{' '}
      <button className="quiet" onClick={onRegister}>
        Sign in
      </button>
    </p>
  )
}
