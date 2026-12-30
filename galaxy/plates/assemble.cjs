'use strict'
/* The build uses SVG as chart source. The vault loads static art on demand. */
const fs = require('node:fs')
const path = require('node:path')
const {mark} = require('./constellations.cjs')
const get = name => fs.readFileSync(path.join(__dirname, name), 'utf8')
const palette = JSON.parse(get('palette.json'))
const wrapper = (w, h, body) =>
  `<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}">${body}</svg>`
const lettering = get('lettering.svg')
const main = lettering.slice(lettering.indexOf('    <g transform="translate(109'), lettering.indexOf('    <g aria-label="RESEARCH ATLAS'))
const legend = lettering.slice(lettering.indexOf('    <g aria-label="RESEARCH ATLAS'), lettering.lastIndexOf('  </g>'))
const title = main.slice(main.indexOf('    <g transform="translate(171'))
const compass = main.slice(0, main.indexOf('    <g transform="translate(171'))
const horizon = get('horizon.svg')
const fields = palette.map((x, i) => mark(i,0,0,64,x.bright))
const cover = horizon.replace('</svg>', `
  <g transform="translate(-6 16) scale(.78)">${compass}</g>
  <g transform="translate(-690 17) scale(.719)">${legend}</g>
  <g transform="translate(-181 56) scale(1.42)">${title}</g>
  <g stroke="#7e9bb6" opacity=".7">
    <path d="M62 266H791" opacity=".65"/><path d="M65 262v8M789 262v8"/>
    <path d="M60 314H97"/>
  </g>
  <text x="121" y="323" fill="#c8dce9" font-family="Helvetica Neue, Arial, sans-serif" font-size="28" font-weight="430" letter-spacing="1.3">First runs, fast paths and their limits</text>
  </svg>`)
const images = {cover, main, legend, fields, compass}
for (let i=0;i<8;i++) {
  const c = palette[i].bright
  const rings = '<circle cx="47" cy="47" r="45" fill="#0b1528" stroke="'+c+'" stroke-opacity=".42"/>' +
    '<circle cx="47" cy="47" r="37" fill="none" stroke="'+c+'" opacity=".38" stroke-dasharray="1 5"/>'
  images['emblem'+i] = wrapper(94,94,rings + mark(i,47,47,55,c))
}
process.stdout.write(JSON.stringify(images))
