import { useEffect, useRef, useState } from 'react'
import { draw, HEIGHT, WIDTH } from './certificate'
import { count, dateOf, type Offer, type Run } from './resolution'

type Props = {
  offer: Offer
  run: Run | null // None if they have not joined.
  ready: boolean // The server has answered. Until then, this is what the browser remembers.
  name: string // From their account. Empty for visitors.
  onJoin: () => void
  onSpeak?: () => void // Missing if they have no talks left today.
  onShoutout: (name: string | null) => void
}

/** One 45-second talk a day, up to the certificate: a strip on top of the start page, and the rest when they ask for it. */
export function NewYear({ offer, run, ready, name, onJoin, onSpeak, onShoutout }: Props) {
  const more = useRef<HTMLDialogElement>(null)
  const [open, setOpen] = useState(false)
  if (run ? run.state === 'over' && !offer.open : !offer.open) return null
  const finished = run?.state === 'finished'
  const show = () => {
    setOpen(true)
    more.current?.showModal()
  }
  const speakNow = run?.state === 'on' && run.starts_in === 0 && !run.today && (onSpeak || !ready)

  return (
    <aside className="strip" aria-label="New Year challenge">
      <div>
        <p>
          <b>New Year challenge</b> <span>{run ? howItGoes(run, offer) : invitation(offer)}</span>
        </p>
        {run && !finished && <Days done={run.days} of={offer.length} />}
        <div className="actions">
          {!run && <button disabled={!ready} onClick={onJoin}>Join</button>}
          {run?.state === 'over' && <button disabled={!ready} onClick={onJoin}>Start again</button>}
          {speakNow && <button disabled={!ready} onClick={onSpeak}>Speak now</button>}
          {run?.state !== 'over' && (
            <button className={finished ? undefined : 'quiet'} disabled={finished && !ready} onClick={show}>
              {finished ? 'Get your certificate' : 'See the certificate'}
            </button>
          )}
        </div>
      </div>
      <dialog ref={more} aria-label="New Year challenge" onClose={() => setOpen(false)}>
        {open && <More offer={offer} run={run} name={name} onShoutout={onShoutout} onClose={() => more.current?.close()} />}
      </dialog>
    </aside>
  )
}

type MoreProps = Pick<Props, 'offer' | 'run' | 'name' | 'onShoutout'> & { onClose: () => void }

function More({ offer, run, name, onShoutout, onClose }: MoreProps) {
  const [written, setWritten] = useState(name)
  const finished = run?.state === 'finished'
  return (
    <>
      <header>
        <h2>{finished ? 'You finished the New Year challenge!' : 'What you get at the end'}</h2>
        <button onClick={onClose}>Close</button>
      </header>
      {finished ? (
        <label>
          Name on the certificate
          <input value={written} maxLength={60} onChange={(event) => setWritten(event.target.value)} />
        </label>
      ) : (
        <p>
          Speak for 45 seconds a day, on {offer.length} days. You can miss up to {count(offer.misses)}. Any topic counts, if you
          go on for the full 45 seconds.
        </p>
      )}
      <Certificate
        name={finished ? written.trim() : ''}
        days={offer.length}
        last={(finished && run.last) || after(offer.starts, offer.length - 1)}
      />
      {finished && <Shoutout agreed={run.shoutout} name={written.trim()} onChange={onShoutout} />}
    </>
  )
}

function invitation(offer: Offer): string {
  const when = offer.starts_in > 0 ? `It starts in ${count(offer.starts_in)}.` : `Join by ${dateOf(offer.last_start)}.`
  return `Speak for 45 seconds a day, for ${offer.length} days, and earn a certificate. ${when}`
}

function howItGoes(run: Run, offer: Offer): string {
  if (run.state === 'finished') return `You spoke on ${count(offer.length)}. Well done!`
  if (run.state === 'over')
    return `You missed more than ${count(offer.misses)}, so this round is over. You spoke on ${count(run.days)}.`
  if (run.starts_in > 0) return `You're in! It starts in ${count(run.starts_in)}.`
  const misses = run.can_miss > 0 ? `You can still miss ${count(run.can_miss)}.` : "You can't miss any more days."
  return `${run.days} of ${count(offer.length)} done. ${
    run.today ? 'Come back tomorrow.' : 'Speak for the full 45 seconds today.'
  } ${misses}`
}

function after(day: string, days: number): string {
  return new Date(Date.parse(day) + days * 86_400_000).toISOString().slice(0, 10)
}

function Days({ done, of }: { done: number; of: number }) {
  return (
    <ol className="days-done" role="img" aria-label={`${done} of ${count(of)} done`}>
      {Array.from({ length: of }, (_, i) => (
        <li key={i} data-done={i < done} />
      ))}
    </ol>
  )
}

/** Without a name, it is a sample. */
function Certificate({ name, days, last }: { name: string; days: number; last: string }) {
  const canvas = useRef<HTMLCanvasElement>(null)
  const [failed, setFailed] = useState(false)
  useEffect(() => {
    // Drawn out of sight first, so that a slow drawing never lands on top of a newer one.
    const sheet = document.createElement('canvas')
    sheet.width = WIDTH
    sheet.height = HEIGHT
    let gone = false
    draw(sheet, { name, days, last }).then(
      () => {
        if (gone) return
        canvas.current?.getContext('2d')?.drawImage(sheet, 0, 0)
        setFailed(false)
      },
      (error) => {
        console.warn(error)
        if (!gone) setFailed(true)
      },
    )
    return () => {
      gone = true
    }
  }, [name, days, last])

  const download = () =>
    canvas.current?.toBlob((picture) => {
      if (!picture) return
      const link = document.createElement('a')
      link.href = URL.createObjectURL(picture)
      link.download = 'uchaarit-new-year-certificate.png'
      link.click()
      setTimeout(() => URL.revokeObjectURL(link.href), 10_000)
    }, 'image/png')

  if (failed)
    return (
      <p className="notice" role="alert">
        The certificate could not be drawn. Please reload the page and try again.
      </p>
    )
  return (
    <>
      <canvas
        ref={canvas}
        width={WIDTH}
        height={HEIGHT}
        role="img"
        aria-label={name ? `Certificate for ${name}, ${count(days)}` : 'Sample certificate'}
      />
      {name && (
        <div>
          <button className="main" onClick={download}>
            Download it
          </button>
        </div>
      )}
    </>
  )
}

function Shoutout({ agreed, name, onChange }: { agreed: string | null; name: string; onChange: Props['onShoutout'] }) {
  if (agreed)
    return (
      <>
        <p>Thank you! We may post this name: {agreed}.</p>
        <div>
          <button className="quiet" onClick={() => onChange(null)}>
            Don't post my name
          </button>
        </div>
      </>
    )
  return (
    <>
      <p>Would you like a shoutout? We would post your name on our social media and say that you finished. Nothing else.</p>
      <div>
        <button disabled={!name} onClick={() => onChange(name)}>
          Yes, post "{name}"
        </button>
      </div>
    </>
  )
}
