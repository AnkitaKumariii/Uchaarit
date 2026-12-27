import { useCallback, useEffect, useRef, useState } from 'react'
import { isAdult } from './age'
import { type Level, Mic, Speaker } from './audio'
import { nextCard } from './deck'
import type { Run } from './resolution'
import { answered, bringBack, due, type Phrase, recalled, remember } from './memory'
import type { Report } from './reports'
import type { Resume } from './resume'
import type { Role } from './roles'
import { follow, type Settings, settings } from './settings'
import type { Help, Listener } from './situations'
import { Tape } from './tape'
import type { Goal } from './Welcome'

export type Talk = 'everyday' | 'interview' // Alone with the coach.
export type Situation = 'standup' | 'discussion' | 'project' // With other people. See situations.ts.
export type Mode = Talk | Situation
export type Options = { phrase?: Phrase; goal?: Goal; role?: Role; resume?: Resume; listener?: Listener; help?: Help }
export type Turn = 'connecting' | 'listening' | 'thinking' | 'speaking' | 'reporting'

// said is null when nothing was wrong, and better is a fuller way to say the whole answer.
// aloud is the better words in their sentence. guess: their words were broken, and better is what they probably meant.
// instead_of is their own sentence, if better is a more natural way to say all of it.
export type Fix = { said: string | null; better: string; why: string; aloud: string; instead_of: string; guess: boolean }

export type Delivery = {
  words: number
  seconds: number
  long_pauses: number
  longest_pause: number
  words_between_pauses: number
  fillers: number
}

export type InMyLanguage = { language: string; text: string | null } // null while it is on its way, empty if it failed.

export type Unclear = { word: string; wanted: string; heard: string; tip: string }
export type Sounds = { wrong: Unclear[]; problem: '' | 'unchecked' | 'used_up' } // The clearest first.

export type Take = { text: string; delivery: Delivery | null; audio: string | null }

export type Doubt = '' | 'unchecked' | 'unclear' | 'unsure'

/** A mistake they may have made. The first listener wrote good English, and the second one did not. */
export type Perhaps = { said: string; better: string }

export type Answer = {
  number: number
  replySeconds: number | null
  first: Take
  second?: Take
  fixed?: boolean | null // Was the second take right? null when it could not be checked.
  feedback?: string // What the coach thought of the second take.
  recalled?: boolean // They got the phrase from last time right.
  selfFixed?: boolean // They put the mistake right before they heard the answer.
  explained?: InMyLanguage // The fix or the advice.
  advice?: string // What was missing from an interview answer.
  fix?: Fix | null // undefined while we wait, null when there is nothing to fix.
  doubt?: Doubt // Without a fix: why we can't say that the answer was right.
  perhaps?: Perhaps | null
  sounds?: Sounds // Its pronunciation, if they switched that on.
}

type ServerTake = Omit<Take, 'audio'> & { clip: { start: number; end: number } | null }

type Message<T> =
  | { type: 'state'; state: Turn }
  | { type: 'coach'; text: string; name: string } // The name of someone else who is talking, if it is not the coach.
  | { type: 'scene'; about: string }
  | { type: 'you' | 'hint' | 'notice'; text: string }
  | { type: 'answer'; number: number; take: T; reply_seconds: number | null }
  | { type: 'fix'; number: number; fix: Fix | null; doubt: Doubt; perhaps: Perhaps | null }
  | { type: 'recalled'; number: number }
  | { type: 'nudge'; number: number } // The coach asks them to fix it. The page must not show the answer yet.
  | { type: 'nudged'; number: number; right: boolean }
  | { type: 'advice'; number: number; text: string }
  | { type: 'done' } // The server has seen "I'm done", and waits for the last words.
  | { type: 'faint'; text: string } // Someone far away said this. It only counts if they press "I'm done".
  | { type: 'again'; question: string | null }
  | { type: 'second_take'; number: number; take: T; fixed: boolean | null; feedback: string; waiting: boolean }
  | { type: 'starters'; texts: string[] }
  | { type: 'own_language'; language: string | null; question: string } // null when they are back in English.
  | { type: 'sentence'; said: string } // What they said in their language. The coach says it in English next.
  | { type: 'translation'; of: string; language: string; text: string } // Of the coach's last words.
  | { type: 'explained'; number: number; language: string; text: string }
  | { type: 'retake'; spoken: boolean } // They are starting the answer again. Spoken if they said so, and did not tap.
  | { type: 'interrupted'; number: number | null } // The answer with this number goes on.
  | { type: 'report'; report: Report; kept: boolean } // Kept in their account.
  | { type: 'ended'; message: string }
  | ({ type: 'sounds'; number: number } & Sounds)
  | { type: 'audio_end' }

export type View = {
  turn: Turn
  coach: string
  name: string // Who said that, when other people take part.
  about: string // The topic of a group discussion.
  you: string
  hint: string
  notice: string
  again: string | null // The question being answered a second time.
  translation: (InMyLanguage & { of: string }) | null // Only shown under the words that it is of.
  language: string | null // The language they are using to get unstuck.
  said: string // What they said in it. Set while they have its English sentence to say.
  starters: string[] // Ways to begin the first answer of a new visitor.
  comparing: boolean // The coach waits while they listen to both takes.
  retaking: 'tapped' | 'spoken' | null // They took back what they had said, and have not begun again.
  finishing: boolean // They pressed "I'm done".
  faint: boolean // What is on the screen came from far away, so the coach has not taken it as their answer.
  nudge: number | null // The answer whose mistake they are putting right themselves.
  answers: Answer[]
}

const START: View = {
  turn: 'connecting',
  coach: '',
  name: '',
  about: '',
  you: '',
  hint: '',
  notice: '',
  again: null,
  translation: null,
  language: null,
  said: '',
  starters: [],
  comparing: false,
  retaking: null,
  finishing: false,
  faint: false,
  nudge: null,
  answers: [],
}

function update(view: View, message: Message<Take>): View {
  const change = (number: number, changes: Partial<Answer>) =>
    view.answers.map((a) => (a.number === number ? { ...a, ...changes } : a))

  switch (message.type) {
    case 'state':
      return message.state === 'listening'
        ? { ...view, turn: message.state, finishing: false }
        : { ...view, turn: message.state, hint: '', retaking: null, finishing: false, faint: false }
    case 'coach':
      return { ...view, coach: message.text, name: message.name, notice: '' }
    case 'scene':
      return { ...view, about: message.about }
    case 'you':
      return { ...view, you: message.text, hint: '', notice: '', faint: false, retaking: message.text ? null : view.retaking }
    case 'done':
      return { ...view, finishing: true, hint: '' }
    case 'faint':
      return { ...view, you: message.text, faint: true, hint: '' }
    case 'retake':
      return { ...view, faint: false, finishing: false, you: '', hint: '', notice: '', retaking: message.spoken ? 'spoken' : 'tapped' }
    case 'answer': {
      const { number, reply_seconds: replySeconds } = message
      return {
        ...view,
        you: '',
        hint: '',
        said: '',
        starters: [],
        comparing: false,
        answers: [...view.answers, { number, replySeconds, first: message.take }],
      }
    }
    case 'fix':
      return { ...view, answers: change(message.number, { fix: message.fix, doubt: message.doubt, perhaps: message.perhaps }) }
    case 'sounds':
      return { ...view, answers: change(message.number, { sounds: message }) }
    case 'recalled':
      return { ...view, answers: change(message.number, { recalled: true }) }
    case 'nudge':
      return { ...view, nudge: message.number }
    case 'nudged':
      return { ...view, nudge: null, answers: change(message.number, { selfFixed: message.right }) }
    case 'advice':
      return { ...view, answers: change(message.number, { advice: message.text }) }
    case 'again':
      return { ...view, again: message.question, comparing: false, you: '', hint: '', notice: '', said: '' }
    case 'own_language': {
      const { language, question: coach } = message
      return { ...view, language, coach, name: '', you: '', hint: '', notice: '', said: '' }
    }
    case 'sentence':
      return { ...view, said: message.said }
    case 'translation': // They may have hidden it, or picked another language since.
      return view.translation?.language === message.language ? { ...view, translation: message } : view
    case 'explained':
      return { ...view, answers: change(message.number, { explained: message }) }
    case 'second_take':
      return {
        ...view,
        again: null,
        comparing: message.waiting,
        you: '',
        hint: '',
        answers: change(message.number, { second: message.take, fixed: message.fixed, feedback: message.feedback }),
      }
    case 'interrupted': {
      const goesOn = view.answers.find((a) => a.number === message.number)
      return {
        ...view,
        you: goesOn?.first.text ?? '',
        again: goesOn ? null : view.again,
        nudge: goesOn ? null : view.nudge,
        answers: view.answers.filter((a) => a !== goesOn),
      }
    }
    case 'hint':
      return { ...view, hint: message.text }
    case 'starters':
      return { ...view, starters: message.texts }
    case 'notice':
      return { ...view, notice: message.text }
    default:
      return view
  }
}

/** What the coach's part of the screen says. */
export function coachWords({ turn, again, coach }: View): string {
  return (turn !== 'speaking' && again) || coach
}

export function explain(error: unknown): string {
  const name = error instanceof DOMException ? error.name : ''
  if (name === 'NotAllowedError')
    return 'The microphone is blocked. Click the icon next to the web address, allow the microphone, and try again.'
  if (name === 'NotFoundError') return 'No microphone was found. Connect one and try again.'
  return 'The microphone could not start. Try again in Chrome.'
}

type Live = { socket?: WebSocket; mic?: Mic; speaker?: Speaker; tape?: Tape; deaf?: boolean; answered?: boolean; result?: Result; unfollow?: () => void }
export type Result = { report: Report; kept: boolean; new_year?: Run | null } // Only a 45-second talk has the last one.

const WAIT_FOR_REPORT = 20_000 // Milliseconds.
const LATER = 2 // Days. A mistake the coach did not mention comes back after the ones it did.

export function useConversation(onFirstAnswer: () => void) {
  const [mode, setMode] = useState<Mode | null>(null)
  const [view, setView] = useState(START)
  const [{ help, listener }, setOptions] = useState<Options>({})
  const [ending, setEnding] = useState('')
  const [result, setResult] = useState<Result | null>(null)
  const live = useRef<Live>({})

  const stop = useCallback((message = '') => {
    const { socket, mic, speaker, tape, result, unfollow } = live.current
    live.current = {}
    unfollow?.()
    if (socket) {
      socket.onclose = socket.onmessage = null
      socket.close()
    }
    mic?.close()
    speaker?.close()
    tape?.erase()
    setMode(null)
    setEnding(message)
    setResult(result ?? null)
  }, [])

  const start = useCallback(
    async (chosen: Mode, { phrase, goal, role, resume, listener, help }: Options = {}) => {
      const alone = chosen === 'everyday' || chosen === 'interview'
      if (resume) phrase = goal = undefined // That interview has its own plan.
      else if (alone) phrase ??= due() // With other people, the coach does not choose the questions.
      const kind: Talk = alone ? chosen : 'everyday' // The chat in which their mistakes come back.
      const speaker = new Speaker()
      const tape = new Tape()
      const session: Live = { speaker, tape }
      live.current = session
      setView(START)
      setEnding('')
      setResult(null)
      setMode(chosen)
      setOptions({ help, listener })

      const send = (data: ArrayBuffer | string) => {
        if (session.socket?.readyState === WebSocket.OPEN) session.socket.send(data)
      }

      const tell = ({ level, speed, sounds }: Settings) => [`level:${level}`, `speed:${speed}`, `sounds:${sounds}`].forEach(send)
      session.unfollow = follow(tell)

      const hear = (block: ArrayBuffer) => {
        if (session.socket?.readyState !== WebSocket.OPEN) return
        // While they listen to a take, send silence so the coach doesn't hear it as speech.
        const heard = session.deaf ? new ArrayBuffer(block.byteLength) : block
        tape.add(heard)
        send(heard)
      }
      const keep = ({ clip, ...take }: ServerTake): Take => ({ ...take, audio: clip && tape.cut(clip) })

      try {
        session.mic = await Mic.open(hear)
      } catch (error) {
        if (live.current === session) stop(explain(error))
        return
      }
      if (live.current !== session) {
        session.mic.close()
        return
      }

      const scheme = location.protocol === 'https:' ? 'wss' : 'ws'
      const asked = new URLSearchParams({ deck: nextCard(), ...settings() })
      if (phrase) asked.set('phrase', '')
      else if (goal) asked.set('first', goal)
      if (role) asked.set('role', role)
      if (role && isAdult()) asked.set('adult', '')
      if (resume) asked.set('resume', '')
      if (listener) asked.set('listener', listener)
      const socket = new WebSocket(`${scheme}://${location.host}/talk/${chosen}?${asked}`)
      session.socket = socket
      socket.binaryType = 'arraybuffer'
      socket.onopen = () => {
        if (phrase) send(bringBack(phrase)) // The server waits for these two first, in this order.
        if (resume) send(JSON.stringify(resume))
        if (session.mic) send(session.mic.describe())
        tell(settings()) // They may have changed while it was connecting.
      }
      socket.onclose = () => stop('The connection to the coach was lost. Please try again.')
      socket.onmessage = ({ data }: MessageEvent<ArrayBuffer | string>) => {
        if (typeof data !== 'string') return speaker.play(data)
        const message = JSON.parse(data) as Message<ServerTake>
        if (message.type === 'ended') stop(message.message)
        else if (message.type === 'report') {
          session.result = message
          for (const mistake of message.report.mistakes) if (!mistake.mentioned) remember(mistake, kind, LATER)
        } else if (message.type === 'audio_end') speaker.whenFinished(() => send('playback_ended'))
        else {
          if (message.type === 'state' && message.state === 'reporting') {
            session.mic?.close()
            session.mic = undefined
            speaker.stop()
            socket.onclose = () => stop()
            setTimeout(() => live.current === session && stop(), WAIT_FOR_REPORT)
          }
          if (message.type === 'interrupted' || message.type === 'again') speaker.stop()
          if (message.type === 'answer') {
            answered(phrase)
            if (!session.answered) onFirstAnswer()
            session.answered = true
          }
          if (message.type === 'fix' && message.fix) remember(message.fix, kind)
          if (message.type === 'recalled' && phrase) recalled(phrase)
          // Cut the tape here and not in update, which React may run twice.
          const ready = 'take' in message ? { ...message, take: keep(message.take) } : message
          setView((now) => update(now, ready))
        }
      }
    },
    [stop, onFirstAnswer],
  )

  /** With an answer, the server first writes a report. It then says that the chat has ended. */
  const end = useCallback(() => {
    const { socket, answered } = live.current
    if (!answered || socket?.readyState !== WebSocket.OPEN) return stop()
    socket.send('end')
  }, [stop])
  const done = useCallback(() => live.current.socket?.send('done'), [])
  const skip = useCallback(() => live.current.socket?.send('skip'), [])
  const heardBoth = useCallback(() => live.current.socket?.send('heard_both'), [])
  const retake = useCallback(() => live.current.socket?.send('retake'), [])
  const sayIn = useCallback((code: string) => live.current.socket?.send(code), [])
  /** The server knows which words are on the screen. */
  const translate = useCallback((language: string) => {
    setView((now) => ({ ...now, translation: { of: coachWords(now), language, text: null } }))
    live.current.socket?.send(`translate ${language}`)
  }, [])
  const hideTranslation = useCallback(() => setView((now) => ({ ...now, translation: null })), [])
  const explainIn = useCallback((number: number, language: string) => {
    const explained = { language, text: null }
    setView((now) => ({ ...now, answers: now.answers.map((a) => (a.number === number ? { ...a, explained } : a)) }))
    live.current.socket?.send(`explain ${language}`)
  }, [])
  const again = useCallback(() => {
    live.current.speaker?.stop()
    live.current.socket?.send('again')
  }, [])
  const setDeaf = useCallback((deaf: boolean) => {
    live.current.deaf = deaf
  }, [])
  const { turn } = view
  /** Only the voice whose turn it is. The microphone is always measured, so that it knows the room before your turn. */
  const level: Level = useCallback(() => {
    const { mic, speaker, deaf } = live.current
    const you = mic?.level() ?? 0
    if (turn === 'speaking') return speaker?.level() ?? 0
    return turn === 'listening' && !deaf ? you : 0
  }, [turn])

  useEffect(() => () => stop(), [stop])

  return { mode, help, listener, view, ending, result, start, end, done, retake, again, skip, heardBoth, sayIn, translate, hideTranslation, explainIn, setDeaf, level }
}
