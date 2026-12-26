import assert from 'node:assert/strict'
import { beforeEach, test } from 'node:test'
import { nextCard } from '../src/deck.ts'

const kept = new Map<string, string>()
const storage = { getItem: (key: string) => kept.get(key) ?? null, setItem: (key: string, value: string) => void kept.set(key, value) }

beforeEach(() => {
  kept.clear()
  Object.assign(globalThis, { localStorage: storage })
})

test('each chat gets the next card of the same shuffle', () => {
  const [shuffle, used] = nextCard().split('.')
  assert.equal(used, '0')
  assert.equal(nextCard(), `${shuffle}.1`)
  assert.equal(nextCard(), `${shuffle}.2`)
})

test('each pile has its own order', () => {
  nextCard('-sales-easy')
  assert.match(nextCard('-sales-easy'), /\.1$/)
  assert.match(nextCard('-sales-hard'), /\.0$/)
})

test('something odd in the browser starts a new shuffle', () => {
  kept.set('uchaarit-deck', 'hello')
  assert.match(nextCard(), /^\d{1,6}\.0$/)
})

test('it works when the browser keeps nothing', () => {
  Object.assign(globalThis, {
    localStorage: {
      getItem: () => {
        throw new Error('not allowed')
      },
    },
  })
  assert.match(nextCard(), /^\d{1,6}\.0$/)
})
