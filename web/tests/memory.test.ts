import assert from 'node:assert/strict'
import { beforeEach, mock, test } from 'node:test'
import { answered, due, forget, isNew, next, recalled, remember, streak } from '../src/memory.ts'

const kept = new Map<string, string>()
Object.assign(globalThis, {
  localStorage: {
    getItem: (key: string) => kept.get(key) ?? null,
    setItem: (key: string, value: string) => kept.set(key, value),
    removeItem: (key: string) => kept.delete(key),
  },
})

const fix = { said: 'I have went', better: 'I went', aloud: 'I went home', why: '' }
const daysLater = (days: number) => mock.timers.tick(days * 86_400_000)

beforeEach(() => {
  kept.clear()
  mock.timers.reset()
  mock.timers.enable({ apis: ['Date'], now: new Date(2026, 11, 25, 12) })
})

test('a mistake comes back tomorrow, not today', () => {
  remember(fix, 'everyday')
  assert.equal(due(), undefined)
  assert.equal(next()?.better, 'I went')
  daysLater(1)
  assert.equal(due()?.better, 'I went')
})

test('a fuller answer is not a mistake', () => {
  remember({ ...fix, said: null }, 'everyday')
  assert.equal(next(), undefined)
})

test('a phrase they get right waits longer each time, then is learned', () => {
  remember(fix, 'everyday')
  for (const days of [1, 3, 7]) {
    daysLater(days - 1)
    assert.equal(due(), undefined)
    daysLater(1)
    const phrase = due()!
    answered(phrase)
    recalled(phrase)
  }
  assert.equal(next(), undefined)
})

test('a phrase that did not come up returns tomorrow', () => {
  remember(fix, 'everyday')
  daysLater(1)
  answered(due())
  assert.equal(due(), undefined)
  daysLater(1)
  assert.equal(due()?.recalled, 0)
})

test('trying it early does not use up its turn', () => {
  remember(fix, 'everyday')
  answered(next())
  recalled(next()!)
  daysLater(1)
  assert.equal(due()?.recalled, 0)
})

test('making the same mistake again starts it over', () => {
  remember(fix, 'everyday')
  daysLater(1)
  recalled(due()!)
  remember(fix, 'interview')
  daysLater(1)
  assert.equal(due()?.recalled, 0)
})

test('the streak counts days, covers one missed day and ends after two', () => {
  answered()
  answered()
  assert.deepEqual(streak(), { days: 1, covered: false })
  daysLater(1)
  answered()
  daysLater(2)
  assert.deepEqual(streak(), { days: 2, covered: true })
  answered()
  assert.deepEqual(streak(), { days: 3, covered: false })
  daysLater(3)
  assert.equal(streak().days, 0)
  answered()
  assert.equal(streak().days, 1)
})

test('they are new until their first answer', () => {
  assert.equal(isNew(), true)
  answered()
  assert.equal(isNew(), false)
  forget()
  assert.equal(isNew(), true)
})

test('broken or forgotten memory is empty', () => {
  kept.set('uchaarit-memory', 'not json')
  assert.equal(next(), undefined)
  answered()
  forget()
  assert.equal(streak().days, 0)
})
