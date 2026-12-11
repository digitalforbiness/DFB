import { useEffect, useLayoutEffect, useRef, useState } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import pages from '../content/new-pages/pages.json'
import { setupForms } from '../lib/dfbForms'
import '../content/new-pages/new-pages.css'
import '../content/new-pages/forms.css'

/*
 * Nouvelles pages (portfolio, Power Platform, création de sites, blog) :
 * leur contenu HTML est importé tel quel par scripts/import_new_pages.py et
 * affiché ici entre le menu et le pied de page du site React.
 */

const sources = import.meta.glob('../content/new-pages/*.html', { query: '?raw', import: 'default' })

function setMeta(selector, attr, create) {
  let el = document.head.querySelector(selector)
  if (!el) {
    el = document.createElement(create.tag)
    Object.entries(create.attrs).forEach(([k, v]) => el.setAttribute(k, v))
    document.head.appendChild(el)
    el.dataset.dfbNewPage = '1'
  }
  const previous = el.getAttribute(attr)
  return {
    set: (value) => el.setAttribute(attr, value),
    restore: () => {
      if (el.dataset.dfbNewPage) el.remove()
      else if (previous !== null) el.setAttribute(attr, previous)
    },
  }
}

function usePageMeta(meta) {
  useEffect(() => {
    const previousTitle = document.title
    document.title = meta.title
    const tags = [
      [setMeta('meta[name="description"]', 'content', { tag: 'meta', attrs: { name: 'description' } }), meta.description],
      [setMeta('link[rel="canonical"]', 'href', { tag: 'link', attrs: { rel: 'canonical' } }), meta.canonical],
      [setMeta('meta[property="og:title"]', 'content', { tag: 'meta', attrs: { property: 'og:title' } }), meta.title],
      [setMeta('meta[property="og:description"]', 'content', { tag: 'meta', attrs: { property: 'og:description' } }), meta.description],
      [setMeta('meta[property="og:url"]', 'content', { tag: 'meta', attrs: { property: 'og:url' } }), meta.canonical],
      [setMeta('meta[property="og:type"]', 'content', { tag: 'meta', attrs: { property: 'og:type' } }), meta.ogType],
    ]
    if (meta.ogImage) {
      tags.push([setMeta('meta[property="og:image"]', 'content', { tag: 'meta', attrs: { property: 'og:image' } }), meta.ogImage])
    }
    tags.forEach(([tag, value]) => tag.set(value))
    const scripts = meta.jsonld.map((json) => {
      const s = document.createElement('script')
      s.type = 'application/ld+json'
      s.textContent = json
      document.head.appendChild(s)
      return s
    })
    return () => {
      document.title = previousTitle
      tags.forEach(([tag]) => tag.restore())
      scripts.forEach((s) => s.remove())
    }
  }, [meta])
}

// Filtre du portfolio (boutons [data-filter], cartes [data-categories], ?filtre=…).
function applyPortfolioFilter(root, value) {
  const filters = [...root.querySelectorAll('[data-filter]')]
  const cards = [...root.querySelectorAll('[data-categories]')]
  if (!filters.length) return
  const known = filters.some((x) => x.dataset.filter === value)
  const active = known ? value : 'tous'
  let count = 0
  cards.forEach((c) => {
    const show = active === 'tous' || c.dataset.categories.split(' ').includes(active)
    c.hidden = !show
    if (show) count++
  })
  filters.forEach((x) => x.setAttribute('aria-pressed', String(x.dataset.filter === active)))
  const grid = root.querySelector('.pf-grid')
  if (grid) grid.dataset.filtered = String(active !== 'tous')
  const label = root.querySelector('#pf-results')
  if (label) {
    label.textContent = `${count} projet${count > 1 ? 's' : ''}${active === 'tous' ? ' dans la sélection' : ' dans cette sélection'}`
  }
}

export default function NewPage({ slug }) {
  const meta = pages[slug]
  const [markup, setMarkup] = useState(null)
  const ref = useRef(null)
  const navigate = useNavigate()
  const location = useLocation()

  usePageMeta(meta)

  useEffect(() => {
    let alive = true
    sources[`../content/new-pages/${slug}.html`]().then((html) => alive && setMarkup(html))
    return () => {
      alive = false
    }
  }, [slug])

  // Comportements de la page, une fois le contenu en place.
  useLayoutEffect(() => {
    const root = ref.current
    if (!markup || !root) return undefined

    setupForms(root)

    const onFilterClick = (event) => {
      const btn = event.target.closest('[data-filter]')
      if (btn && root.contains(btn)) applyPortfolioFilter(root, btn.dataset.filter)
    }
    root.addEventListener('click', onFilterClick)

    // Création de sites : projet de référence (?reference=…) et type de projet.
    const message = root.querySelector('#web-message')
    const reference = new URLSearchParams(window.location.search).get('reference')
    if (message && reference && !message.value) {
      message.value = `Bonjour, le projet ${reference.slice(0, 120)} a retenu mon attention. Je souhaite échanger sur un projet dans cet esprit : `
    }
    const onProjectClick = (event) => {
      const link = event.target.closest('[data-project]')
      const type = root.querySelector('#web-type')
      if (link && type) type.value = link.dataset.project
    }
    root.addEventListener('click', onProjectClick)

    return () => {
      root.removeEventListener('click', onFilterClick)
      root.removeEventListener('click', onProjectClick)
    }
  }, [markup])

  // ?filtre=… : appliqué à l'arrivée et à chaque changement d'URL.
  useEffect(() => {
    if (!markup || !ref.current) return
    applyPortfolioFilter(ref.current, new URLSearchParams(location.search).get('filtre') || 'tous')
  }, [markup, location.search])

  // Ancre (#section) : défilement une fois le contenu affiché.
  useEffect(() => {
    if (!markup || !location.hash) return
    const target = document.getElementById(decodeURIComponent(location.hash.slice(1)))
    if (target) requestAnimationFrame(() => target.scrollIntoView({ behavior: 'smooth', block: 'start' }))
  }, [markup, location.hash])

  // Liens internes : navigation React (pas de rechargement de page).
  const onClick = (event) => {
    if (event.defaultPrevented || event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return
    const a = event.target.closest('a[href]')
    if (!a || a.target === '_blank' || a.hasAttribute('download')) return
    const href = a.getAttribute('href')
    if (!href.startsWith('/') || href.startsWith('//') || href.startsWith('/images/')) return
    event.preventDefault()
    const url = new URL(href, window.location.origin)
    if (url.pathname === location.pathname && url.hash && !url.search) {
      window.history.pushState(null, '', href)
      document.getElementById(decodeURIComponent(url.hash.slice(1)))?.scrollIntoView({ behavior: 'smooth', block: 'start' })
      return
    }
    navigate(url.pathname + url.search + url.hash)
  }

  if (markup === null) return <div className="min-h-screen bg-deep-navy" aria-busy="true" />

  return (
    // eslint-disable-next-line jsx-a11y/click-events-have-key-events, jsx-a11y/no-static-element-interactions
    <div ref={ref} className="dfb-np" onClick={onClick} dangerouslySetInnerHTML={{ __html: markup }} />
  )
}
