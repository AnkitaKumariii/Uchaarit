import assert from 'node:assert/strict'
import { test } from 'node:test'
import { inSentence, isSentence, nearby } from '../src/sentences.ts'

test('a sentence makes sense alone', () => {
  for (const text of [
    'I went home',
    "I'm good at maths",
    'yesterday I went to college',
    'on Sunday I went to the market',
    'my brother goes to the office',
    'there are many parks in my city',
    'I know where he lives',
    'He goes to work by bus.',
  ])
    assert.equal(isSentence(text), true, text)
})

test('a piece of one does not', () => {
  for (const text of [
    'on the good things',
    'on the good things I have',
    'the place where I live now',
    'when I was a child',
    'to go to the market',
    'good at maths',
    'the good things in life',
    'I went',
    'I am interested in the',
    'I went to the market and bought some fruit for my mother who was not feeling well',
    '',
  ])
    assert.equal(isSentence(text), false, text)
})

test('a correction is shown in its sentence, and only the nearest words of a long one', () => {
  assert.deepEqual(inSentence('the good things', 'I like the good things in life'), ['I like ', ' in life'])
  assert.equal(inSentence('he go', 'she goes home'), undefined)
  assert.deepEqual(nearby(['a b c d e f g ', '']), ['... b c d e f g ', ''])
  assert.deepEqual(nearby(['a ', ' b']), ['a ', ' b'])
})
