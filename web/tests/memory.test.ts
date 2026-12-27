import assert from 'node:assert/strict'
import { beforeEach, mock, test } from 'node:test'
import {
  answered,
  due,
  forget,
  isNew,
  next,
  onChange,
  progress,
  recalled,
  remember,
  saved,
  streak,
  sync,
  today,
  unsaved,
  week,
} from '../src/memory.ts'

const kept = new Map<string, string>()
Object.assign(globalThis, {
  localStorage: {
    getItem: (key: string) => kept.get(key) ?? null,
    setItem: (key: string, value: string) => kept.set(key, value),
    removeItem: (key: string) => kept.delete(key),
  },
})

const fix = { said: 'I have went', better: 'I went', aloud: 'I went home.', why: '' }
const daysLater = (days: number) => mock.timers.tick(days * 86_400_000)

beforeEach(() => {
  kept.clear()
  mock.timers.reset()
  mock.timers.enable({ apis: ['Date'], now: new Date(2026, 11, 25, 12) })
})

test('a mistake comes back tomorrow, not today', () => {
  remember(fix, 'everyday')
  assert.equal(due(), undefined)
  assert.equal(next()?.better, 'I went')
  daysLater(1)
  assert.equal(due()?.better, 'I went')
})

test('a fuller answer is not a mistake', () => {
  remember({ ...fix, said: null }, 'everyday')
  assert.equal(next(), undefined)
})

test('a phrase they get right waits longer each time, then is learned', () => {
  remember(fix, 'everyday')
  for (const days of [1, 3, 7]) {
    daysLater(days - 1)
    assert.equal(due(), undefined)
    daysLater(1)
    const phrase = due()!
    answered(phrase)
    recalled(phrase)
  }
  assert.equal(next(), undefined)
})

test('a phrase that did not come up returns tomorrow', () => {
  remember(fix, 'everyday')
  daysLater(1)
  answered(due())
  assert.equal(due(), undefined)
  daysLater(1)
  assert.equal(due()?.recalled, 0)
})

test('trying it early does not use up its turn', () => {
  remember(fix, 'everyday')
  answered(next())
  recalled(next()!)
  daysLater(1)
  assert.equal(due()?.recalled, 0)
})

const mistake = (name: string) => ({ said: `he go ${name}`, better: `he goes ${name}`, aloud: `He goes ${name}.` })

test('new mistakes every day do not push out the one they are learning', () => {
  remember(mistake('home'), 'everyday')
  for (let day = 1; day <= 12; day++) {
    daysLater(1)
    const phrase = due()
    answered(phrase)
    if (phrase?.better === 'he goes home') recalled(phrase)
    if (day > 1) remember(mistake(`there ${day}`), 'everyday')
  }
  assert.ok(!progress().phrases.some((p) => p.better === 'he goes home'))
})

test('one they keep getting wrong lets others have a turn', () => {
  remember(mistake('home'), 'everyday')
  daysLater(1)
  recalled(due()!)
  remember(mistake('there'), 'everyday')
  daysLater(3)
  assert.equal(due()?.better, 'he goes home')
  answered(due()) // And they get it wrong.
  daysLater(1)
  assert.equal(due()?.better, 'he goes there')
})

test('of the phrases never right yet, the newest comes back first', () => {
  remember(mistake('home'), 'everyday')
  remember(mistake('there'), 'everyday')
  daysLater(1)
  assert.equal(due()?.better, 'he goes there')
})

test('a full list keeps what they are learning, and drops the oldest of the others', () => {
  remember(mistake('home'), 'everyday')
  daysLater(1)
  recalled(due()!)
  for (let n = 1; n <= 20; n++) remember(mistake(`there ${n}`), 'everyday')
  const kept = progress().phrases.map((p) => p.better)
  assert.equal(kept.length, 20)
  assert.ok(kept.includes('he goes home') && !kept.includes('he goes there 1') && kept.includes('he goes there 20'))
})

test('making the same mistake again starts it over', () => {
  remember(fix, 'everyday')
  daysLater(1)
  recalled(due()!)
  remember(fix, 'interview')
  daysLater(1)
  assert.equal(due()?.recalled, 0)
})

test('the streak counts days, covers one missed day and ends after two', () => {
  answered()
  answered()
  assert.deepEqual(streak(), { days: 1, covered: false })
  daysLater(1)
  answered()
  daysLater(2)
  assert.deepEqual(streak(), { days: 2, covered: true })
  answered()
  assert.deepEqual(streak(), { days: 3, covered: false })
  daysLater(3)
  assert.equal(streak().days, 0)
  answered()
  assert.equal(streak().days, 1)
})

test('they are new until their first answer', () => {
  assert.equal(isNew(), true)
  answered()
  assert.equal(isNew(), false)
  forget()
  assert.equal(isNew(), true)
})

test('broken or forgotten memory is empty', () => {
  kept.set('uchaarit-memory', 'not json')
  assert.equal(next(), undefined)
  answered()
  forget()
  assert.equal(streak().days, 0)
})

const phrase = { said: 'he go', better: 'he goes', aloud: 'He goes home.', mode: 'everyday' as const, due: 0, recalled: 0 }

test('signing in adds what the visitor did to the account', () => {
  remember(fix, 'everyday')
  answered()
  sync({ progress: { phrases: [phrase], streak: 5, lastDay: today() - 1 } })
  assert.deepEqual(progress().phrases.map((p) => p.better), ['he goes', 'I went'])
  assert.equal(streak().days, 5)
  assert.equal(unsaved(), true)
})

test('signing in does not bring back a streak that has ended', () => {
  answered()
  sync({ progress: { phrases: [], streak: 30, lastDay: today() - 9 } })
  assert.equal(streak().days, 1)
})

test('of the same phrase, the one further along is kept', () => {
  remember(fix, 'everyday')
  const ahead = { ...next()!, recalled: 2 }
  sync({ progress: { phrases: [ahead], streak: 1, lastDay: today() } })
  assert.deepEqual(progress().phrases, [ahead])
})

test('once saved, the account decides, so another device can move it on', () => {
  sync({ progress: null })
  let told = 0
  onChange(() => told++)
  remember(fix, 'everyday')
  assert.equal(told, 1)
  const sent = progress()
  answered()
  saved(sent) // Too old: they have answered since.
  assert.equal(unsaved(), true)
  saved(progress())
  assert.equal(unsaved(), false)

  sync({ progress: { phrases: [phrase], streak: 9, lastDay: today() } })
  assert.deepEqual(progress(), { phrases: [phrase], streak: 9, lastDay: today(), days: [] })
})

test('signing out clears the browser, but a visitor keeps their progress', () => {
  answered()
  sync(null)
  assert.equal(isNew(), false)
  sync({ progress: null })
  sync(null)
  assert.equal(isNew(), true)
})

test('forgetting while signed in is saved to the account too', () => {
  answered()
  sync({ progress: null })
  forget()
  assert.equal(isNew(), true)
  assert.equal(unsaved(), true)
})

test('a more natural way comes back too, but not a fuller answer or a long one', () => {
  const natural = { ...fix, said: null, better: 'I usually wake up early.', instead_of: 'I am in the habit of waking up early' }
  remember(natural, 'everyday')
  remember({ ...natural, better: 'I just slept today.', instead_of: '' }, 'everyday')
  remember({ ...natural, better: 'x'.repeat(101) }, 'everyday')
  assert.deepEqual(progress().phrases.map((p) => [p.said, p.better]), [[natural.instead_of, natural.better]])
})

test('only a checked sentence is kept, and older ones are not shown', () => {
  const piece = { said: 'Means it', better: 'It means it', aloud: "It means it is good to start anything it will be favorable That's why" }
  remember(piece, 'everyday')
  assert.deepEqual(progress().phrases, [])
  kept.set('uchaarit-memory', JSON.stringify({ phrases: [{ ...piece, mode: 'everyday', due: 0, recalled: 0 }, phrase], streak: 1, lastDay: today() }))
  assert.equal(due()?.better, 'he goes')
})

test('the week shows the days they talked, a covered day and today', () => {
  answered()
  daysLater(2)
  answered()
  daysLater(1)
  assert.deepEqual(week()?.map(({ is }) => is), ['missed', 'missed', 'missed', 'done', 'covered', 'done', 'open'])
})

test('yesterday is covered while the streak is alive', () => {
  answered()
  daysLater(2)
  assert.deepEqual(week()?.slice(-3).map(({ is }) => is), ['done', 'covered', 'open'])
})

test('an older memory shows no week until it knows enough days', () => {
  kept.set('uchaarit-memory', JSON.stringify({ phrases: [], streak: 6, lastDay: today() }))
  assert.equal(week(), undefined)
  for (const _ of [1, 2, 3]) {
    daysLater(1)
    answered()
  }
  assert.equal(week()?.filter(({ is }) => is === 'done').length, 3)
})

test('signing in joins the days of both', () => {
  answered()
  sync({ progress: { phrases: [], streak: 1, lastDay: today() - 1, days: [today() - 1] } })
  assert.deepEqual(progress().days, [today() - 1, today()])
})
