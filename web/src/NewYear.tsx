import { useEffect, useRef, useState } from 'react'
import { draw, HEIGHT, WIDTH } from './certificate'
import { count, dateOf, type Offer, type Run } from './resolution'

type Props = {
  offer: Offer
  run: Run | null // None if they have not joined.
  name: string // From their account. Empty for visitors.
  onJoin: () => void
  onShoutout: (name: string | null) => void
}

/** One 45-second talk a day, up to the certificate. */
export function NewYear({ offer, run, name, onJoin, onShoutout }: Props) {
  const [open, setOpen] = useState(false)
  const [written, setWritten] = useState(name)
  if (!run && !offer.open) return null
  const finished = run?.state === 'finished'
  const show = (
    <button className={finished && !open ? undefined : 'quiet'} aria-expanded={open} onClick={() => setOpen(!open)}>
      {open ? 'Hide the certificate' : finished ? 'Get your certificate' : 'See the certificate'}
    </button>
  )

  return (
    <section className="today new-year" aria-label="New Year challenge">
      <h2>New Year challenge</h2>
      {!run ? (
        <>
          <p>
            Speak for 45 seconds a day, for {offer.length} days. Finish to earn a certificate, and a shoutout from us if you
            want one.
          </p>
          <p className="small">
            {offer.starts_in > 0 ? `It starts on ${dateOf(offer.starts)}.` : `Join by ${dateOf(offer.last_start)}.`} You can miss
            up to {count(offer.misses)}.
          </p>
          <div>
            <button onClick={onJoin}>Join the challenge</button>
            {show}
          </div>
        </>
      ) : (
        <>
          <Dots done={run.days} of={offer.length} />
          <p>{howItGoes(run, offer)}</p>
          <div>
            {run.state === 'over' ? offer.open && <button onClick={onJoin}>Start again</button> : show}
          </div>
        </>
      )}
      {open && run?.state !== 'over' && (
        <>
          {finished && (
            <label>
              Name on the certificate
              <input value={written} maxLength={60} onChange={(event) => setWritten(event.target.value)} />
            </label>
          )}
          <Certificate
            name={(finished ? written : name).trim() || 'Your name'}
            days={offer.length}
            first={(finished && run.first) || offer.starts}
            last={(finished && run.last) || after(offer.starts, offer.length - 1)}
            sample={!finished}
          />
        </>
      )}
      {finished && <Shoutout agreed={run.shoutout} name={written.trim()} onChange={onShoutout} />}
    </section>
  )
}

function howItGoes(run: Run, offer: Offer): string {
  if (run.state === 'finished') return `You spoke on ${count(offer.length)}. Well done!`
  if (run.state === 'over')
    return `You missed more than ${count(offer.misses)}, so this round is over. You spoke on ${count(run.days)}.`
  if (run.starts_in > 0) return `You're in! It starts in ${count(run.starts_in)}. You can practise with any topic until then.`
  const misses = run.can_miss > 0 ? `You can still miss ${count(run.can_miss)}.` : "You can't miss any more days."
  return `${run.days} of ${count(offer.length)} done. ${
    run.today ? 'Today counts, so come back tomorrow.' : 'Speak on any topic for the full 45 seconds, and today counts.'
  } ${misses}`
}

function after(day: string, days: number): string {
  return new Date(Date.parse(day) + days * 86_400_000).toISOString().slice(0, 10)
}

function Dots({ done, of }: { done: number; of: number }) {
  return (
    <ol className="days-done" role="img" aria-label={`${done} of ${count(of)} done`}>
      {Array.from({ length: of }, (_, i) => (
        <li key={i} data-done={i < done} />
      ))}
    </ol>
  )
}

type CertificateProps = { name: string; days: number; first: string; last: string; sample: boolean }

function Certificate({ name, days, first, last, sample }: CertificateProps) {
  const canvas = useRef<HTMLCanvasElement>(null)
  const [failed, setFailed] = useState(false)
  useEffect(() => {
    // Drawn out of sight first, so that a slow drawing never lands on top of a newer one.
    const sheet = document.createElement('canvas')
    sheet.width = WIDTH
    sheet.height = HEIGHT
    let gone = false
    draw(sheet, { name, days, first, last, sample }).then(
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
  }, [name, days, first, last, sample])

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
        aria-label={`${sample ? 'Sample certificate' : 'Certificate'} for ${name}, ${count(days)}`}
      />
      {!sample && (
        <div>
          <button onClick={download}>Download it</button>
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
