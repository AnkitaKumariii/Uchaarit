import assert from 'node:assert/strict'
import { test } from 'node:test'
import { barsOf, together } from '../src/shapes.ts'

test('a loud part is a high bar, and silence is none', () => {
  assert.deepEqual(barsOf(Int16Array.from([0, 0, 100, -100, 50, -50]), 3), [0, 1, 0.5])
  assert.deepEqual(barsOf(new Int16Array(4), 2), [0, 0])
})

test('a take half as long has half the bars', () => {
  const [long, short] = together([new Int16Array(1000), new Int16Array(500)])
  assert.equal(long.length, short.length * 2)
})
