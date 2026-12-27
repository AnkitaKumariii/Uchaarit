import { count, dateOf } from './resolution.ts'

export type Certificate = { name: string; days: number; last: string } // Without a name, it is a sample.

export const WIDTH = 1600
export const HEIGHT = 1130

const MIDDLE = WIDTH / 2
const WIDEST = 1100 // The longest a name can be. Longer ones get smaller letters.
const SERIF = '"Newsreader Variable", "Iowan Old Style", "Times New Roman", serif'
const SANS = 'Satoshi, system-ui, sans-serif'
const BLACK = '#0b0b0b'
const GREY = '#5b5e66'
const RULE = '#c9cbd0'
const DARK_GREEN = '#0f7a37'

function picture(src: string): Promise<HTMLImageElement> {
  return new Promise((resolve, reject) => {
    const image = new Image()
    image.onload = () => resolve(image)
    image.onerror = () => reject(new Error(`${src} did not load`))
    image.src = src
  })
}

/** Draws it once the picture and fonts are here. */
export async function draw(canvas: HTMLCanvasElement, { name, days, last }: Certificate) {
  const [logo] = await Promise.all([
    picture('/logo.webp'),
    document.fonts.load(`100px ${SERIF}`, name || 'a'),
    document.fonts.load(`500 30px ${SANS}`).catch(() => []), // It comes from another website. Without it, the next font does.
  ])
  const pen = canvas.getContext('2d')!
  const write = (text: string, x: number, y: number, font: string, colour = BLACK, spacing = 0) => {
    pen.font = font
    pen.fillStyle = colour
    pen.letterSpacing = `${spacing}px`
    pen.fillText(text, x + spacing / 2, y) // The last letter has space after it too.
    pen.letterSpacing = '0px'
  }
  const line = (from: number, to: number, y: number) => {
    pen.fillStyle = RULE
    pen.fillRect(from, y, to - from, 2)
  }

  pen.fillStyle = '#ffffff'
  pen.fillRect(0, 0, WIDTH, HEIGHT)
  pen.strokeStyle = DARK_GREEN
  pen.lineWidth = 8
  pen.strokeRect(40, 40, WIDTH - 80, HEIGHT - 80)
  pen.lineWidth = 2
  pen.strokeRect(58, 58, WIDTH - 116, HEIGHT - 116)

  pen.textAlign = 'left'
  pen.font = `54px ${SERIF}`
  const mark = 74
  const start = MIDDLE - (mark + 18 + pen.measureText('Uchaarit').width) / 2
  pen.drawImage(logo, start, 118, mark, (mark * logo.height) / logo.width)
  write('Uchaarit', start + mark + 18, 172, `54px ${SERIF}`)

  pen.textAlign = 'center'
  write('CERTIFICATE OF COMPLETION', MIDDLE, 300, `500 36px ${SANS}`, DARK_GREEN, 9)
  write('This certifies that', MIDDLE, 388, `italic 38px ${SERIF}`, GREY)

  const shown = name || '[Your Name] could be here'
  let size = 112
  do pen.font = `${size}px ${SERIF}`
  while (pen.measureText(shown).width > WIDEST && (size -= 4) > 36)
  write(shown, MIDDLE, 520, `${size}px ${SERIF}`, name ? BLACK : GREY)
  line(MIDDLE - 480, MIDDLE + 480, 560)

  write(`has completed the New Year Speaking Challenge ${last.slice(0, 4)}`, MIDDLE, 640, `48px ${SERIF}`)
  write(`by speaking English for 45 seconds a day on ${days} different days.`, MIDDLE, 700, `34px ${SANS}`, GREY)

  const footer = (x: number, text: string, label: string) => {
    write(text, x, 942, `36px ${SERIF}`)
    line(x - 190, x + 190, 962)
    write(label, x, 1004, `26px ${SANS}`, GREY)
  }
  footer(390, dateOf(last, true), 'Date completed')
  footer(WIDTH - 390, 'Uchaarit', 'AI English speaking coach')
  seal(pen, MIDDLE, 895, days)
}

/** A round seal with a wavy edge and the number of days. */
function seal(pen: CanvasRenderingContext2D, x: number, y: number, days: number) {
  const waves = 28
  pen.beginPath()
  for (let i = 0; i <= 360; i++) {
    const angle = (i / 360) * Math.PI * 2
    const far = 112 + 5 * Math.cos(angle * waves)
    pen.lineTo(x + far * Math.cos(angle), y + far * Math.sin(angle))
  }
  pen.fillStyle = DARK_GREEN
  pen.fill()
  pen.strokeStyle = '#ffffff'
  pen.lineWidth = 2
  pen.beginPath()
  pen.arc(x, y, 94, 0, Math.PI * 2)
  pen.stroke()
  pen.fillStyle = '#ffffff'
  pen.font = `92px ${SERIF}`
  pen.fillText(String(days), x, y + 20)
  pen.font = `500 24px ${SANS}`
  pen.fillText(count(days).split(' ')[1].toUpperCase(), x, y + 56)
}
