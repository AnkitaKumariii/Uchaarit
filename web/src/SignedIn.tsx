import { useState } from 'react'

type Props = { name: string; email: string; chatsLeft: number; onSignOut: () => void; onDelete: () => void }

export function SignedIn({ name, email, chatsLeft, onSignOut, onDelete }: Props) {
  const [deleting, setDeleting] = useState(false)

  return (
    <section className="account small" aria-label="Your account">
      <p title={email}>
        Signed in as {name}. {chatsLeft === 1 ? '1 chat' : `${chatsLeft} chats`} left today.
      </p>
      {deleting ? (
        <>
          <p>This deletes your account, streak and phrases for good.</p>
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
    </section>
  )
}
