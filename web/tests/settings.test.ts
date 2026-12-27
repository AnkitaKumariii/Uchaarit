import assert from 'node:assert/strict'
import { beforeEach, test } from 'node:test'
import { follow, keep, read, settings } from '../src/settings.ts'

const kept = new Map<string, string>()
const storage = { getItem: (key: string) => kept.get(key) ?? null, setItem: (key: string, value: string) => void kept.set(key, value) }

beforeEach(() => {
  kept.clear()
  Object.assign(globalThis, { localStorage: storage })
})

test('a choice is remembered, and leaves the other one alone', () => {
  keep({ level: 'beginner' })
  keep({ speed: 'slow' })
  assert.deepEqual(read(), { level: 'beginner', speed: 'slow', sounds: 'off' })
})

test('something odd in the browser means the usual settings', () => {
  for (const odd of ['hello', 'null', '{"level":"toString","speed":7,"sounds":true}']) {
    kept.set('uchaarit-settings', odd)
    assert.deepEqual(read(), { level: 'intermediate', speed: 'normal', sounds: 'off' })
  }
})

test('it works when the browser keeps nothing', () => {
  Object.assign(globalThis, { localStorage: undefined })
  keep({ level: 'advanced', speed: 'fast', sounds: 'on' })
  assert.deepEqual(settings(), { level: 'advanced', speed: 'fast', sounds: 'on' })
})

test('a chat hears about changes until it ends', () => {
  const heard: string[] = []
  const unfollow = follow(({ speed }) => heard.push(speed))
  keep({ speed: 'slow' })
  unfollow()
  keep({ speed: 'fast' })
  assert.deepEqual(heard, ['slow'])
})
