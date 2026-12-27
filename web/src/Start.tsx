import { useEffect, useState } from 'react'
import type { useAccount } from './account'
import { PractiseSounds } from './Pronunciation'
import { keep } from './settings'
import { SpeakToday } from './SpeakToday'
import type { Topic } from './topics'
import { Briefing } from './Briefing'
import { Example } from './Example'
import { Cloud } from './Cloud'
import { Face } from './People'
import { freeChallengesUsed, freeChatsUsed, notNow, saidNotNow } from './freeChats'
import { isNew, next, streak } from './memory'
import { Mascot } from './Mascot'
import { NewYear } from './NewYear'
import { NextTime } from './NextTime'
import { Register } from './Register'
import { RolePicker } from './Role'
import { SettingsMenu } from './Settings'
import { SignedIn } from './SignedIn'
import { SITUATIONS } from './situations'
import type { Mode, Options, Situation } from './useConversation'
import { Welcome } from './Welcome'
import { Wordmark } from './Wordmark'

type Props = {
  message: string
  people: ReturnType<typeof useAccount>
  keeping: boolean // They want to sign in to keep the report they just saw.
  onNotNow: () => void
  onProgress: () => void
  onStart: (mode: Mode, options?: Options) => void
  onChallenge: (topic?: Topic) => void
  onSounds: () => void
}

export function Start({ message, people, keeping, onNotNow, onProgress, onStart, onChallenge, onSounds }: Props) {
  const { registration, account, watch } = people
  const [registering, setRegistering] = useState(keeping)
  const [joining, setJoining] = useState(false) // They want to join the New Year challenge once they are signed in.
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
    setJoining(false)
  }

  return (
    <>
      {choosing && registration && (
        <NewYear
          key={account?.email}
          offer={registration.new_year}
          run={account?.new_year ?? null}
          name={account?.name ?? ''}
          onJoin={() => {
            if (account) return void people.joinNewYear()
            setJoining(true)
            setRegistering(true)
          }}
          onSpeak={challengesLeft > 0 ? () => onChallenge() : undefined}
          onShoutout={people.setShoutout}
        />
      )}
      <main className="start">
        <header>
          <Wordmark />
          <div className="controls">
            {canTalk && <SettingsMenu />}
            {canRegister && (
              <>
                <span>
                  {freeLeft} <i>{freeLeft === 1 ? 'free chat' : 'free chats'}</i> left
                </span>
                <button onClick={() => setRegistering(true)}>Sign in</button>
              </>
            )}
            {account && (
              <>
                <span>
                  {account.chats_left} <i>{account.chats_left === 1 ? 'chat' : 'chats'}</i> left <i>today</i>
                </span>
                <button onClick={onProgress}>Progress</button>
              </>
            )}
          </div>
        </header>

        <div className="split">
          <div className="choose">
            <h1 className={isNew() ? undefined : 'home'}>Speak English with a coach who lets you finish.</h1>
            {(message || people.problem) && (
              <p className="notice" role="alert">
                {people.problem || message}
              </p>
            )}
            {registration && !account && (usedUp || registering) ? (
              <Register
                registration={registration}
                usedUp={usedUp}
                joining={joining}
                onSignIn={joining ? people.signInAndJoin : people.signIn}
                onBack={usedUp && !registering ? undefined : later}
              />
            ) : doneToday ? (
              <h2>You've used all your chats for today. Come back tomorrow!</h2>
            ) : isNew() ? (
              <Welcome onStart={onStart} />
            ) : pickingRole ? (
              <RolePicker onPick={(role, resume) => onStart('interview', { role, resume })} onBack={() => setPickingRole(false)} />
            ) : situation ? (
              <Briefing
                situation={situation}
                onStart={(options) => onStart(situation, options)}
                onBack={() => setSituation(null)}
              />
            ) : (
              <nav className="cards" aria-label="Choose a conversation">
                <Card name="Everyday chat" short="An easy talk about anything" tag="Solo" first onClick={() => onStart('everyday')} />
                <Card name="Job interview" short="Questions for the job you want" tag="Any job" onClick={() => setPickingRole(true)} />
                {(Object.keys(SITUATIONS) as Situation[]).map((name) => (
                  <Card key={name} {...SITUATIONS[name]} onClick={() => setSituation(name)} />
                ))}
              </nav>
            )}
            {choosing && (
              <div className="extras">
                {challengesLeft > 0 ? (
                  <SpeakToday onChallenge={onChallenge} />
                ) : (
                  <p className="small">
                    {account
                      ? "You've used all your 45-second challenges for today. You'll get more tomorrow."
                      : "You've used your free 45-second challenges. Sign in to get more every day."}
                  </p>
                )}
                {!usedUp && (
                  <PractiseSounds
                    onOpen={onSounds}
                    onChat={
                      canTalk
                        ? () => {
                            keep({ sounds: 'on' })
                            onStart('everyday')
                          }
                        : undefined
                    }
                  />
                )}
              </div>
            )}
            {offerToSave && (
              <section className="invite" aria-label="Save your streak">
                <p>Save your streak and your reports, and see how your English changes over time. It's free.</p>
                <div>
                  <button onClick={() => setRegistering(true)}>Save your streak</button>
                  <button className="quiet" onClick={later}>
                    Not now
                  </button>
                </div>
              </section>
            )}
          </div>

          <div className="thinking">
            <div className="panel thought">
              <Cloud />
              {comesBack ? (
                <NextTime
                  onForget={() => setForgotten((now) => !now)}
                  onTry={canTalk ? (phrase) => onStart(phrase.mode, { phrase }) : undefined}
                />
              ) : (
                <Example />
              )}
            </div>
            <div className="trail" aria-hidden="true">
              <i />
              <i />
              <i />
            </div>
            <Mascot />
          </div>
        </div>

        <footer>
          <p className="small">
            Your voice goes to Sarvam, which turns it into text. Your recordings stay in this tab and are deleted when you end
            the chat. {account ? 'Your account keeps your reports, phrases and streak.' : 'Only this browser remembers your phrases and streak.'}{' '}
            <a href="/privacy.html">What we keep</a>
          </p>
          {account && (
            <SignedIn name={account.name} email={account.email} onSignOut={people.signOut} onDelete={people.remove} />
          )}
        </footer>
      </main>
    </>
  )
}

type CardProps = { name: string; short: string; tag?: string; people?: readonly string[]; first?: boolean; onClick: () => void }

function Card({ name, short, tag, people = [], first, onClick }: CardProps) {
  return (
    <button className={first ? 'first' : undefined} data-feel={first ? 'happy' : undefined} onClick={onClick}>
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
