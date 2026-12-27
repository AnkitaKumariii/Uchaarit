import type { useAccount } from './account'
import { freeChallengesUsed, freeChatsUsed } from './freeChats'

export type Allowance = {
  left: string // How many chats they have left, in words. Empty if nobody has to register.
  usedUp: boolean // A visitor without free chats.
  doneToday: boolean // An account without chats until tomorrow.
  canRegister: boolean
  challengesLeft: number
}

export function allowanceOf({ registration, account }: Pick<ReturnType<typeof useAccount>, 'registration' | 'account'>): Allowance {
  const free = registration && !account ? Math.max(0, registration.free_chats - freeChatsUsed()) : null
  const chats = (count: number, kind: string) => `${count} ${kind}${count === 1 ? '' : 's'} left`
  return {
    left: account ? `${chats(account.chats_left, 'chat')} today` : free === null ? '' : chats(free, 'free chat'),
    usedUp: free === 0,
    doneToday: account?.chats_left === 0,
    canRegister: free !== null,
    challengesLeft: account
      ? account.challenges_left
      : registration
        ? registration.free_challenges - freeChallengesUsed()
        : Infinity,
  }
}
