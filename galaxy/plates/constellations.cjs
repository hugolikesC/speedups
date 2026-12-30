'use strict'

// Local units are pixels at 64 px. Each pair holds the engraved lines and
// the solid points of one region, in the builder's regions.json order.
const path = d => `<path d="${d}"/>`
const circle = (cx, cy, r) => `<circle cx="${cx}" cy="${cy}" r="${r}"/>`
const spark = (x, y, w, h) =>
  `<path transform="translate(${x} ${y})" d="M0 ${-h}Q1.5 -1.5 ${w} 0Q1.5 1.5 0 ${h}Q-1.5 1.5 ${-w} 0Q-1.5 -1.5 0 ${-h}Z"/>`

const figures = [
  // First runs — the morning star over a rising sun
  [
    path('M-27 10H27M-17 10A17 17 0 0 1 17 10M-14 17H14M-6 23H6M-18 -16L-14 -11M18 -16L14 -11'),
    spark(0, -19, 9, 8) + circle(-23, -3, 2.6) + circle(23, -3, 2.6)
  ],
  // Accelerator — a close flyby and a departing star
  [
    path('M-10 -20C-36 -7 -26 24 -7 24C10 24 14 8 18 -4M8 24Q18 18 22 7') + circle(-6, 3, 10),
    circle(-6, 3, 3) + circle(-3, -23, 2.8) + spark(20, -17, 9, 10)
  ],
  // Reuse and edits — the returning crescent
  [
    path('M-22.6 -4A23 23 0 0 1 19.9 -11.5M22.6 4A23 23 0 0 1 -19.9 11.5M4 -13A13.6 13.6 0 1 0 4 13Q-11 0 4 -13Z') +
      circle(-23, 0, 4) + circle(23, 0, 4),
    spark(9, -1, 6, 7)
  ],
  // Experiments — a beam resolves into three rays at a prism
  [
    path('M-3 -23L-18 18H12ZM-20 0H-11.41M5.41 0L23 -12M5.41 0H26M5.41 0L23 12') + circle(-24, 0, 4),
    circle(23, -12, 2.9) + circle(26, 0, 2.9) + circle(23, 12, 2.9) + spark(-3, 3, 5, 8)
  ],
  // 99 ideas — a nova and the outer points of its corona
  [
    path('M0 -27L6 -7L23 0L6 7L0 27L-6 7L-23 0L-6 -7ZM-11 -11L-15 -15M11 -11L15 -15M11 11L15 15M-11 11L-15 15'),
    circle(0, 0, 3) + circle(-20, -20, 2.4) + circle(20, -20, 2.4) + circle(-20, 20, 2.4) + circle(20, 20, 2.4)
  ],
  // Teams — three observatories on a shared orbit
  [
    path('M5.46 -21.33A22.5 22.5 0 0 1 21.63 6.69M16.17 16.14A22.5 22.5 0 0 1 -16.17 16.14M-21.63 6.69A22.5 22.5 0 0 1 -5.46 -21.33M0 -16.5V-11M-14.72 9L-9.96 6.25M14.72 9L9.96 6.25') +
      circle(0, -22, 5.5) + circle(-19.49, 11.75, 5.5) + circle(19.49, 11.75, 5.5),
    spark(0, 0.5, 8, 8)
  ],
  // Evidence — a planetary transit measured through a reticle
  [
    circle(0, 0, 21.5) + path('M0 -28V-15.5M0 15.5V28M-28 0H-15.5M15.5 0H28M-13 8.5L-7.5 5M7.5 -5L13 -8.5') + circle(0, 0, 9),
    circle(0, 0, 3)
  ],
  // Next tests — a compass needle pointing to the next guide star
  [
    path('M-20 20L-6 -6L12 -12L6 6ZM-6 -6L6 6M-23 6A24 24 0 0 1 6 -23M23 -6A24 24 0 0 1 -6 23M-20 -20L-14 -14M20 20L14 14'),
    path('M-6 -6L12 -12L6 6Z') + spark(20, -20, 8, 9)
  ]
]

// Keep paint values local and literal, even when a palette is supplied at runtime.
const paint = /^(?:#(?:[a-f\d]{3,4}|[a-f\d]{6}|[a-f\d]{8})|[a-z]+|(?:rgb|hsl)a?\([\d.,%+ /-]+\))$/i

function mark(index, x, y, size, color) {
  if (!Number.isInteger(index) || index < 0 || index >= figures.length) {
    throw new RangeError('Expected a region index from 0 to 7')
  }
  if (![x, y, size].every(Number.isFinite) || size <= 0 || size / 64 === 0) {
    throw new RangeError('Expected finite coordinates and a positive size')
  }
  if (typeof color !== 'string' || !paint.test(color)) {
    throw new TypeError('Expected a literal SVG color')
  }
  const [lines, points] = figures[index]
  return `<g transform="translate(${x} ${y}) scale(${size / 64})" stroke-linejoin="round" stroke-linecap="round"><g stroke="${color}" stroke-width="2.75" fill="none">${lines}</g><g fill="${color}" stroke="none">${points}</g></g>`
}

module.exports = {mark}
