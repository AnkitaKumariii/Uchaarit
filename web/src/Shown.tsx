import { LEVELS, type Section, SHOWN } from './shown'

/** What an interviewer heard on each part of their resume, with their own words as proof. */
export function Shown({ sections }: { sections: Section[] }) {
  return sections.map(({ title, findings }) => (
    <section key={title} className="shown">
      <h2>{title}</h2>
      <ul>
        {findings
          .filter(({ name }) => name in SHOWN)
          .map(({ name, level, quote, add }) => (
            <li key={name}>
              <p className="kind">
                <span>{SHOWN[name]}</span>
                <span className="badge" data-there={level === 'clear'}>
                  {LEVELS[level]}
                </span>
              </p>
              {quote && <p className="small">You said: {quote}</p>}
              {add && <p>{add}</p>}
            </li>
          ))}
      </ul>
    </section>
  ))
}
