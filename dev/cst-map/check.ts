/**
 * Checks the word pairs of the map (dev/cst-map/<file>.json) against the critical apparatus of J. Contreras's Collated
 * Tipiṭaka (github.com/jorgecaa/collated-tipitaka, public/apparatus + public/text; made by his
 * tipitaka-collation-engine, CC BY-SA 4.0): a note hangs on a word of the CST text and says what the Buddha Jayanti
 * edition (Cᵉ) reads there, or that it reads as CST does. The map says the same in its own way: a CST word inside a run is
 * the same word in lk, the lk words between two runs are lk's reading of the CST words between them.
 *
 *   npx tsx dev/cst-map/check.ts <collated-tipitaka> [--map-dir dev/cst-map] [--list file]
 *
 * Per note that speaks of Cᵉ:
 *   Cᵉ differs / omits:  agree      the map has a gap there and lk's words in it are the note's reading (by consonants)
 *                        other      the map has a gap there with other words: its pairing, or the two BJT texts, differ
 *                        equal      the map pairs the word as equal: lk does not read as the note says (our text was
 *                                   corrected since, or the note's page was another)
 *   Cᵉ as CST:           agree      the map pairs the word as equal
 *                        spelling   a gap, lk's word differs in vowels or nasals only (the collation evens these out)
 *                        DIFFERS    a gap with other words: the map calls a difference where the collation sees none.
 *                                   These are the wrong word pairs (or the collation's misses, about 15%)
 *   unmapped: the paragraph, or the place in it, is not mapped.
 * --list writes the "other" and "DIFFERS" cases to a tsv (file, entry, lk word, lk words, CST paragraph, lemma, note).
 */
import fs from 'node:fs'
import path from 'node:path'
import { convert } from '@pnfo/pali-converter'
import { loadCst, tokenize } from '../cst/align'
import { tokenize as tokenizeV1 } from '../../shared/tokenize'

const args = process.argv.slice(2)
const opt = (n: string, d: string) => { const i = args.indexOf(n); return i >= 0 ? args[i + 1] : d }
const READER = args[0], MAP_DIR = opt('--map-dir', 'dev/cst-map'), LIST = opt('--list', ''), TEXT_DIR = 'public/static/text'

const SIGNS = /[ංඃ්-ෟෲෳඅ-ඖ‌‍]/g
/** a word as its consonants, nasals and ḷ/l folded (as dev/cst-map/anchors.ts) */
const skeleton = (w: string) => w.replace(SIGNS, '').replace(/[ඞඤ]/g, '').replace(/ණ/g, 'න').replace(/ළ/g, 'ල')
const skel = (text: string) => tokenize(text).map(t => skeleton(t.w)).filter(Boolean)
const romanSkel = (roman: string) => skel(convert(roman.toLowerCase(), 'sinh', 'latn') as string)

type Note = [number, number, number | null, string, string, [string, string, string, number?, string?][], string[], Record<string, string>, { concord?: string[] }?]
interface Run { cstW: number; len: number; file: string; key: string; lkW: number; para: string }

function main() {
  if (!READER || !fs.existsSync(path.join(READER, 'public/apparatus'))) throw new Error('usage: npx tsx dev/cst-map/check.ts <collated-tipitaka> [--map-dir dir] [--list file]')
  const cst = loadCst(['mula'])
  // CST paragraphs: their words outside the variant notes {…} (the reader counts those), by their skeletons
  const paraToks = new Map<number, { w: string; note: boolean }[]>()
  cst.toks.forEach(t => {
    let l = paraToks.get(t.para)
    if (!l) paraToks.set(t.para, l = [])
    const text = cst.paras[t.para].text
    l.push({ w: t.w, note: text.lastIndexOf('{', t.s) > text.lastIndexOf('}', t.s) })
  })
  const bySkel = new Map<string, number[]>()
  for (const [p, l] of paraToks) {
    const k = l.filter(t => !t.note).map(t => skeleton(t.w)).join(' ')
    const e = bySkel.get(k)
    if (e) e.push(p); else bySkel.set(k, [p])
  }
  // the map: CST paragraph -> runs; entry -> runs in lk order
  const byPara = new Map<string, Run[]>(), byEntry = new Map<string, Run[]>()
  const maps = new Map<string, Record<string, [string, number, string, string?]>>()
  for (const n of fs.readdirSync(MAP_DIR).filter(n => n.endsWith('.json') && !n.startsWith('atta-'))) {
    const file = n.slice(0, -5), entries = (JSON.parse(fs.readFileSync(path.join(MAP_DIR, n), 'utf-8')) as { entries: Record<string, [string, number, string, string?]> }).entries
    maps.set(file, entries)
    for (const [key, rec] of Object.entries(entries)) {
      const runs = (rec[3] ? rec[3].split(';') : []).map(r => { const [lkW, para, cstW, len] = r.split(' '); return { cstW: +cstW, len: +len, file, key, lkW: +lkW, para } })
      byEntry.set(`${file} ${key}`, runs)
      for (const r of runs) { const l = byPara.get(r.para); if (l) l.push(r); else byPara.set(r.para, [r]) }
    }
  }
  for (const l of byPara.values()) l.sort((a, b) => a.cstW - b.cstW)
  const docs = new Map<string, { pages: { pali: { entries: { text: string }[] } }[] }>()
  const lkWords = (file: string, key: string): string[] => {
    if (!docs.has(file)) docs.set(file, JSON.parse(fs.readFileSync(path.join(TEXT_DIR, file + '.json'), 'utf-8')))
    const [p, e] = key.split(':').map(Number)
    return tokenizeV1(docs.get(file)!.pages[p].pali.entries[e].text).map(t => t.t)
  }

  const stat = new Map<string, Map<string, number>>() // nikāya -> outcome -> n
  const count = (file: string, what: string) => {
    for (const g of [file.split('-')[0], 'all']) { let m = stat.get(g); if (!m) stat.set(g, m = new Map()); m.set(what, (m.get(what) ?? 0) + 1) }
  }
  const list: string[] = ['file\tentry\tword\tlk\tcst\tlemma\tnote\tcase']
  let lines = 0, located = 0, notes = 0, misplaced = 0, shifted = 0
  for (const name of fs.readdirSync(path.join(READER, 'public/apparatus')).filter(n => n.endsWith('.json')).sort()) {
    const app = JSON.parse(fs.readFileSync(path.join(READER, 'public/apparatus', name), 'utf-8')) as Record<string, Note[]>
    const text = fs.readFileSync(path.join(READER, 'public/text', name.replace('.json', '.txt')), 'utf-8').split('\n')
    let last = -1
    text.forEach((raw, i) => {
      // the reader's line -> the CST paragraph with the same words (the next one after the line before it)
      const body = raw.replace(/^[a-z0-9]{3}:(\d[\d-]*:)?/, '').replace(/<n>.*?<\/n>/g, ' ').replace(/<[^>]*>/g, ' ')
      const k = skel(body).join(' ')
      const cands = k ? bySkel.get(k) : undefined
      const para = cands && (cands.find(p => p > last) ?? cands[cands.length - 1])
      if (para !== undefined) last = para
      const lineNotes = app[String(i + 1)]
      if (!lineNotes) return
      lines++
      if (para === undefined) return
      located++
      const toks = paraToks.get(para)!, plain = toks.map((t, j) => ({ ...t, j })).filter(t => !t.note) // j: the map's word number
      const pname = `${cst.paras[para].bookName}#${cst.paras[para].idx}`
      const runs = byPara.get(pname) ?? []
      for (const n of lineNotes) {
        const [word, lemmaWords, , label, lemma, readings, , , details] = n
        const ce = readings.find(r => r[0] === 'Ce'), same = details?.concord?.includes('Ce')
        if ((!ce && !same) || !lemma || word >= plain.length || word - lemmaWords + 1 < 0) continue
        notes++
        // the lemma's last word must be the paragraph's word there (else the nearest such word; else the note is left out)
        const lemSk = romanSkel(lemma), lastSk = lemSk[lemSk.length - 1] ?? ''
        const is = (i: number) => i >= lemmaWords - 1 && i < plain.length && skeleton(plain[i].w) === lastSk
        const at = [0, -1, 1, -2, 2, -3, 3].map(d => word + d).find(is)
        if (at === undefined) { misplaced++; continue }
        if (at !== word) shifted++
        const w1 = plain[at].j, w0 = plain[at - lemmaWords + 1].j
        const covered = (w: number) => runs.find(r => r.cstW <= w && w < r.cstW + r.len)
        const open: number[] = []
        for (let w = w0; w <= w1; w++) if (!toks[w].note && !covered(w)) open.push(w)
        const claim = same ? 'as CST' : 'differs'
        if (!open.length) {
          // paired words (the same word, perhaps in another spelling): lk's words of the lemma
          const lk: string[] = [], cw: string[] = []
          for (let w = w0; w <= w1; w++) if (!toks[w].note) { const r = covered(w)!; lk.push(lkWords(r.file, r.key)[r.lkW + w - r.cstW]); cw.push(toks[w].w) }
          const file = covered(w1)!.file
          if (lk.join(' ') === cw.join(' ')) { count(file, `${claim}: ${same ? 'agree' : 'equal'}`); continue }
          const g = lk.map(skeleton).join(''), r = same || ce![2] ? '' : romanSkel(ce![1]).join('')
          count(file, same ? 'as CST: spelling' : r && (g.includes(r) || r.includes(g)) ? 'differs: agree' : 'differs: other')
          continue
        }
        // the gap: the runs of one entry around the open words
        const before = [...runs].reverse().find(r => r.cstW + r.len <= open[0]), after = runs.find(r => r.cstW > open[open.length - 1])
        const side = before ?? after
        if (!side || (before && after && `${before.file} ${before.key}` !== `${after.file} ${after.key}`)) { count(side?.file ?? 'none', 'unmapped'); continue }
        const eruns = byEntry.get(`${side.file} ${side.key}`)!, words = lkWords(side.file, side.key)
        const bi = before ? eruns.indexOf(before) : -1
        const from = before ? before.lkW + before.len : Math.max(0, (after!.lkW) - 4)
        const to = bi + 1 < eruns.length && (!before || after || eruns[bi + 1]) ? (after ?? eruns[bi + 1]).lkW : Math.min(words.length, from + 4)
        const gap = words.slice(from, Math.max(from, to)).filter(w => !/^\d+$/.test(w))
        const g = gap.map(skeleton).join(''), lem = romanSkel(lemma).join(''), cstGap = open.map(w => skeleton(toks[w].w)).join('')
        let res: string
        if (same) res = g === cstGap || (g && (g.includes(lem) || lem.includes(g))) ? 'spelling' : 'DIFFERS'
        else {
          const r = ce![2] ? '' : romanSkel(ce![1]).join('')
          res = (!r && !g) || (r && g && (g.includes(r) || r.includes(g))) ? 'agree' : 'other'
        }
        count(side.file, `${claim}: ${res}`)
        if (LIST && (res === 'DIFFERS' || res === 'other')) list.push([side.file, side.key, from, gap.join(' '), pname, lemma, label, res].join('\t'))
      }
    })
  }
  console.log(`lines with notes: ${lines}, found in CST: ${located}; notes about Cᵉ: ${notes} (lemma not at its word: ${misplaced}, a word or two off: ${shifted})`)
  const cols = ['as CST: agree', 'as CST: spelling', 'as CST: DIFFERS', 'differs: agree', 'differs: other', 'differs: equal', 'unmapped']
  console.log(['', ...cols].join('\t'))
  for (const [g, m] of [...stat].sort()) console.log([g, ...cols.map(c => m.get(c) ?? 0)].join('\t'))
  if (LIST) fs.writeFileSync(LIST, list.join('\n') + '\n')
}
main()
