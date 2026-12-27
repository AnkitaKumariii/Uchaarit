import assert from 'node:assert/strict'
import { test } from 'node:test'
import { kindOfFix } from '../src/kindOfFix.ts'

test('plain cases get their kind', () => {
  assert.equal(kindOfFix('I have went', 'I went'), 'past')
  assert.equal(kindOfFix('yesterday I go', 'yesterday I went'), 'past')
  assert.equal(kindOfFix('I work there last year', 'I worked there last year'), 'past')
  assert.equal(kindOfFix('she go', 'she goes'), 'agreement')
  assert.equal(kindOfFix('they likes it', 'they like it'), 'agreement')
  assert.equal(kindOfFix('sold new phone', 'sold a new phone'), 'articles')
  assert.equal(kindOfFix('since two years', 'for two years'), 'prepositions')
  assert.equal(kindOfFix('discuss about it', 'discuss it'), 'prepositions')
})

test('when it is not certain, there is no kind', () => {
  assert.equal(kindOfFix('I am interest', 'I am interested'), null)
  assert.equal(kindOfFix('two phone', 'two phones'), null)
  assert.equal(kindOfFix('make a party', 'throw a party'), null)
  assert.equal(kindOfFix('we was working', 'we were working'), null)
  assert.equal(kindOfFix('same', 'same'), null)
})
