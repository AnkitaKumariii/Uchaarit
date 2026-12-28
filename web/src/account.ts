import { useCallback, useState } from 'react'
import { signedIn } from './age'
import type { Offer, Run } from './resolution'
import { keep, recall } from './remembered'
import { onChange, progress, saved, type SavedProgress, sync, unsaved } from './memory'

/** Signing in, and keeping what this browser remembers in step with the account. See server/registration.py. */

export type Registration = { client_id: string; free_chats: number; free_challenges: number; chats_a_day: number; challenges_a_day: number; new_year: Offer }
export type Account = { name: string; email: string; chats_left: number; challenges_left: number; progress: SavedProgress | null; new_year: Run | null }
// Without registration everything is open: it is turned off, or the database is down.
type Look = { registration: Registration | null; account: Account | null }

const OPEN: Look = { registration: null, account: null }
const SAVE_AFTER = 500 // Milliseconds. One answer can change the progress a few times.

export async function ask(method: string, path = '', body?: unknown): Promise<Response> {
  const answer = await fetch(`/account${path}`, {
    method,
    headers: body ? { 'Content-Type': 'application/json' } : {},
    body: body ? JSON.stringify(body) : undefined,
    keepalive: method === 'PUT', // Finish saving even if they close the page.
  })
  if (!answer.ok) throw new Error(`${method} /account${path}: ${answer.status}`)
  return answer
}

/** If it fails, the browser still has the progress and tries again on the next visit. */
async function push() {
  if (!unsaved()) return
  const sent = progress()
  try {
    await ask('PUT', '/progress', sent)
    saved(sent)
  } catch (error) {
    console.warn(error)
  }
}

let timer: ReturnType<typeof setTimeout> | undefined
onChange(() => {
  clearTimeout(timer)
  timer = setTimeout(push, SAVE_AFTER)
})

export function useAccount() {
  const [{ registration, account }, setLook] = useState(OPEN)
  const [strip, setStrip] = useState(recall) // The New Year challenge, before the first answer and if there is none.
  const [problem, setProblem] = useState('')

  const show = useCallback((look: Look) => {
    if (look.registration) sync(look.account && { progress: look.account.progress })
    signedIn(look.account !== null) // They said that they are 18 or older.
    setLook(look)
    const now = look.registration && { offer: look.registration.new_year, run: look.account?.new_year ?? null }
    keep(now)
    if (now) setStrip(now) // Or else it stays until the next visit, so that the page does not jump.
    return push()
  }, [])

  const refresh = useCallback(async () => {
    try {
      await push() // First, so that the account's older progress does not come back.
      await show(await (await ask('GET')).json())
    } catch (error) {
      console.warn(error)
      setLook(OPEN)
    }
  }, [show])

  /** Looks now and whenever they come back to this tab, until the function it returns is called. */
  const watch = useCallback(() => {
    const look = () => {
      if (document.visibilityState === 'visible') refresh()
    }
    look()
    document.addEventListener('visibilitychange', look)
    return () => document.removeEventListener('visibilitychange', look)
  }, [refresh])

  const attempt = useCallback(async (work: () => Promise<unknown>) => {
    setProblem('')
    try {
      await work()
    } catch (error) {
      console.warn(error)
      setProblem('That did not work. Please try again in a minute.')
    }
  }, [])

  const signIn = useCallback(
    (credential: string) =>
      attempt(async () => show(await (await ask('POST', '', { credential, adult: true })).json())),
    [attempt, show],
  )
  const signOut = useCallback(
    () =>
      attempt(async () => {
        await push()
        await ask('POST', '/sign-out')
        await refresh()
      }),
    [attempt, refresh],
  )
  const remove = useCallback(
    () =>
      attempt(async () => {
        await ask('DELETE')
        await refresh()
      }),
    [attempt, refresh],
  )

  const joinNewYear = useCallback(
    () =>
      attempt(async () => {
        await ask('POST', '/new-year')
        await refresh()
      }),
    [attempt, refresh],
  )
  const signInAndJoin = useCallback((credential: string) => signIn(credential).then(joinNewYear), [signIn, joinNewYear])
  /** We may post this name, or no name. */
  const setShoutout = useCallback(
    (name: string | null) =>
      attempt(async () => {
        await ask('PUT', '/new-year/shoutout', { name })
        await refresh()
      }),
    [attempt, refresh],
  )

  return { registration, account, strip, problem, watch, signIn, signInAndJoin, signOut, remove, joinNewYear, setShoutout }
}
