import assert from 'node:assert/strict'
import { beforeEach, mock, test } from 'node:test'
import { keep, recall } from '../src/remembered.ts'
import type { Run } from '../src/resolution.ts'

const kept = new Map<string, string>()
Object.assign(globalThis, {
  localStorage: { getItem: (key: string) => kept.get(key) ?? null, setItem: (key: string, value: string) => kept.set(key, value) },
})

const RUN: Run = { state: 'on', days: 4, today: true, can_miss: 2, starts_in: 0, first: '2027-01-01', last: '2027-01-05', shoutout: 'Asha' }
const at = (time: string) => {
  mock.timers.reset()
  mock.timers.enable({ apis: ['Date'], now: new Date(time) })
}
const joined = (run: Run) => keep({ offer: recall()!.offer, run })

beforeEach(() => {
  kept.clear()
  at('2027-01-05T12:00:00+05:30')
})

test('a first visit shows the invitation, and days change at midnight in India', () => {
  at('2026-12-28T23:59:00+05:30')
  assert.deepEqual(recall(), {
    run: null,
    offer: { open: true, length: 21, misses: 3, starts: '2027-01-01', starts_in: 4, last_start: '2027-01-31' },
  })
  at('2026-12-29T00:01:00+05:30')
  assert.equal(recall()!.offer.starts_in, 3)
  at('2027-02-01T00:01:00+05:30')
  assert.equal(recall()!.offer.open, false)
})

test('a refresh shows the same, without the name for the shoutout', () => {
  joined(RUN)
  assert.deepEqual(recall()!.run, { ...RUN, shoutout: null })
})

test('days without a visit count as missed', () => {
  joined(RUN)
  at('2027-01-06T12:00:00+05:30')
  assert.deepEqual([recall()!.run!.today, recall()!.run!.can_miss], [false, 2])
  at('2027-01-08T12:00:00+05:30')
  assert.deepEqual([recall()!.run!.state, recall()!.run!.can_miss], ['on', 0])
  at('2027-01-09T12:00:00+05:30')
  assert.equal(recall()!.run!.state, 'over')
})

test('the days before it starts are not missed', () => {
  at('2026-12-30T12:00:00+05:30')
  joined({ ...RUN, days: 0, today: false, can_miss: 3, starts_in: 2 })
  at('2027-01-01T12:00:00+05:30')
  assert.deepEqual([recall()!.run!.starts_in, recall()!.run!.can_miss], [0, 3])
  at('2027-01-02T12:00:00+05:30')
  assert.equal(recall()!.run!.can_miss, 2)
})

test('without registration there is nothing to show next time', () => {
  keep(null)
  assert.equal(recall(), null)
})
