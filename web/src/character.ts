import {
  BufferAttribute,
  BufferGeometry,
  CanvasTexture,
  CapsuleGeometry,
  Color,
  CylinderGeometry,
  DirectionalLight,
  Group,
  Mesh,
  MeshBasicMaterial,
  MeshPhysicalMaterial,
  NeutralToneMapping,
  PerspectiveCamera,
  PlaneGeometry,
  PMREMGenerator,
  Scene,
  SphereGeometry,
  SRGBColorSpace,
  TorusGeometry,
  Vector3,
  WebGLRenderer,
} from 'three'

/** What the mascot can feel. The page asks for one, and the face and body move there softly. */
export type Mood =
  | 'calm'
  | 'curious'
  | 'happy'
  | 'worried'
  | 'sleepy'
  | 'laughing'
  // For a chat.
  | 'greeting'
  | 'speaking'
  | 'listening'
  | 'thinking'
  | 'pointing' // To the side.
  | 'pointingDown'
  | 'pleased'
  | 'encouraging'
  | 'straining'

type Pose = {
  open: number // Height of the eyes: 1 is open, 0 is shut.
  size: number // Of the eyes.
  arc: number // Bends the eyes: 1 is a happy ∩, -1 is a shut, sleeping ∪.
  lid: number // How far a lid covers the eye from above.
  slant: number // Above 0, the lids fall towards the outside, which looks worried.
  smile: number // Below 0 is a sad mouth.
  mouth: number // How far it is open.
  cheeks: number
  hands: number // How high they are.
  tilt: number // Of the head, sideways.
  wink: number // Shuts one eye.
  nod: number // How deep the head nods, again and again.
}

const CALM: Pose = { open: 1, size: 1, arc: 0, lid: 0, slant: 0, smile: 1, mouth: 0, cheeks: 0.35, hands: 0, tilt: 0, wink: 0, nod: 0 }
const POSES: Record<Mood, Pose> = {
  calm: CALM,
  curious: { ...CALM, size: 1.14, smile: 0.7, mouth: 0.16, hands: 0.25, tilt: 0.13 },
  happy: { ...CALM, open: 0.42, arc: 1, smile: 1.25, mouth: 0.75, cheeks: 1, hands: 0.9 },
  worried: { ...CALM, size: 1.06, lid: 0.25, slant: 0.4, smile: -0.8, cheeks: 0.1, hands: 0.4, tilt: -0.08 },
  sleepy: { ...CALM, open: 0.2, arc: -0.8, smile: 0.5, cheeks: 0.5, hands: -0.25, tilt: 0.16 },
  laughing: { ...CALM, open: 0.34, arc: 1.25, smile: 1.35, mouth: 1, cheeks: 1, hands: 1.2 },
  greeting: { ...CALM, size: 1.08, smile: 1.3, mouth: 0.6, cheeks: 0.8, tilt: 0.1 },
  speaking: { ...CALM, smile: 1.1, cheeks: 0.5, hands: 0.15 },
  listening: { ...CALM, size: 1.1, smile: 0.9, tilt: 0.09, nod: 0.05 },
  thinking: { ...CALM, size: 0.98, lid: 0.12, smile: 0.25, tilt: -0.1 },
  pointing: { ...CALM, size: 1.08, smile: 1.15, mouth: 0.35, cheeks: 0.6 },
  pointingDown: { ...CALM, size: 1.08, smile: 1.15, mouth: 0.35, cheeks: 0.6 },
  pleased: { ...CALM, open: 0.42, arc: 0.9, smile: 1.2, cheeks: 0.9, hands: 0.1, nod: 0.07 },
  encouraging: { ...CALM, size: 1.05, smile: 1.35, mouth: 0.4, cheeks: 0.9, tilt: 0.1, wink: 1 },
  straining: { ...CALM, size: 1.12, smile: 0.1, mouth: 0.22, tilt: 0.2 },
}

/** Where a hand goes when it has something to do: across, up, forward, and how far it is turned. */
type Hand = [number, number, number, number]
const HANDS: Partial<Record<Mood, { left?: Hand; right?: Hand }>> = {
  greeting: { right: [1.34, -0.5, 0.4, -0.35] },
  thinking: { right: [0.5, -0.8, 1.02, 0.6] },
  pointing: { right: [1.3, -0.62, 0.55, -1.5] },
  pointingDown: { right: [1.12, -1.2, 0.5, -2.85] },
  encouraging: { left: [-1.2, -0.72, 0.5, 0.15] },
  straining: { right: [1.3, -0.12, 0.42, 0.3] },
}

const GREEN = '#10c94e'
const BLACK = '#0b0b0b'

const smooth = (from: number, to: number, x: number) => {
  const t = Math.min(1, Math.max(0, (x - from) / (to - from)))
  return t * t * (3 - 2 * t)
}

// The head is a wide ball that rises to a soft tip. The face is an oval cut into its front.
const HEAD = { x: 1.22, y: 0.92, z: 1.02 }
const FACE = { x: 0.93, y: 0.56, down: -0.14 }

/** 0 in the middle of the face and 1 on its edge. */
const fromFace = (x: number, y: number) =>
  (Math.abs(x / FACE.x) ** 2.3 + Math.abs((y - FACE.down) / FACE.y) ** 2.3) ** (1 / 2.3)

/** How far forward the face is at this place. */
const faceAt = (x: number, y: number) =>
  HEAD.z * Math.sqrt(Math.max(0, 1 - (x / HEAD.x) ** 2 - (y / HEAD.y) ** 2)) - 0.012

function headShape(): BufferGeometry {
  const shape = new SphereGeometry(1, 144, 112).rotateY(Math.PI / 2) // The seam goes to the back.
  const points = shape.attributes.position
  const p = new Vector3()
  for (let i = 0; i < points.count; i++) {
    p.fromBufferAttribute(points, i)
    const across = Math.hypot(p.x, p.z)
    const tip = smooth(0.3, 0.85, p.y) * 0.34 * Math.exp(-Math.sqrt(across ** 2 + 0.006) / 0.24)
    p.set(p.x * HEAD.x, p.y * HEAD.y + tip, p.z * HEAD.z)
    if (p.z > 0) {
      const away = fromFace(p.x, p.y)
      const rim = 0.035 * Math.exp(-(((away - 1.1) / 0.11) ** 2))
      p.multiplyScalar(1 + rim - 0.09 * smooth(1.04, 0.95, away))
    }
    points.setXYZ(i, p.x, p.y, p.z)
  }
  shape.computeVertexNormals()
  return shape
}

/** A grid of points, `across` by `down`, that is shaped later. */
function sheet(across: number, down: number): BufferGeometry {
  return new PlaneGeometry(1, 1, across, down)
}

function faceShape(): BufferGeometry {
  const AROUND = 96
  const shape = sheet(AROUND, 20)
  const points = shape.attributes.position
  for (let i = 0; i < points.count; i++) {
    const angle = ((i % (AROUND + 1)) / AROUND) * Math.PI * 2
    const out = Math.floor(i / (AROUND + 1)) / 20
    const [c, s] = [Math.cos(angle), Math.sin(angle)]
    const round = 1.05 * out * (Math.abs(c) ** 2.3 + Math.abs(s) ** 2.3) ** (-1 / 2.3)
    const x = c * round * FACE.x
    const y = s * round * FACE.y + FACE.down
    points.setXYZ(i, x, y, faceAt(x, y))
  }
  shape.computeVertexNormals()
  return shape
}

/** A drop that points up, for the body and the hands. */
function dropShape(point: number): BufferGeometry {
  const shape = new SphereGeometry(1, 40, 28)
  const points = shape.attributes.position
  for (let i = 0; i < points.count; i++) {
    const y = points.getY(i)
    const narrow = 1 - point * smooth(-0.5, 1.1, y)
    points.setXYZ(i, points.getX(i) * narrow, y, points.getZ(i) * narrow)
  }
  shape.computeVertexNormals()
  return shape
}

/** A soft round spot, for the cheeks and the shadow. */
function spot(colour: string): MeshBasicMaterial {
  const canvas = document.createElement('canvas')
  canvas.width = canvas.height = 64
  const pen = canvas.getContext('2d')!
  const fade = pen.createRadialGradient(32, 32, 0, 32, 32, 32)
  fade.addColorStop(0, colour)
  fade.addColorStop(1, `${colour}00`)
  pen.fillStyle = fade
  pen.fillRect(0, 0, 64, 64)
  const map = new CanvasTexture(canvas)
  map.colorSpace = SRGBColorSpace
  return new MeshBasicMaterial({ map, transparent: true, depthWrite: false, toneMapped: false })
}

/** The studio that shines on the character: soft white all around, and two lamps that show in the eyes. */
function studio(renderer: WebGLRenderer) {
  const room = new Scene()
  const glow = (colour: string, strength: number) =>
    new MeshBasicMaterial({ color: new Color(colour).multiplyScalar(strength), side: 2 })
  const parts: [BufferGeometry, MeshBasicMaterial, [number, number, number]][] = [
    [new SphereGeometry(20, 24, 16), glow('#f4fff8', 0.74), [0, 0, 0]],
    [new SphereGeometry(19, 24, 12, 0, 7, Math.PI * 0.62), glow('#8f9c95', 0.55), [0, 0, 0]],
    [new PlaneGeometry(4, 6), glow('#ffffff', 26), [-9, 9, 9]],
    [new PlaneGeometry(2, 7), glow('#ffffff', 20), [12, 5, 5]],
    [new PlaneGeometry(12, 4), glow('#ffffff', 3), [0, 13, -6]],
  ]
  for (const [shape, material, place] of parts) {
    const part = new Mesh(shape, material)
    part.position.set(...place)
    part.lookAt(0, 0, 0)
    room.add(part)
  }
  const maker = new PMREMGenerator(renderer)
  const light = maker.fromScene(room, 0.02).texture
  maker.dispose()
  for (const [shape, material] of parts) {
    shape.dispose()
    material.dispose()
  }
  return light
}

const EYE = { x: 0.165, y: 0.205, z: 0.1 }
const MOUTH = { across: 28, down: 6 }

/** Where one of them sits: to the right, to the front, and how far they are turned to the right. */
export type Seat = { colour?: string; glasses?: boolean; x?: number; z?: number; turn?: number }
/** Everyone in one picture, who may sit at a table of this size. */
export type Cast = { seats: readonly Seat[]; table?: { wide: number; deep: number; z: number }; stools?: boolean }

const ALONE: Cast = { seats: [{}] }

/** What all of them share, so that four cost little more than one. */
function makeParts() {
  const eye = new SphereGeometry(1, 36, 26).rotateY(Math.PI / 2)
  return {
    head: headShape(),
    face: faceShape(),
    ball: new SphereGeometry(0.25, 40, 28),
    eye,
    glint: new SphereGeometry(1, 16, 12),
    cheek: new PlaneGeometry(0.34, 0.22),
    belly: dropShape(0.26),
    hand: dropShape(0.42),
    white: new MeshPhysicalMaterial({ color: '#ffffff', roughness: 0.42, clearcoat: 0.25, clearcoatRoughness: 0.3 }),
    black: new MeshPhysicalMaterial({ color: BLACK, roughness: 0.16, clearcoat: 1, clearcoatRoughness: 0.04 }),
    shine: new MeshBasicMaterial({ color: '#ffffff', toneMapped: false }),
    ink: new MeshBasicMaterial({ vertexColors: true, toneMapped: false, side: 2 }),
    slate: new MeshPhysicalMaterial({ color: '#3b434d', roughness: 0.5, clearcoat: 0.6, clearcoatRoughness: 0.25 }),
  }
}
type Parts = ReturnType<typeof makeParts>

/** Uchaarit's mascot, or several of them around a table, drawn on one canvas. `step` moves them on by some milliseconds
 *  and draws them. */
export function createStage({ seats, table, stools }: Cast = ALONE) {
  const renderer = new WebGLRenderer({ alpha: true, antialias: true, powerPreference: 'low-power' })
  renderer.toneMapping = NeutralToneMapping
  const scene = new Scene()
  scene.environment = studio(renderer)
  const sun = new DirectionalLight('#ffffff', 2)
  sun.position.set(-3, 5, 5)
  scene.add(sun)
  const camera = new PerspectiveCamera(24, 1, 1, 40)
  if (table) {
    camera.fov = 13 // From further away, so that those at the ends are not stretched.
    camera.position.set(0, 1.6, 18.5)
    camera.lookAt(0, -0.2, 0)
  } else {
    camera.position.set(0, 0.1, 10.4)
    camera.lookAt(0, -0.12, 0)
  }

  const parts = makeParts()
  const characters = seats.map((seat, i) => {
    const character = createCharacter(parts, seat, i * 1300, !table)
    character.root.position.set(seat.x ?? 0, 0, seat.z ?? 0)
    character.root.rotation.y = seat.turn ?? 0
    scene.add(character.root)
    if (stools) {
      const stool = new Mesh(new CylinderGeometry(0.52, 0.4, 0.42, 40), parts.slate)
      stool.position.set(seat.x ?? 0, -1.93, seat.z ?? 0)
      scene.add(stool)
    }
    return character
  })
  if (table) {
    const top = new Mesh(new CylinderGeometry(1, 0.97, 0.16, 72), parts.slate)
    top.scale.set(table.wide, 1, table.deep)
    top.position.set(0, stools ? -1.42 : -1.62, table.z)
    scene.add(top)
    if (stools) {
      const leg = new Mesh(new CylinderGeometry(0.13, 0.3, 0.66, 32), parts.slate)
      leg.position.set(0, -1.82, table.z)
      scene.add(leg)
    }
  }

  return {
    element: renderer.domElement,
    characters: characters as readonly Character[],
    step: (passed: number) => {
      for (const character of characters) character.step(passed)
      renderer.render(scene, camera)
    },
    resize: (width: number, height: number) => {
      camera.aspect = width / Math.max(1, height)
      camera.updateProjectionMatrix()
      renderer.setPixelRatio(2) // Also on plain screens, where its edges would look rough.
      renderer.setSize(width, height)
    },
    remove: () => {
      scene.traverse((part) => {
        if (!(part instanceof Mesh)) return
        part.geometry.dispose()
        part.material.map?.dispose()
        part.material.dispose()
      })
      scene.environment?.dispose()
      renderer.dispose()
      renderer.forceContextLoss() // Browsers allow only a few at a time, and this page opens after every chat.
      renderer.domElement.remove()
    },
  }
}

export type Stage = ReturnType<typeof createStage>

/** One of them. `from`: its clock starts here, so that several do not move or blink together. */
function createCharacter(parts: Parts, { colour = GREEN, glasses }: Seat, from: number, floats: boolean) {
  const { white, black, shine, ink } = parts
  const green = new MeshPhysicalMaterial({ color: colour, roughness: 0.42, clearcoat: 1, clearcoatRoughness: 0.1 })
  const pink = spot('#ff8fa3')
  const shade = spot('#0b3d20')

  const root = new Group()
  const all = new Group()
  const head = new Group()
  root.add(all)
  all.add(head)
  head.add(new Mesh(parts.head, green), new Mesh(parts.face, white))

  const ball = new Mesh(parts.ball, green)
  head.add(ball)

  const round = parts.eye.attributes.position.clone()
  const eyes = [-1, 1].map((side) => {
    const eye = new Mesh(parts.eye.clone(), black)
    const glint = new Mesh(parts.glint, shine)
    head.add(eye, glint)
    return { side, eye, glint }
  })

  const mouth = new Mesh(sheet(MOUTH.across, MOUTH.down), ink)
  mouth.geometry.setAttribute('color', new BufferAttribute(new Float32Array(mouth.geometry.attributes.position.count * 3), 3))
  head.add(mouth)

  const cheeks = [-1, 1].map((side) => {
    const cheek = new Mesh(parts.cheek, pink)
    cheek.position.set(side * 0.68, -0.32, faceAt(0.68, -0.32) + 0.035)
    cheek.rotation.set(0.35, side * 0.7, 0, 'YXZ')
    head.add(cheek)
    return cheek
  })

  if (glasses) {
    for (const side of [-1, 1]) {
      const glass = new Mesh(new TorusGeometry(0.29, 0.03, 12, 48), black)
      glass.position.set(side * 0.43, -0.13, faceAt(0.43, -0.13) + 0.1)
      glass.rotation.set(0.09, side * 0.32, 0, 'YXZ')
      head.add(glass)
    }
    const bridge = new Mesh(new CapsuleGeometry(0.026, 0.2, 6, 12), black)
    bridge.position.set(0, -0.1, faceAt(0, -0.1) + 0.09)
    bridge.rotation.z = Math.PI / 2
    head.add(bridge)
  }

  const body = new Group()
  const belly = new Mesh(parts.belly, green)
  belly.scale.set(0.47, 0.42, 0.4)
  body.add(belly)
  // Three bars of sound: this one listens to voices.
  for (const [x, tall] of [[-0.11, 0.05], [0, 0.13], [0.11, 0.08]]) {
    const bar = new Mesh(new CapsuleGeometry(0.034, tall, 6, 12), white)
    bar.position.set(x, -0.05, 0.4 - x * x * 1.6)
    bar.rotation.x = -0.1
    body.add(bar)
  }
  all.add(body)

  const hands = [-1, 1].map((side) => {
    const hand = new Mesh(parts.hand, green)
    hand.scale.set(0.17, 0.27, 0.15)
    all.add(hand)
    return { side, hand, at: [side * 0.77, -1.17, 0.2, side * 1.05] }
  })

  const shadow = new Mesh(new PlaneGeometry(1, 1), shade)
  shadow.position.set(0, -1.93, 0)
  shadow.rotation.x = -1.25
  if (floats) root.add(shadow)

  let mood: Mood = 'calm'
  const pose = { ...CALM }
  let voice = 0 // How loud it is talking right now, from 0 to 1.
  let said = 0
  const aim = { x: 0, y: 0 } // Where to look, from -1 to 1.
  const gaze = { x: 0, y: 0 }
  const turn = { x: 0, y: 0 } // The head follows the eyes more slowly.
  const knot = { x: 0, z: 0, vx: 0, vz: 0 } // The ball on top swings after the head.
  let time = from
  let blinkAt = from + 2200
  let hopAt = -Infinity

  const shapeEye = (eye: Mesh, side: number, open: number, arc: number) => {
    const points = eye.geometry.attributes.position
    const top = 1 - pose.lid * 1.4
    for (let i = 0; i < points.count; i++) {
      const [x, y, z] = [round.getX(i), round.getY(i), round.getZ(i)]
      const over = y - (top - pose.slant * x * side)
      const covered = y - (over + Math.sqrt(over * over + 0.012)) / 2 // The lid's edge is round.
      // A thin eye keeps its thickness, so a happy eye is a fat curve and not a hair.
      const high = covered * Math.max(open, 0.13) + arc * (1 - open) * (0.42 - x * x * 0.95)
      points.setXYZ(i, x * EYE.x * pose.size * (1 + 0.12 * (1 - open)), high * EYE.y * pose.size, z * EYE.z)
    }
    points.needsUpdate = true
    eye.geometry.computeVertexNormals()
  }

  const shapeMouth = () => {
    const { position, color } = mouth.geometry.attributes
    const open = Math.min(1.15, pose.mouth + said * 1.2)
    const wide = 0.15 + 0.035 * pose.mouth - 0.01 * said
    for (let i = 0; i < position.count; i++) {
      const u = ((i % (MOUTH.across + 1)) / MOUTH.across) * 2 - 1
      const v = Math.floor(i / (MOUTH.across + 1)) / MOUTH.down
      const line = 0.019 * Math.sqrt(1 - u ** 6) // Half of its thickness, with round ends.
      const bend = 0.075 * pose.smile * (u * u - 0.5) * (1 - 0.45 * open)
      const x = u * wide + gaze.x * 0.07
      const y = -0.32 + gaze.y * 0.05 + bend + line - v * (2 * line + 0.2 * open * Math.sqrt(1 - u * u))
      position.setXYZ(i, x, y, faceAt(x, y) + 0.008)
      const tongue = smooth(0.62, 0.7, v - 0.25 * u * u) * smooth(0.25, 0.6, open)
      color.setXYZ(i, 0.004 + 0.9 * tongue, 0.004 + 0.12 * tongue, 0.004 + 0.17 * tongue)
    }
    position.needsUpdate = color.needsUpdate = true
  }

  const step = (passed: number) => {
    time += passed
    const seconds = time / 1000
    const near = (pace: number) => 1 - Math.exp(-passed / pace)

    said += (voice - said) * near(45)
    const goal = POSES[mood]
    for (const key of Object.keys(pose) as (keyof Pose)[]) pose[key] += (goal[key] - pose[key]) * near(90)
    for (const axis of ['x', 'y'] as const) {
      gaze[axis] += (aim[axis] - gaze[axis]) * near(70)
      turn[axis] += (aim[axis] - turn[axis]) * near(260)
    }

    if (time > blinkAt + 170) blinkAt = time + 1800 + Math.random() * 3200
    const blink = time > blinkAt ? Math.sin(((time - blinkAt) / 170) * Math.PI) : 0
    const open = pose.open * (1 - blink)

    const hop = time - hopAt < 620 ? Math.sin(((time - hopAt) / 620) * Math.PI) : 0
    const laugh = mood === 'laughing' ? Math.sin(seconds * 26) * 0.025 : 0
    const float = Math.sin(seconds * 1.7) * 0.045
    const slow = mood === 'sleepy' ? 0.5 : 1

    all.position.y = hop * 0.3
    head.position.y = 0.05 + float + laugh
    const before = head.rotation.z
    const nod = pose.nod * (1 - Math.cos(seconds * 5)) * Math.max(0, Math.sin(seconds * 1.1)) + said * 0.05
    head.rotation.set(-turn.y * 0.26 + nod + (mood === 'sleepy' ? 0.14 : 0), turn.x * 0.42, pose.tilt + Math.sin(seconds * 0.9) * 0.025 - turn.x * 0.05)

    const pull = (before - head.rotation.z) * 9 + Math.sin(seconds * 1.7 - 0.8) * 0.02
    const t = Math.min(passed, 40) / 1000
    knot.vx += ((pull - turn.x * 0.1 - knot.x) * 160 - knot.vx * 9) * t
    knot.vz += ((laugh * 2 - hop * 0.14 - knot.z) * 160 - knot.vz * 9) * t
    knot.x += knot.vx * t
    knot.z += knot.vz * t
    ball.position.set(knot.x, 1.44 + knot.z, 0)
    ball.rotation.z = -knot.x

    for (const { side, eye, glint } of eyes) {
      const x = side * 0.43 + gaze.x * 0.11
      const y = -0.13 + gaze.y * 0.1
      eye.position.set(x, y, faceAt(x, y) + 0.015)
      eye.rotation.set(-y * 0.7, x * 0.75, 0, 'YXZ')
      const shut = side < 0 ? 1 - pose.wink * 0.75 : 1
      shapeEye(eye, side, open * shut, pose.arc + (side < 0 ? pose.wink : 0))
      const seen = smooth(0.45, 0.85, open * shut) * (1 - pose.lid) * pose.size
      glint.scale.setScalar(0.036 * seen + 1e-4)
      glint.position.copy(eye.position).add(new Vector3(-0.045, 0.085 * open, EYE.z * 0.86))
    }
    shapeMouth()
    pink.opacity = 0.75 * pose.cheeks
    for (const cheek of cheeks) cheek.position.y = -0.33 + 0.03 * pose.cheeks

    body.position.set(turn.x * 0.05, -1.32 + Math.sin(seconds * 1.7 - 0.5) * 0.035, 0.1)
    body.rotation.y = turn.x * 0.35
    body.scale.setScalar(1 + Math.sin(seconds * 1.7) * 0.012)
    for (const { side, hand, at } of hands) {
      const wave = pose.hands > 0.7 ? Math.sin(seconds * 11 + side) * 0.16 : 0
      const up = pose.hands
      const beat = Math.sin(seconds * 1.7 * slow - 1 + side * 0.4) * 0.05
      const busy = HANDS[mood]?.[side < 0 ? 'left' : 'right']
      const sway = mood === 'greeting' ? Math.sin(seconds * 9) * 0.35 : 0
      const goal = busy ?? [side * (0.77 + 0.2 * Math.max(0, up)), -1.17 + up * 0.17, 0.2, side * (1.05 - 2.1 * Math.max(0, up))]
      for (const i of [0, 1, 2, 3]) at[i] += (goal[i] - at[i]) * near(110)
      const poke = mood === 'pointing' ? Math.max(0, Math.sin(seconds * 6)) * 0.07 : 0
      const press = mood === 'pointingDown' ? Math.max(0, Math.sin(seconds * 6)) * 0.07 : 0
      const talks = mood === 'speaking' ? said * 0.3 * Math.max(0, Math.sin(seconds * 4.5 + side * 1.6)) : 0
      hand.position.set(at[0] + poke, at[1] + beat + talks - press - said * 0.05, at[2])
      hand.rotation.z = at[3] + wave + (busy ? sway : 0)
    }
    const low = 1 - hop * 0.3
    shadow.scale.set(1.7 * low, 1 * low, 1)
    shade.opacity = 0.34 * low
  }

  return {
    root,
    step,
    look: (x: number, y: number) => Object.assign(aim, { x, y }),
    feel: (next: Mood) => {
      mood = next
    },
    say: (loudness: number) => {
      voice = loudness
    },
    hop: () => {
      hopAt = time
    },
  }
}

/** What others may do with one of them. */
export type Character = Omit<ReturnType<typeof createCharacter>, 'root' | 'step'>
