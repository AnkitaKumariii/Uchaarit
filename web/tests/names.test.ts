import assert from 'node:assert/strict'
import { readdirSync } from 'node:fs'
import { test } from 'node:test'

test('no two files have names that a Mac would mix up', () => {
  const names = readdirSync(new URL('../src', import.meta.url)).map((name) => name.replace(/\.tsx?$/, '').toLowerCase())
  assert.deepEqual(names.filter((name, i) => names.indexOf(name) !== i), [])
})
