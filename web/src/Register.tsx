import { useEffect, useRef, useState } from 'react'
import type { Registration } from './account'
import { Mascot } from './Mascot'

type Google = {
  accounts: {
    id: {
      initialize: (options: { client_id: string; callback: (answer: { credential: string }) => void }) => void
      renderButton: (parent: HTMLElement, options: Record<string, string | number>) => void
    }
  }
}

declare global {
  interface Window {
    google?: Google
  }
}

let loading: Promise<Google> | undefined

/** Google's script loads only when someone wants to register, so other visitors are not seen by Google. */
function loadGoogle(): Promise<Google> {
  loading ??= new Promise<Google>((resolve, reject) => {
    const script = document.createElement('script')
    script.src = 'https://accounts.google.com/gsi/client'
    script.onload = () => (window.google ? resolve(window.google) : reject(new Error('Google did not load')))
    script.onerror = () => reject(new Error('Google did not load'))
    document.head.append(script)
  }).catch((error) => {
    loading = undefined // So that they can try again.
    throw error
  })
  return loading
}

type Props = { registration: Registration; usedUp: boolean; joining: boolean; onSignIn: (credential: string) => void; onBack?: () => void }

export function Register({ registration, usedUp, joining, onSignIn, onBack }: Props) {
  const [adult, setAdult] = useState(false)
  const [failed, setFailed] = useState(false)
  const button = useRef<HTMLDivElement>(null)

  useEffect(() => {
    let gone = false
    loadGoogle()
      .then(({ accounts }) => {
        if (gone || !button.current) return
        accounts.id.initialize({
          client_id: registration.client_id,
          callback: ({ credential }) => onSignIn(credential),
        })
        accounts.id.renderButton(button.current, { theme: 'outline', size: 'large', text: 'continue_with' })
      })
      .catch(() => !gone && setFailed(true))
    return () => {
      gone = true
    }
  }, [registration.client_id, onSignIn])

  return (
    <section className="register" aria-labelledby="register">
      <Mascot />
      <h2 id="register">
        {joining
          ? 'Sign in to join the New Year challenge'
          : usedUp
            ? `You've used your ${registration.free_chats} free chats`
            : 'Keep your progress'}
      </h2>
      <p>
        {joining ? 'We count your days in your account. ' : usedUp ? 'Register to keep talking. ' : ''}It's free. You get {registration.chats_a_day} chats and{' '}
        {registration.challenges_a_day} short challenges every day, and your reports, streak and phrases stay with you on any device.
      </p>
      <label>
        <input type="checkbox" checked={adult} onChange={(event) => setAdult(event.target.checked)} />
        I am 18 or older
      </label>
      <div className="google" ref={button} inert={!adult} />
      {failed && (
        <p className="notice" role="alert">
          Google sign-in could not load. Check your connection, open this page in Chrome and try again.
        </p>
      )}
      <p className="small">
        We get only your name and email from Google. <a href="/privacy.html">What we keep</a>
      </p>
      {onBack && (
        <button className="quiet" onClick={onBack}>
          Not now
        </button>
      )}
    </section>
  )
}
