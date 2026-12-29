import assert from 'node:assert/strict'
import { test } from 'node:test'
import { feelingIn, feelingsAt, reactionTo } from '../src/feelings.ts'
import type { Answer, Fix, View } from '../src/useConversation.ts'

const take = { text: '', delivery: null, audio: null }
const fix = { said: 'I have went', better: 'I went' } as Fix
const answer = (changes: Partial<Answer>): Answer => ({ number: 1, replySeconds: null, first: take, ...changes })
const view = (changes: Partial<View>) => ({ turn: 'listening', name: '', you: '', notice: '', ...changes }) as View

test('it listens while they talk, and waits calmly while they pause', () => {
  assert.equal(feelingIn(view({}), false), 'curious')
  assert.equal(feelingIn(view({ you: 'I went' }), true), 'listening')
  assert.equal(feelingIn(view({ you: 'I went' }), false), 'calm')
})

test('it talks only when the coach does, and not when someone else in the group does', () => {
  assert.equal(feelingIn(view({ turn: 'speaking' }), false), 'speaking')
  assert.equal(feelingIn(view({ turn: 'speaking', name: 'Rohan' }), false), 'listening')
})

test('it worries about the connection, and strains to hear a voice from far away', () => {
  assert.equal(feelingIn(view({ notice: 'The connection is slow.', you: 'I went' }), false), 'worried')
  assert.equal(feelingIn(view({ faint: true, you: 'I went' }), true), 'straining')
})

test('it points at a correction, and only smiles when there is nothing to fix', () => {
  assert.equal(reactionTo(answer({})), null)
  assert.equal(reactionTo(answer({ fix })), 'pointing')
  assert.equal(reactionTo(answer({ fix: null, doubt: '' })), 'pleased')
})

test('it does not smile at an answer that could not be checked', () => {
  assert.equal(reactionTo(answer({ fix: null, doubt: 'unclear' })), null)
})

test('it laughs only when they got it right, and cheers them on when they did not', () => {
  assert.equal(reactionTo(answer({ fix, second: take, fixed: true })), 'laughing')
  assert.equal(reactionTo(answer({ fix, second: take, fixed: false })), 'encouraging')
  assert.equal(reactionTo(answer({ fix, second: take, fixed: null })), null)
  assert.equal(reactionTo(answer({ fix, selfFixed: true })), 'laughing')
  assert.equal(reactionTo(answer({ fix, selfFixed: false })), 'encouraging')
  assert.equal(reactionTo(answer({ recalled: true, fix })), 'laughing')
})

const TWO = ['Neha', 'Rohan']

test('at a table one talks and the others look at them', () => {
  const seated = feelingsAt(view({ turn: 'speaking', name: 'Rohan' }), TWO, false)
  assert.deepEqual(seated.map(({ speaks }) => speaks), [false, true, false])
  assert.deepEqual(seated.map(({ looksAt }) => looksAt), [1, null, 1])
  assert.equal(feelingsAt(view({ turn: 'speaking', name: '' }), ['Interviewer'], false)[0].speaks, true)
})

test('nobody at the table says what the coach says', () => {
  assert.ok(feelingsAt(view({ turn: 'speaking', name: '' }), TWO, false).every(({ speaks }) => !speaks))
})

test('the others look at the learner when it is their turn, and the learner talks once heard', () => {
  const waiting = feelingsAt(view({ turn: 'listening' }), TWO, false)
  assert.deepEqual(waiting.map(({ looksAt }) => looksAt), [2, 2, null])
  assert.ok(waiting.every(({ speaks }) => !speaks))
  assert.equal(feelingsAt(view({ turn: 'listening' }), TWO, true)[2].speaks, true)
})
