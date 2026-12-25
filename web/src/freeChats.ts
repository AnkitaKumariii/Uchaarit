/** Chats this browser has had without an account. Someone who clears the browser gets new ones, which is fine. */

const USED = 'uchaarit-free-chats'
const NOT_NOW = 'uchaarit-not-now'

function read(key: string): string | null {
  try {
    return localStorage.getItem(key)
  } catch {
    return null
  }
}

function write(key: string, value: string) {
  try {
    localStorage.setItem(key, value)
  } catch {
    // The browser is full or does not allow it, so they can talk for longer.
  }
}

export const freeChatsUsed = () => Number(read(USED)) || 0
export const countFreeChat = () => write(USED, String(freeChatsUsed() + 1))

/** Did they already say no to saving their streak? */
export const saidNotNow = () => read(NOT_NOW) !== null
export const notNow = () => write(NOT_NOW, 'yes')
