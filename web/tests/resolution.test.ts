import assert from 'node:assert/strict'
import { test } from 'node:test'
import { afterTalk, dateOf, type Offer, type Run } from '../src/resolution.ts'

const OFFER: Offer = { open: true, length: 21, misses: 3, starts: '2027-01-01', starts_in: 0, last_start: '2027-01-31' }
const RUN: Run = { state: 'on', days: 4, today: true, can_miss: 2, starts_in: 0, first: '2027-01-01', last: '2027-01-05', shoutout: null }

test('a date is the same everywhere', () => {
  assert.equal(dateOf('2027-01-01'), '1 January')
  assert.equal(dateOf('2027-01-21', true), '21 January 2027')
})

test('after a talk, they hear whether today counts', () => {
  assert.match(afterTalk(RUN, OFFER), /Today counts.*4 of 21 days done/)
  assert.match(afterTalk({ ...RUN, today: false }, OFFER), /full 45 seconds/)
  assert.match(afterTalk({ ...RUN, state: 'finished' }, OFFER), /certificate/)
  assert.equal(afterTalk({ ...RUN, starts_in: 3 }, OFFER), '')
  assert.equal(afterTalk({ ...RUN, state: 'over' }, OFFER), '')
})
