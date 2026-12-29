import { type RefObject, useEffect, useRef } from 'react'
import { type Reaction, reactionTo } from './feelings'
import type { View } from './useConversation'

const REACTS = 2600 // Milliseconds.

export type News = { is: Reaction; isNew: boolean; until: number }

/** What is new about their last answer, for a moment. The mascots show it. */
export function useNews(view?: View): RefObject<News | null> {
  const news = useRef<News | null>(null)
  const shown = useRef(new Set<string>())
  const answer = view?.answers.at(-1)
  const is = view && answer && view.nudge !== answer.number && view.turn !== 'reporting' ? reactionTo(answer) : null
  const now = is && `${answer!.number} ${is}`

  useEffect(() => {
    if (!now || shown.current.has(now)) return // After an interruption an older answer is the last one again.
    shown.current.add(now)
    news.current = { is: now.split(' ')[1] as Reaction, isNew: true, until: performance.now() + REACTS }
  }, [now])

  return news
}

/** The same, if it still counts. Nothing distracts them while they talk. */
export function latestNews(news: RefObject<News | null>, talking: boolean): News | null {
  if (news.current && (talking || performance.now() > news.current.until)) news.current = null
  return news.current
}
