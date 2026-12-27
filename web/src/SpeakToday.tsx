import { useEffect, useState } from 'react'
import { type Topic, topicOfTheDay } from './topics'

/** Today's topic, the same for everyone. Without it, they can still choose one. */
export function SpeakToday({ onChallenge }: { onChallenge: (topic?: Topic) => void }) {
  const [topic, setTopic] = useState<Topic>()
  useEffect(() => {
    let gone = false
    topicOfTheDay().then(
      (found) => gone || setTopic(found),
      (error) => console.warn(error),
    )
    return () => {
      gone = true
    }
  }, [])

  return (
    <section className="today" aria-label="45-second challenge">
      <h2>{topic ? "Today's 45-second talk" : 'Speak for 45 seconds'}</h2>
      {topic && <p>{topic.text}</p>}
      <div>
        {topic && <button onClick={() => onChallenge(topic)}>Speak on this topic</button>}
        <button className={topic ? 'quiet' : ''} onClick={() => onChallenge()}>
          Choose your own subject
        </button>
      </div>
    </section>
  )
}
