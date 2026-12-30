'use strict'

// Generate the standalone background with node spiral.cjs > spiral.svg
// All distances use the unscaled atlas coordinate system.
const { PI, cos, sin, log, exp, sqrt, hypot, round } = Math
const turn = 2 * PI
const tilt = 53 * PI / 180
const C = cos(tilt)
const S = sin(tilt)

let seed = 0x6127dc9b
function uniform() {
  seed ^= seed << 13
  seed ^= seed >>> 17
  seed ^= seed << 5
  return (seed >>> 0) / 4294967296
}
const normal = () => sqrt(-2 * log(uniform())) * cos(turn * uniform())
const between = (a, b) => a + (b - a) * uniform()
const tenth = x => round(10 * x) / 10
const alpha = x => round(1000 * Math.min(1, Math.max(0, x))) / 1000
function ramp(x) {
  const u = Math.max(0, Math.min(1, x))
  return u * u * (3 - 2 * u)
}

const svg = []
const emit = s => svg.push(s)
emit('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1600 1000" width="1600" height="1000" aria-hidden="true">')
emit('<defs>')
function gradient(id, stops, attrs = '', type = 'radialGradient') {
  const body = stops.map(([at, rgb, a = 1]) =>
    `<stop offset="${at}" stop-color="#${rgb}" stop-opacity="${a}"/>`
  ).join('')
  emit(`<${type} id="dq-${id}"${attrs}>${body}</${type}>`)
}
gradient('sky', [
  [0,'14273c'], [.42,'0b1a30'], [.74,'071223'], [1,'030814']
], ' cy=".511" r=".69"')
gradient('disk', [
  [0,'c49363',.72], [.21,'915641',.51], [.39,'475277',.47],
  [.61,'20456a',.36], [.8,'152c50',.18], [1,'0b1937',0]
])
gradient('bulge', [
  [0,'fff6d7'], [.11,'ffde99',.96], [.22,'ffc06a',.83],
  [.38,'e89a50',.6], [.56,'c07848',.34], [.76,'a9593b',.13], [1,'81423f',0]
])
gradient('nucleus', [
  [0,'fffffb'], [.1,'fffef3'], [.22,'fff2c3',.98], [.34,'ffdf91',.91],
  [.49,'ffc05d',.63], [.65,'ffae4e',.32], [.82,'ff9e44',.09], [1,'ff8742',0]
])
gradient('heart', [
  [0,'ffffff'], [.19,'fffffb'], [.39,'fffef1',.91], [.69,'fff6c8',.45], [1,'ffeba4',0]
])

// Profiles have soft tails so that individual gas clouds meet without seams.
const spectra = {
  ocean:  ['417e9f','2e6593','1a3b72'],
  iris:   ['72649c','564986','342e6a'],
  gas:    ['77cedd','51a5c7','236197'],
  lilac:  ['b3a3e4','9281ce','574d99'],
  ice:    ['d6fcff','89dffb','3c8dcd'],
  pearl:  ['fff1d5','f5c387','cb7f52'],
  rose:   ['ffe3da','f19da8','b05c8a'],
  veil:   ['040a16','07101e','0c1323'],
  umber:  ['1e121d','2a1b23','442429']
}
for (const [id, [a,b,c]] of Object.entries(spectra)) {
  gradient(id, [
    [0,a], [.12,a,.9], [.25,b,.65], [.4,b,.34],
    [.56,c,.12], [.73,c,.026], [.86,c,.006], [1,c,0]
  ])
}
gradient('edge', [
  [0,'020711',0], [.46,'020711',0], [.65,'020711',.11],
  [.79,'020611',.4], [.9,'020610',.68], [1,'01050e',.86]
], ' cy=".511" r=".68"')
gradient('margin', [
  [0,'030812',.86], [.1,'030812',.78], [.16,'030812',.64],
  [.22,'030812',.17], [.26,'030812',.025], [.3,'030812',0],
  [.7,'030812',0], [.74,'030812',.025], [.78,'030812',.17],
  [.84,'030812',.64], [.9,'030812',.78], [1,'030812',.86]
], '', 'linearGradient')
emit('</defs>')

const field = id => emit(`<rect width="1600" height="1000" fill="url(#dq-${id})"/>`)
function oval(id, rx, ry, y = 0, a = 1) {
  emit(`<ellipse cy="${y}" rx="${rx}" ry="${ry}" fill="url(#dq-${id})" opacity="${a}"/>`)
}

// At any projected position, increasing height above the disk is nearer the
// observer. Paint the layers from below the disk up through its dust lanes.
const layer = () => ({light:new Map(), stars:new Map(), dust:new Map(), grains:new Map()})
const depth = Array.from({length:8}, layer)
function at(z) {
  return depth[z < -21 ? 0 : z < -10 ? 1 : z < -4 ? 2 : z < 0 ? 3 :
               z < 4 ? 4 : z < 10 ? 5 : z < 21 ? 6 : 7]
}
function append(map, key, item) {
  if (!map.has(key)) map.set(key, [])
  map.get(key).push(item)
}
function project(x, y, z) {
  const h = z + .000026 * (x*x - y*y + 1.6*x*y)
  return { x, y:C*y - S*h, layer:at(h) }
}

// Collapse a 3D ellipsoid along the viewing ray. The two columns of the
// matrix retain its projected covariance, including the vertical thickness.
function cloud(p, t, along, across, high, id, opacity) {
  const a = alpha(opacity)
  if (a < .003) return
  const l = along * along
  const w = across * across
  const u = sqrt(t.x*t.x*l + t.y*t.y*w)
  const v = C*t.x*t.y*(l-w) / u
  const d = sqrt(C*C * l*w / (u*u) + S*S * high*high)
  const m = `${tenth(u)} ${tenth(v)} 0 ${tenth(d)} ${tenth(p.x)} ${tenth(p.y)}`
  const map = (id === 'veil' || id === 'umber') ? p.layer.dust : p.layer.light
  append(map, id, `<circle r="1" opacity="${a}" transform="matrix(${m})"/>`)
}

const colors = ['96dff3','c1d9ff','d6c6ff','ffe1ae','f1a976','ffffef']
const sizes = [[5,.33],[7,.51],[10,.73],[14,.88],[20,.97],[27,1]]
function point(p, color, size) {
  // Round line caps on short nonzero segments keep very faint points portable.
  append(p.layer.stars, color * sizes.length + size, `M${round(10*p.x)} ${round(10*p.y)}h1`)
}
function spark(p, color, size) {
  const id = color === 3 || color === 4 ? 'pearl' : color === 2 ? 'lilac' : 'ice'
  const radius = between(1.5,2.8) * size
  append(p.layer.light, id, `<circle cx="${tenth(p.x)}" cy="${tenth(p.y)}" r="${tenth(radius)}" opacity=".47"/>`)
  point(p, color, size)
}
// Pack the finest ragged edges into small, tangent-aligned grain strokes.
function grain(p,t,id,brightness) {
  if (uniform() > brightness) return
  const len = between(2,10)
  const dx = round(t.x*len + normal())
  const dy = round(t.y*len*C + normal())
  const path = `M${round(2*p.x)} ${round(2*p.y)}l${dx} ${dy}`
  append(p.layer.grains,(id === 'veil' ? 0 : 3) + Math.floor(3*uniform()),path)
}
function paint(scene) {
  function mist(map) {
    for (const [id, shapes] of map) emit(`<g fill="url(#dq-${id})">${shapes.join('')}</g>`)
  }
  mist(scene.light)
  emit('<g transform="scale(.1)" fill="none" stroke-linecap="round">')
  for (const [key, points] of scene.stars) {
    const [width,a] = sizes[key % sizes.length]
    const color = colors[Math.floor(key / sizes.length)]
    for (let i = 0; i < points.length; i += 1250) {
      const path = points.slice(i,i+1250).join('')
      emit(`<path stroke="#${color}" stroke-width="${width}" opacity="${a}" d="${path}"/>`)
    }
  }
  emit('</g>')
  mist(scene.dust)
  if (scene.grains.size) {
    emit('<g transform="scale(.5)" fill="none" stroke-linecap="round">')
    for (const [key,bits] of scene.grains) {
      const color = key < 3 ? '040912' : '241520'
      const width = 2 + key%3
      const a = [.27,.19,.13][key%3]
      emit(`<path stroke="#${color}" stroke-width="${width}" opacity="${a}" d="${bits.join('')}"/>`)
    }
    emit('</g>')
  }
}

const sky = layer()
for (let i = 0; i < 2700; i++) {
  const p = {x:1600*uniform(), y:1000*uniform(), layer:sky}
  const color = uniform() < .2 ? 3 : i % 3
  const q = uniform()
  if (q < .012) spark(p, color, 3)
  else point(p, color, q < .09 ? 2 : q < .39 ? 1 : 0)
}
field('sky')
paint(sky)
emit('<g transform="translate(800 511) rotate(-18)">')
oval('disk',745,459)
oval('bulge',277,177,19)

// The thick older disk follows an exponential surface density. A hotter
// central population spreads in height and remains visible above the dust.
for (let i = 0; i < 9800; i++) {
  const old = i < 6050
  const r = -(old ? 136 : 47) * log(uniform()*uniform())
  if (r > 725) continue
  const theta = turn*uniform()
  const p = project(r*cos(theta), r*sin(theta), normal() * (old ? 26 : 43))
  const warm = uniform() < .32 + .6*exp(-r/188)
  const color = warm ? (uniform() < .66 ? 3 : 4) : i % 3
  const q = uniform()
  point(p, color, q < .023 ? 3 : q < .14 ? 2 : q < .51 ? 1 : 0)
}

// Two unequal logarithmic arms with three shorter forks. The forks diverge
// gradually and fade independently, leaving room between the brightest arcs.
const arms = [
  {start:48, end:708, pitch:2.86, offset:.095, power:1, blue:true},
  {start:56, end:669, pitch:2.61, offset:PI+.045, power:.92, blue:false},
  {start:166, end:616, parent:0, fork:1.19, power:.49, blue:false},
  {start:208, end:639, parent:1, fork:1.62, power:.52, blue:true},
  {start:279, end:592, parent:0, fork:-1.41, power:.31, blue:true}
]
function trace(i,r) {
  const arm = arms[i]
  const parent = arm.parent ?? i
  const root = arms[parent]
  const bend = arm.fork ? arm.fork*log(r/arm.start) : 0
  const theta = root.offset + root.pitch*log((r+23)/519) + bend
    + .08*sin(r/61+3.4*parent) + .023*sin(r/24+1.2*parent)
  const radius = r*(1 + .018*sin(r/22+i) + .009*sin(r/11+2*i))
  return {x:radius*cos(theta), y:radius*sin(theta)}
}
function frame(i,r) {
  const arm = arms[i]
  const a = trace(i,r)
  const b = trace(i,r+1)
  const norm = hypot(b.x-a.x,b.y-a.y)
  const t = {x:(b.x-a.x)/norm, y:(b.y-a.y)/norm}
  const w = (9 + .053*r) * (arm.fork ? .74 : 1)
  const f = ramp((r-arm.start)/72)*ramp((arm.end-r)/175)
  const knots = .78 + .13*sin(r/18+i*3.7) + .09*sin(r/7+2*i)
  const brightness = f * knots * arm.power
  const pos = (along,across,z) => project(
    a.x+t.x*along-t.y*across, a.y+t.y*along+t.x*across, z
  )
  return {pos,t,w,brightness}
}

for (const [i,arm] of arms.entries()) {
  const {start,end,blue,power} = arm
  for (let r = start; r < end; r += 9) {
    const {pos,t,w,brightness} = frame(i,r)
    const p = pos(0,normal()*.24*w, -14+normal()*7)
    cloud(p,t,8*w+42,5.9*w,2.2*w,blue ? 'ocean' : 'iris',.118*brightness)
  }
  for (let r = start; r < end; r += 3.4) {
    const {pos,t,w,brightness} = frame(i,r)
    const p = pos(0,normal()*.39*w, -4+normal()*5)
    const id = r < 128 ? 'pearl' : blue ? 'gas' : 'lilac'
    cloud(p,t,w*between(3.3,5),w*between(1.6,3.3),.8*w,id,between(.058,.162)*brightness)
  }

  // A loose population traces the arm between dense star-forming regions.
  for (let n = 0; n < (end-start)*17; n++) {
    const r = between(start,end)
    const {pos,w,brightness} = frame(i,r)
    if (uniform() > brightness) continue
    const p = pos(0,normal()*w*between(.55,1.95),normal()*between(5,23))
    const color = uniform() < .18 || r < 121 ? 3 : uniform() < .27 ? 1 : blue ? 0 : 2
    const q = uniform()
    if (q < .006) spark(p,color,4)
    else point(p,color,q < .06 ? 3 : q < .27 ? 2 : q < .69 ? 1 : 0)
  }

  // Nest smaller clouds and luminous associations into broken ridges.
  for (let n = 0; n < (end-start)*.174*sqrt(power); n++) {
    const r = between(start,end)
    const {pos,t,w,brightness} = frame(i,r)
    if (uniform() > brightness/power) continue
    const drift = normal()*w*.52
    const z = normal()*7
    const size = between(.55,1.26)*w
    const gas = r < 130 ? 'pearl' : blue ? 'gas' : 'lilac'
    cloud(pos(0,drift,z),t,3.5*size,1.65*size,.65*size,gas,.32*sqrt(power))
    const count = between(2,6)
    for (let j = 0; j < count; j++) {
      const dx = normal()*.95*size
      const dy = drift + normal()*.46*size
      const dz = z + normal()*3
      const s = size*between(.16,.61)
      const p = pos(dx,dy,dz)
      const id = r < 140 ? 'pearl' : uniform() < .097 ? 'rose' : uniform() < .43 ? 'ice' : gas
      cloud(p,t,2.7*s,1.52*s,.76*s,id,between(.19,.58)*sqrt(power))
      if (uniform() < .22) spark(p, id === 'rose' ? 3 : blue ? 1 : 2, uniform() < .15 ? 5 : 4)
      for (let k = 0; k < 11*sqrt(power); k++) {
        const q = pos(dx+normal()*s,dy+normal()*.51*s,dz+normal()*.33*s)
        const color = uniform() < .22 ? 5 : blue ? 0 : 2
        point(q,color,uniform() < .4 ? 2 : uniform() < .12 ? 3 : 1)
      }
    }
  }

  // Narrow, braided absorption lanes lie on the inner edges of the arms.
  for (let r = start; r < end; r += 4.1) {
    const {pos,t,w,brightness} = frame(i,r)
    const offset = (.76+.23*sin(r/15+2*i)+.12*sin(r/5.6+i))*w
    const z = normal()*4 + 4
    const id = r < 205 ? 'umber' : 'veil'
    cloud(pos(0,offset,z),t,w*3.25,w*1.31,w*.4,id,.37*brightness)
    for (let k = 0; k < 3; k++) {
      const x = between(-9,9)
      const y = offset + normal()*w*.33
      const h = z + normal()*2
      const scale = between(.36,1)*w
      cloud(pos(x,y,h),t,scale*1.8,scale*.52,scale*.175,id,between(.27,.78)*brightness)
      for (let j = 0; j < 5; j++) {
        const p = pos(x+.62*normal()*scale,y+.16*normal()*scale,h+normal())
        grain(p,t,id,brightness)
      }
    }
  }
}

for (const [i,scene] of depth.entries()) {
  if (i === 6) oval('bulge',207,147,-17,.5)
  if (i === 7) oval('nucleus',132,94)
  paint(scene)
}
oval('heart',47,33)
emit('</g>')

// A few nearby field stars carry restrained diffraction spikes.
for (const [x,y,r] of [
  [320,351,1.2],[442,783,1.65],[503,472,1.3],[709,245,1.4],
  [920,770,1.25],[1052,369,1.65],[1217,229,1.45],[1258,670,1.3]
]) {
  const id = x === 442 || x === 1217 ? 'pearl' : 'ice'
  emit(`<g transform="translate(${x} ${y}) rotate(12) scale(${r})">`)
  emit(`<circle r="16" fill="url(#dq-${id})" opacity=".47"/>`)
  emit('<path d="M0 -10 .54 -.54 8 0 .54 .54 0 10 -.54 .54 -8 0 -.54 -.54Z" fill="#e1efff" opacity=".7"/>')
  emit('<circle r="1" fill="#fffef6"/></g>')
}
field('edge')
field('margin')
emit('</svg>')
process.stdout.write(svg.join('\n') + '\n')
