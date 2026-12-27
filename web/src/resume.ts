/** The resume for a mock interview. This tab keeps what was found in it until it is closed or reloaded, so that a second
 *  interview needs no second reading. The server keeps nothing. See server/resume.py. */

type Project = { name: string; details: string }
export type Resume = { projects: Project[]; work: (Project & { place: string })[]; skills: string; studies: string }

export const KINDS = 'application/pdf,image/jpeg,image/png'
const BIGGEST = 10 * 1024 * 1024 // The server's limit too.
const TRY_AGAIN = 'We could not read your resume just now. Please try again, or start without it.'

let kept: Resume | null = null

export const keptResume = () => kept

export function keepResume(resume: Resume | null) {
  kept = resume
}

/** It throws a message for the learner if it does not work. */
export async function readResume(file: File, signal: AbortSignal): Promise<Resume> {
  if (file.size > BIGGEST) throw new Error('That file is too big. Please choose one under 10 MB.')
  const answer = await fetch('/resume', { method: 'POST', body: file, signal }).catch(() => null)
  if (answer?.ok) return answer.json()
  const detail = await answer?.json().then(
    (said) => said.detail,
    () => null,
  )
  throw new Error(typeof detail === 'string' ? detail : TRY_AGAIN)
}

/** What the interviewer can ask about, in a few words each. */
export function found({ work, projects, studies }: Resume): string[] {
  const names = [...work.map(({ name, place }) => (place ? `${name} at ${place}` : name)), ...projects.map(({ name }) => name)]
  return names.length ? names : [studies]
}
