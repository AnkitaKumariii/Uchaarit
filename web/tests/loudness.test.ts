import assert from 'node:assert/strict'
import { test } from 'node:test'
import { settling, voiceHeight } from '../src/loudness.ts'

const FRAME = 1000 / 60

/** Plays sounds one after another, and gives the heights drawn during each. */
function play(...sounds: { ms: number; loudness: (time: number) => number }[]): number[][] {
  const height = voiceHeight()
  let time = 0
  return sounds.map(({ ms, loudness }) => {
    const heights: number[] = []
    for (const end = time + ms; time < end; time += FRAME) heights.push(height(loudness(time), time))
    return heights
  })
}

const steady = (loudness: number) => () => loudness
/** Syllables of 200 ms with 100 ms of the room between them. */
const speech = (loudness: number, room = 0.001) => (time: number) => (time % 300 < 200 ? loudness : room)
const top = (heights: number[]) => Math.max(...heights)

test('a steady noise such as a fan does not move it, however loud', () => {
  for (const noise of [0.002, 0.02, 0.2]) assert.equal(top(play({ ms: 5000, loudness: steady(noise) })[0]), 0)
})

test('a fan that is switched on becomes background within three seconds', () => {
  const [, , later] = play({ ms: 3000, loudness: steady(0.001) }, { ms: 3000, loudness: steady(0.03) }, { ms: 3000, loudness: steady(0.03) })
  assert.equal(top(later), 0)
})

test('a voice above the fan moves it, and the gaps do not', () => {
  const [, talking] = play({ ms: 3000, loudness: steady(0.02) }, { ms: 10_000, loudness: speech(0.1, 0.02) })
  assert.ok(top(talking.slice(-60)) > 0.6)
  assert.equal(Math.min(...talking.slice(-60)), 0)
})

test('a long answer never turns into background', () => {
  const [talking] = play({ ms: 45_000, loudness: speech(0.1) })
  assert.ok(top(talking.slice(-60)) > 0.6)
})

test('softer words make smaller waves', () => {
  const [normal, soft] = play({ ms: 5000, loudness: speech(0.1) }, { ms: 300, loudness: speech(0.03) })
  assert.ok(top(soft) > 0 && top(soft) < top(normal.slice(-60)) * 0.6)
})

test('a soft speaker is scaled up after a few seconds', () => {
  const [first, , later] = play(...[1000, 9000, 1000].map((ms) => ({ ms, loudness: speech(0.02) })))
  assert.ok(top(first) < 0.45)
  assert.ok(top(later) > 0.6)
})

test('it stays up in the gaps between words, then settles in a quarter of a second', () => {
  assert.equal(settling(100), 1)
  assert.ok(settling(275) > 0 && settling(275) < 1)
  assert.equal(settling(400), 0)
  assert.equal(settling(Infinity), 0)
})
