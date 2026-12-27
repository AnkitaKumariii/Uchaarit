import assert from 'node:assert/strict'
import { test } from 'node:test'
import { alike, firstAndLatest, habits, IN_ONE_GO, learned, type Report, together, type Topic, usual } from '../src/reports.ts'

function report(inOneGo: number, { words = 100, topics = [] as Topic[], recalled = '' } = {}): Report {
  return {
    made: '2026-12-26T10:00:00Z',
    mode: 'everyday',
    role: '',
    answers: 5,
    speech: { words, stretches: words / inOneGo, long_pauses: 0, fillers: 0 },
    best: null,
    mistakes: topics.map((topic) => ({ said: '', better: '', aloud: '', why: '', topic, mentioned: true, fixed: false })),
    stronger: null,
    advice: [],
    recalled,
    challenge: null,
  }
}

test('your usual is the middle of your last five chats with enough speech', () => {
  assert.equal(usual([], IN_ONE_GO), undefined)
  assert.equal(usual([report(5), report(10)], IN_ONE_GO), 7.5)
  assert.equal(usual([report(4), report(20, { words: 20 }), report(5), report(50)], IN_ONE_GO), 5)
  assert.equal(usual([5, 5, 5, 4, 4, 99, 99, 99].map((n) => report(n)), IN_ONE_GO), 5)
})

test('no chat is in both the first and the latest', () => {
  const reports = [report(5), report(4), report(2)]
  assert.equal(firstAndLatest(reports.slice(0, 1)), undefined)
  assert.deepEqual(firstAndLatest(reports), { first: [reports[2]], latest: [reports[0]] })
  assert.equal(firstAndLatest(Array.from({ length: 9 }, () => report(5)))?.first.length, 3)
})

test('a longer chat counts for more', () => {
  assert.equal(IN_ONE_GO.of(together([report(10), report(5, { words: 300 })])), 400 / 70)
})

test('mistakes are counted beside how much was said', () => {
  const found = habits([report(5, { topics: ['articles'] }), report(5, { topics: ['past', 'past', 'past', 'verbs'] })])
  assert.deepEqual(found, [
    { topic: 'past', first: { mistakes: 3, answers: 5 }, latest: { mistakes: 0, answers: 5 } },
  ])
  assert.deepEqual(habits([report(5, { topics: ['past', 'past'] })]), [])
})

test('a phrase they remembered twice is listed once', () => {
  assert.deepEqual(learned([report(5, { recalled: 'I went home.' }), report(5), report(5, { recalled: 'I went home.' })]), ['I went home.'])
})

test('an older report has only a few words of a phrase, so its sentence comes from the mistake', () => {
  const mistake = { said: 'on good thing', better: 'on the good things', aloud: 'I focus on the good things.', why: '', topic: 'articles' as const, mentioned: true, fixed: false }
  const remembered = report(5, { recalled: mistake.better })
  assert.deepEqual(learned([remembered, { ...report(5), mistakes: [mistake] }]), [mistake.aloud])
  assert.deepEqual(learned([remembered]), [])
})

test('chats and 45-second talks are never compared with each other', () => {
  const take = { seconds: 40, speech: null, parts: null, covered: null }
  const challenge = { topic: '', area: '', points: [], first: take, second: null, best_sentence: '' }
  const [chat, talk] = [report(5), { ...report(12), challenge }]
  assert.deepEqual(alike([talk, chat, chat]), [chat, chat])
  assert.deepEqual(alike([talk, talk, chat]), [talk, talk])
  assert.deepEqual(alike([talk]), [talk])
})
