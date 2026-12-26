import { useEffect, useRef, useState } from 'react'
import { Mic } from './audio'
import { explain } from './useConversation'

const ENOUGH = 400 // Milliseconds of voice before we say that we hear them.

/** For someone who wants to be sure of their microphone before the first question. Nothing they say here is sent. */
export function MicCheck() {
  const [state, setState] = useState<'off' | 'opening' | 'open' | 'heard'>('off')
  const [problem, setProblem] = useState('')
  const bar = useRef<HTMLSpanElement>(null)
  const mic = useRef<Mic | null>(null)
  const gone = useRef(false)

  useEffect(() => {
    gone.current = false
    return () => {
      gone.current = true
      mic.current?.close()
      mic.current = null
    }
  }, [])

  const open = state === 'open' || state === 'heard'
  useEffect(() => {
    if (!open) return
    let frame = 0
    let last = performance.now()
    let voice = 0
    let height = 0
    const look = (now: number) => {
      const level = mic.current?.level() ?? 0
      if (level > 0) voice += now - last
      last = now
      if (voice > ENOUGH) setState('heard')
      height += (level - height) * 0.3
      bar.current?.style.setProperty('scale', `${Math.max(0.02, height)} 1`)
      frame = requestAnimationFrame(look)
    }
    frame = requestAnimationFrame(look)
    return () => cancelAnimationFrame(frame)
  }, [open])

  const start = async () => {
    setState('opening')
    setProblem('')
    try {
      const opened = await Mic.open(() => {})
      if (gone.current) return opened.close()
      mic.current = opened
      setState('open')
    } catch (error) {
      setProblem(explain(error))
      setState('off')
    }
  }

  return (
    <div className="mic-check">
      {open ? (
        <>
          <p role="status">{state === 'heard' ? 'We can hear you. Your microphone works.' : 'Say something, such as your name.'}</p>
          <div>
            <span ref={bar} />
          </div>
        </>
      ) : (
        <button className="quiet" onClick={start} disabled={state === 'opening'}>
          Check my microphone first
        </button>
      )}
      {problem && (
        <p className="notice" role="alert">
          {problem}
        </p>
      )}
    </div>
  )
}
