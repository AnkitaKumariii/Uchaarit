import { count, dateOf } from './resolution.ts'

export type Certificate = { name: string; days: number; first: string; last: string; sample?: boolean }

export const WIDTH = 1600
export const HEIGHT = 1130

const LEFT = 130
const WIDEST = 960 // The mascot stands to the right of this.
const SERIF = '"Newsreader Variable", "Iowan Old Style", "Times New Roman", serif'
const SANS = 'Satoshi, system-ui, sans-serif'
const DOTS_IN_ROW = 21

function picture(src: string): Promise<HTMLImageElement> {
  return new Promise((resolve, reject) => {
    const image = new Image()
    image.onload = () => resolve(image)
    image.onerror = () => reject(new Error(`${src} did not load`))
    image.src = src
  })
}

/** Draws it once the pictures and fonts are here. */
export async function draw(canvas: HTMLCanvasElement, { name, days, first, last, sample }: Certificate) {
  const [logo, mascot] = await Promise.all([
    picture('/logo.webp'),
    picture('/mascot.webp'),
    document.fonts.load(`100px ${SERIF}`, name || 'a'),
    document.fonts.load(`500 30px ${SANS}`).catch(() => []), // It comes from another website. Without it, the next font does.
  ])
  const pen = canvas.getContext('2d')!
  const write = (text: string, y: number, font: string, colour = '#0b0b0b') => {
    pen.font = font
    pen.fillStyle = colour
    pen.fillText(text, LEFT, y)
  }

  pen.fillStyle = '#ffffff'
  pen.fillRect(0, 0, WIDTH, HEIGHT)
  pen.fillStyle = '#20d761'
  pen.fillRect(0, 0, WIDTH, 22)

  pen.drawImage(logo, LEFT, 105, 76, (76 * logo.height) / logo.width)
  pen.font = `52px ${SERIF}`
  pen.fillStyle = '#0b0b0b'
  pen.fillText('Uchaarit', LEFT + 96, 162)

  write(`Certificate, New Year challenge ${last.slice(0, 4)}`, 370, `500 32px ${SANS}`, '#5b5e66')
  let size = 128
  do pen.font = `${size}px ${SERIF}`
  while (pen.measureText(name).width > WIDEST && (size -= 4) > 40)
  write(name, 510, `${size}px ${SERIF}`)
  write(`spoke English for 45 seconds a day, on ${count(days)}.`, 600, `46px ${SERIF}`)
  write(`${dateOf(first, true)} to ${dateOf(last, true)}`, 665, `32px ${SANS}`, '#5b5e66')

  pen.fillStyle = '#20d761'
  for (let i = 0; i < days; i++) {
    pen.beginPath()
    pen.arc(LEFT + 14 + (i % DOTS_IN_ROW) * 44, 770 + Math.floor(i / DOTS_IN_ROW) * 44, 14, 0, Math.PI * 2)
    pen.fill()
  }
  write('The days were counted by Uchaarit, an AI coach for spoken English.', 1010, `26px ${SANS}`, '#5b5e66')

  const wide = 400
  const high = (wide * mascot.height) / mascot.width
  pen.drawImage(mascot, WIDTH - wide - 90, HEIGHT - high - 100, wide, high)

  if (sample) {
    pen.save()
    pen.translate(WIDTH - 330, 250)
    pen.rotate(-0.12)
    pen.font = `500 44px ${SANS}`
    pen.strokeStyle = pen.fillStyle = '#5b5e66'
    pen.lineWidth = 3
    pen.textAlign = 'center'
    pen.fillText('Sample', 0, 15)
    pen.strokeRect(-125, -45, 250, 90)
    pen.restore()
  }
}
