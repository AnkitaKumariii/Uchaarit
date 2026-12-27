import assert from 'node:assert/strict'
import { test } from 'node:test'
import { inSentence, isSentence, nearby } from '../src/sentences.ts'

test('only a sentence that the server has checked is one', () => {
  for (const text of ['He goes to work by bus.', 'What do you do?']) assert.equal(isSentence(text), true, text)
  for (const text of ['', undefined, '.', 'on the good things', "It means it is good to start anything it will be favorable That's why"])
    assert.equal(isSentence(text), false, text)
})

test('a correction is shown in its sentence, and only the nearest words of a long one', () => {
  assert.deepEqual(inSentence('the good things', 'I like the good things in life.'), ['I like ', 'the good things', ' in life.'])
  assert.deepEqual(inSentence('it means it', 'It means it is good.'), ['', 'It means it', ' is good.'])
  assert.deepEqual(inSentence('home and then', 'I went home, and then I slept.'), ['I went ', 'home, and then', ' I slept.'])
  assert.equal(inSentence('the good things', 'I like the good things in life'), undefined)
  assert.equal(inSentence('he goes', 'She goes home.'), undefined)
  assert.deepEqual(nearby('a b c d e f g ', ''), ['... b c d e f g ', ''])
  assert.deepEqual(nearby('a ', ' b'), ['a ', ' b'])
})
