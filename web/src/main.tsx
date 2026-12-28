import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'
import App from './App.tsx'

// Older browsers, such as Safari 16, have no popovers: the menu and the settings would lie open on the page.
if (!('popover' in HTMLElement.prototype)) await import('@oddbird/popover-polyfill')

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <App />
  </StrictMode>,
)
