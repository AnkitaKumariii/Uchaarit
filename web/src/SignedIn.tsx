import { useState } from 'react'

type Props = { name: string; email: string; onSignOut: () => void; onDelete: () => void }

export function SignedIn({ name, email, onSignOut, onDelete }: Props) {
  const [deleting, setDeleting] = useState(false)

  return (
    <details className="account small">
      <summary>Signed in as {name}</summary>
      <p>{email}</p>
      {deleting ? (
        <>
          <p>This deletes your account, reports, streak, phrases and New Year challenge for good.</p>
          <div>
            <button className="quiet warn" onClick={onDelete}>
              Delete it
            </button>
            <button className="quiet" autoFocus onClick={() => setDeleting(false)}>
              Keep it
            </button>
          </div>
        </>
      ) : (
        <div>
          <button className="quiet" onClick={onSignOut}>
            Sign out
          </button>
          <button className="quiet" onClick={() => setDeleting(true)}>
            Delete my account
          </button>
        </div>
      )}
    </details>
  )
}
