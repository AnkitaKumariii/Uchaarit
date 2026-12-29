import { type ReactNode, useRef, useState } from 'react'
import type { Account } from './account'
import type { Place } from './places'
import { SettingsMenu } from './SettingsMenu'
import { SignedIn } from './SignedIn'
import { SITUATIONS } from './situations'
import { useSoundSets } from './sounds'
import { Wordmark } from './Wordmark'

const FOLDED = 'uchaarit-panel-folded'

// Drawn on a grid of 20 by 20.
const ICONS = {
  home: 'M3 9l7-6 7 6v8h-4.5v-5h-5v5H3z',
  everyday: 'M10 3.5c4.1 0 7.3 2.7 7.3 6.1s-3.2 6.1-7.3 6.1c-.9 0-1.8-.1-2.6-.4L3.6 17l1-3.4C3.4 12.5 2.7 11.1 2.7 9.6c0-3.4 3.2-6.1 7.3-6.1z',
  interview: 'M3 6.5h14v10H3zM7 6.5v-3h6v3M3 11h14',
  standup: 'M7 9a2.7 2.7 0 1 0 0-5.4A2.7 2.7 0 0 0 7 9zM2 16.5c0-2.8 2.2-4.7 5-4.7s5 1.9 5 4.7M13 3.9a2.7 2.7 0 0 1 0 4.9M14.5 12.1c2 .6 3.5 2.2 3.5 4.4',
  discussion: 'M2.5 3.5h10v7h-6l-2.5 2.5v-2.5H2.5zM15 7.5h2.5v7H16V17l-2.5-2.5H8.5V13',
  project: 'M3 3.5h14v9.5H3zM10 13v2M6.5 17l3.5-2 3.5 2M6.5 10l2.5-2.5 2 1.5 2.5-2.5',
  challenge: 'M10 17.5a7 7 0 1 0 0-14 7 7 0 0 0 0 14zM10 7v3.7l2.5 1.5M8 1.5h4',
  sounds: 'M3 8v4M6.5 5v10M10 2.5v15M13.5 5v10M17 8v4',
  extras: 'M10 3v14M3 10h14M5.2 5.2l9.6 9.6M14.8 5.2l-9.6 9.6',
  progress: 'M3 3v14h14M6.5 13.5v-3M10 13.5V7M13.5 13.5V4.5',
  'sign-in': 'M10 9.5a3 3 0 1 0 0-6 3 3 0 0 0 0 6zM4 17c0-3.2 2.6-5.2 6-5.2s6 2 6 5.2',
  panel: 'M3 4h14v12H3zM8 4v12',
  menu: 'M3 6h14M3 10h14M3 14h14',
}

type Props = {
  here: Place
  left: string // How many chats they have left. Empty if there is no limit.
  account: Account | null
  canSignIn: boolean
  canPractise: boolean // The sounds, if this website offers them.
  onOpen: (place: Place) => void
  onSignOut: () => void
  onDelete: () => void
}

/** Every place on the site. On a phone it opens from the bar on top. */
export function Side({ here, left, account, canSignIn, canPractise, onOpen, onSignOut, onDelete }: Props) {
  const panel = useRef<HTMLElement>(null)
  const [folded, setFolded] = useState(wasFolded)
  const sounds = useSoundSets().length > 0 && canPractise

  const fold = () => {
    keepFolded(!folded)
    setFolded(!folded)
  }
  const item = (place: keyof typeof ICONS & Place, name: string) => (
    <button
      key={place}
      aria-current={here === place ? 'page' : undefined}
      title={folded ? name : undefined}
      onClick={() => {
        panel.current?.hidePopover()
        onOpen(place)
      }}
    >
      <Icon of={place} />
      <span>{name}</span>
    </button>
  )

  return (
    <>
      <div className="bar">
        <button popoverTarget="side" aria-label="Menu">
          <Icon of="menu" />
        </button>
        <Wordmark />
        {left && <p className="small">{left}</p>}
      </div>
      <aside className="side" id="side" popover="auto" ref={panel} data-folded={folded}>
        <header>
          <div>
            <Wordmark />
            {left && <p className="badge">{left}</p>}
          </div>
          <button className="fold" aria-label={folded ? 'Open the panel' : 'Fold the panel'} onClick={fold}>
            <Icon of="panel" />
          </button>
        </header>
        <nav aria-label="Main">
          {item('home', 'Home')}
          <Group name="Talk">
            {item('everyday', 'Everyday chat')}
            {item('interview', 'Job interview')}
            {(['standup', 'discussion', 'project'] as const).map((place) => item(place, SITUATIONS[place].name))}
          </Group>
          <Group name="Practise">
            {item('challenge', '45-second talk')}
            {sounds && item('sounds', 'Pronunciation')}
          </Group>
          {item('extras', 'Other features (beta)')}
          {account && <Group name="You">{item('progress', 'Progress')}</Group>}
        </nav>
        <div className="foot">
          <SettingsMenu />
          {canSignIn && item('sign-in', 'Sign in')}
          {account && <SignedIn name={account.name} email={account.email} onSignOut={onSignOut} onDelete={onDelete} />}
        </div>
      </aside>
    </>
  )
}

function Group({ name, children }: { name: string; children: ReactNode }) {
  return (
    <div role="group" aria-label={name}>
      <p aria-hidden="true">{name}</p>
      {children}
    </div>
  )
}

function Icon({ of }: { of: keyof typeof ICONS }) {
  return (
    <svg className="icon" viewBox="0 0 20 20" aria-hidden="true">
      <path d={ICONS[of]} />
    </svg>
  )
}

function wasFolded(): boolean {
  try {
    return localStorage.getItem(FOLDED) === 'yes'
  } catch {
    return false
  }
}

function keepFolded(folded: boolean) {
  try {
    localStorage.setItem(FOLDED, folded ? 'yes' : 'no')
  } catch {
    // The browser does not allow it. The panel opens again next time.
  }
}
