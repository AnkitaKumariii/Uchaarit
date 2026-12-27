import { useState } from 'react'
import { Face } from './People'

type Props = { name: string; email: string; onSignOut: () => void; onDelete: () => void }

export function SignedIn({ name, email, onSignOut, onDelete }: Props) {
  const [deleting, setDeleting] = useState(false)

  return (
    <>
      <button popoverTarget="account" aria-label={`Your account: ${name}`}>
        <Face name={name} />
        <span>{name}</span>
      </button>
      <div id="account" className="account" popover="auto" onToggle={() => setDeleting(false)}>
        <p>{name}</p>
        <p className="small">{email}</p>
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
      </div>
    </>
  )
}
