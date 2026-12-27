import assert from 'node:assert/strict'
import { test } from 'node:test'
import { isAdult, keepAge, saidAdult, signedIn } from '../src/age.ts'

test('nobody is an adult until they say so or sign in', () => {
  assert.equal(saidAdult(), null)
  assert.equal(isAdult(), false)
  signedIn(true)
  assert.equal(isAdult(), true)
  signedIn(false)
  assert.equal(isAdult(), false)
  keepAge(true)
  assert.equal(isAdult(), true)
  keepAge(false)
  assert.equal(saidAdult(), false)
  assert.equal(isAdult(), false)
})
