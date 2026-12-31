// SPDX-License-Identifier: GPL-3.0-or-later
(() => {
  'use strict'
  const el = id => document.getElementById(id)
  const entries = {
    A: ['Procedural stone', 'Start with the quiet shaft. The fine mottling comes from the original node graph.'],
    B: ['Scanned granite', 'Look below the roof for dense mineral flecks. Compare with E to see how little was repainted.'],
    C: ['Photograph', 'Follow the diagonal veins across the pedestal. Estimated scale and relief affect how large they read.'],
    D: ['Generated colour', 'Inspect the pale speckle under both lights. The PBR response was estimated after local synthesis.'],
    E: ['Scan with a local repair', 'A mask limits the generated tint to 7.98% of the tile. The scan supplies the surface relief.'],
    F: ['After · v1.7', 'The broad cast recedes. Height, both normal maps and packed AO, roughness and metallic channels are unchanged.']
  }
  const views = [...document.querySelectorAll('[data-view]')]
  const left = el('left'), right = el('right'), wipe = el('wipe')
  let correction = false, view = 'studio', lastView = 'studio'
  function position () {
    const amount = Number(wipe.value)
    el('front').style.clipPath = 'inset(0 ' + (100 - amount) + '% 0 0)'
    el('seam').style.left = amount + '%'
    el('percent').value = amount + '%'
    wipe.setAttribute('aria-valuetext', amount + '% left, ' + (100 - amount) + '% right')
  }
  function update () {
    const ids = correction ? ['C', 'F'] : [left.value, right.value]
    views.forEach(btn => {
      btn.hidden = btn.dataset.view === 'detail' && !correction
      btn.setAttribute('aria-pressed', String(view === btn.dataset.view))
    })
    el('mat').classList.toggle('close', view === 'detail')
    ids.forEach((id, i) => {
      const side = i ? 'R' : 'L'
      const img = el(i ? 'back' : 'front')
      const title = correction && !i ? 'Before · v1.6' : entries[id][0]
      const code = correction ? (i ? 'C+' : 'C') : id
      const source = id + '-' + view + '.png'
      img.src = source
      img.alt = title + ', ' + (view === 'rake' ? 'raking light' : view)
      el('open' + side).href = source
      el('open' + side).textContent = code + ' · Full size ↗'
      el('title' + side).textContent = title
      el('note' + side).textContent = correction && !i
        ? 'Check the warm band above the base. The earlier tile still carries a broad shift in colour.'
        : entries[id][1]
      el('key' + side).textContent = code
      el('chip' + side).textContent = correction ? (i ? 'After' : 'Before') : code
    })
    position()
  }
  function loadStudy (change) {
    correction = change
    view = change ? 'detail' : lastView
    el('pick').hidden = change
    el('edit').hidden = !change
    el('finishes').setAttribute('aria-current', change ? 'false' : 'page')
    el('correction').setAttribute('aria-current', change ? 'page' : 'false')
    wipe.value = 50
    update()
  }
  function route () {
    if (['#method', '#sources'].includes(location.hash)) return
    loadStudy(location.hash === '#correction')
  }
  left.onchange = right.onchange = event => {
    if (left.value === right.value) {
      const other = event.target === left ? right : left
      other.selectedIndex = (event.target.selectedIndex + 1) % other.options.length
    }
    update()
  }
  views.forEach(btn => {
    btn.onclick = () => {
      view = btn.dataset.view
      if (!correction) lastView = view
      update()
    }
  })
  el('swap').onclick = () => {
    const tmp = right.value
    right.value = left.value
    left.value = tmp
    wipe.value = 100 - Number(wipe.value)
    update()
  }
  el('reset').onclick = () => {
    if (!correction) {
      left.value = 'A'
      right.value = 'B'
      lastView = 'studio'
    }
    loadStudy(correction)
  }
  wipe.oninput = position
  window.addEventListener('hashchange', route)
  route()
})()

