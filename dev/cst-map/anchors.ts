/**
 * Sutta starts for dev/cst-map/map.ts from the unit table of J. Contreras's tipitaka-collation-engine
 * (github.com/jorgecaa/tipitaka-collation-engine, data/units/tipitaka.json, GPL-3.0): each row gives the CST (VRI) file and
 * paragraph number a sutta starts at and the BJT file and printed page it is on.
 *
 *   npx tsx dev/cst-map/anchors.ts <path to data/units/tipitaka.json>
 *
 * The table is not taken on trust (a tenth of its BJT pages are of a neighbouring, similar sutta). A row becomes an anchor
 * only when the texts agree:
 *   - the first WORDS words of the CST unit and of the lk text from an entry of that page are at least MIN alike
 *     (consonant skeletons, as the editions spell differently);
 *   - the unit's first words are there (one of its first START words: the anchor is the entry holding it);
 *   - no other place of the pages around it fits as well (repeated suttas: the table's page may be the twin's);
 *   - a paragraph number that occurs several times in the CST book is the one whose text fits clearly best;
 *   - the anchors of a file are in the same order in both editions (the longest such chain is kept).
 * Output dev/cst-map/anchors.tsv (committed: map.ts does not need the table): file, page, entry, book, idx, unit, score.
 */
import fs from 'node:fs'
import path from 'node:path'
import Database from 'better-sqlite3'
import { CST_DB, loadCst, tokenize, myers } from '../cst/align'

const TEXT_DIR = 'public/static/text', OUT = 'dev/cst-map/anchors.tsv'
const WORDS = 150, MIN = 0.6, MARGIN = 0.05, AROUND = 3, START = 8
const HEAD_REND = new Set(['subhead', 'title', 'chapter', 'book', 'nikaya', 'subsubhead'])

interface Unit { id: string; cst?: { file?: string; paragraph?: string | number }; bjt?: { file?: string; page?: number } }
interface LkDoc { pages: { pageNum: number; pali: { entries: { type: string; text: string }[] } }[] }

/** a word as its consonants, nasals and ḷ/l folded: the same word in both editions' spellings */
const SIGNS = /[ංඃ්-ෟෲෳඅ-ඖ‌‍]/g
const skeleton = (w: string) => w.replace(SIGNS, '').replace(/[ඞඤ]/g, '').replace(/ණ/g, 'න').replace(/ළ/g, 'ල')
const ids = new Map<string, number>()
const wordIds = (text: string): number[] => {
  const out: number[] = []
  for (const t of tokenize(text.replace(/\{[^}]*\}/g, ' '))) {
    const s = skeleton(t.w)
    if (!s) continue
    let n = ids.get(s)
    if (n === undefined) ids.set(s, n = ids.size)
    out.push(n)
  }
  return out
}
function similarity(a: number[], b: number[]): number {
  const n = Math.min(a.length, b.length)
  if (!n) return 0
  const ops = myers(a.slice(0, n), b.slice(0, n), 2 * n)
  return ops ? ops.filter(o => o.op === 'eq').length / n : 0
}

function main() {
  const table = process.argv[2]
  if (!table || !fs.existsSync(table)) throw new Error('usage: npx tsx dev/cst-map/anchors.ts <tipitaka-collation-engine>/data/units/tipitaka.json')
  const units = JSON.parse(fs.readFileSync(table, 'utf-8')) as Unit[]
  const cst = loadCst(['mula'])
  const db = new Database(CST_DB, { readonly: true })
  // VRI file (s0510m2) -> book (s0510m1.mul holds both Apadāna files); book -> paragraph number -> paragraphs
  const bookOfFile = new Map<string, string>()
  for (const b of db.prepare(`SELECT name, files FROM book WHERE coll = 'mula'`).all() as { name: string; files: string }[]) {
    for (const f of b.files.split(' ')) bookOfFile.set(f.replace(/\.(mul|nrf)\.xml$/, ''), b.name)
  }
  const byNum = new Map<string, number[]>() // "book num" -> idx
  for (const p of db.prepare(`SELECT b.name, p.idx, p.num FROM para p JOIN book b ON b.id = p.book_id WHERE b.coll = 'mula' AND p.num != '' ORDER BY p.book_id, p.idx`).all() as
    { name: string; idx: number; num: string }[]) {
    const k = `${p.name} ${p.num}`, l = byNum.get(k)
    if (l) l.push(p.idx); else byNum.set(k, [p.idx])
  }
  db.close()
  const paraAt = new Map<string, number>() // "book#idx" -> index in cst.paras
  cst.paras.forEach((p, i) => paraAt.set(`${p.bookName}#${p.idx}`, i))
  const paraWords = new Map<number, number[]>()
  /** the words of the CST text from a paragraph on (headings left out), up to `end` (a paragraph index, exclusive) */
  const cstWords = (from: number, end: number): number[] => {
    const out: number[] = []
    for (let i = from; i < end && i < cst.paras.length && out.length < WORDS && cst.paras[i].book === cst.paras[from].book; i++) {
      if (HEAD_REND.has(cst.paras[i].rend)) continue
      let w = paraWords.get(i)
      if (!w) paraWords.set(i, w = wordIds(cst.paras[i].text))
      out.push(...w)
    }
    return out.slice(0, WORDS)
  }
  const docs = new Map<string, { doc: LkDoc; words: number[][][] } | null>()
  const lk = (file: string) => {
    if (!docs.has(file)) {
      const p = path.join(TEXT_DIR, file + '.json')
      const doc = fs.existsSync(p) ? JSON.parse(fs.readFileSync(p, 'utf-8')) as LkDoc : null
      docs.set(file, doc && { doc, words: doc.pages.map(pg => pg.pali.entries.map(e => (e.type === 'heading' ? [] : wordIds(e.text)))) })
    }
    return docs.get(file)!
  }
  /** n words of the lk text from an entry on */
  const lkWords = (d: { words: number[][][] }, page: number, entry: number, n: number): number[] => {
    const out: number[] = []
    for (let p = page, e = entry; p < d.words.length && out.length < n; p++, e = 0) {
      for (; e < d.words[p].length && out.length < n; e++) out.push(...d.words[p][e])
    }
    return out.slice(0, n)
  }
  /** how alike the CST words and the lk text from an entry are; 0 when it cannot reach `floor` (cheap bound: shared words) */
  const scoreAt = (d: { words: number[][][] }, page: number, entry: number, cw: number[], cwSet: Set<number>, floor: number): number => {
    const lw = lkWords(d, page, entry, cw.length), n = Math.min(cw.length, lw.length)
    if (!n) return 0
    let shared = 0
    for (let i = 0; i < n; i++) if (cwSet.has(lw[i])) shared++
    return shared / n < floor ? 0 : similarity(cw, lw)
  }
  /** the running word number of each entry of a file (how far apart two entries are) */
  const offsets = new Map<object, number[][]>()
  const offsetOf = (d: { words: number[][][] }) => {
    let o = offsets.get(d)
    if (!o) { let n = 0; offsets.set(d, o = d.words.map(pg => pg.map(w => { const at = n; n += w.length; return at }))) }
    return o
  }

  // the rows with both places; the CST unit ends where the next row of the book starts
  const rows = units.flatMap(u => {
    const book = bookOfFile.get(u.cst?.file ?? ''), page = u.bjt?.page, file = u.bjt?.file
    const num = /^(\d+)(-\d+)?$/.exec(String(u.cst?.paragraph ?? ''))?.[1] // "12", "12-15": the first; "12.1" (the engine's own sub-passages): none
    return book && num && file && page !== undefined ? [{ id: u.id, file, page, book, cands: byNum.get(`${book} ${num}`) ?? [] }] : []
  })
  const stat = { rows: rows.length, 'no paragraph': 0, 'no page': 0, weak: 0, 'better nearby': 0, 'ambiguous number': 0, 'start differs': 0, 'out of order': 0, anchors: 0 }
  type Anchor = { file: string; page: number; entry: number; book: string; idx: number; unit: string; score: number; g: number }
  const found: Anchor[] = []
  rows.forEach((r, k) => {
    const d = lk(r.file)
    const pi = d ? d.doc.pages.findIndex(p => p.pageNum === r.page) : -1
    if (!r.cands.length) { stat['no paragraph']++; return }
    if (!d || pi < 0) { stat['no page']++; return }
    const next = rows[k + 1]
    const off = offsetOf(d)
    const scored = r.cands.map(idx => {
      const from = paraAt.get(`${r.book}#${idx}`)!
      const nextIdx = next && next.book === r.book ? next.cands.find(c => c > idx) : undefined
      const cw = cstWords(from, nextIdx !== undefined ? paraAt.get(`${r.book}#${nextIdx}`)! : from + 40), cwSet = new Set(cw)
      let score = 0, entry = -1
      d.words[pi].forEach((w, e) => {
        const s = w.length ? scoreAt(d, pi, e, cw, cwSet, Math.max(MIN, score)) : 0
        if (s > score) { score = s; entry = e }
      })
      return { idx, from, cw, cwSet, score, entry }
    }).sort((a, b) => b.score - a.score)
    const best = scored[0]
    if (best.score < MIN || best.cw.length < 8) { stat.weak++; return }
    if (scored[1] && scored[1].score > best.score - 2 * MARGIN) { stat['ambiguous number']++; return }
    // a twin: another place around (not the same place a few words off) that fits as well
    const at = off[pi][best.entry], apart = Math.max(4, best.cw.length / 4)
    for (let p = Math.max(0, pi - AROUND); p <= Math.min(d.words.length - 1, pi + AROUND); p++) {
      for (let e = 0; e < d.words[p].length; e++) {
        if (!d.words[p][e].length || Math.abs(off[p][e] - at) < apart) continue
        if (scoreAt(d, p, e, best.cw, best.cwSet, best.score - MARGIN) > best.score - MARGIN) { stat['better nearby']++; return }
      }
    }
    // the entry the unit's first words are in (the best fit may start an entry or two early: a vagga's end line)
    const lw = lkWords(d, pi, best.entry, best.cw.length), n = Math.min(lw.length, best.cw.length)
    const first = myers(best.cw.slice(0, n), lw.slice(0, n), 2 * n)?.find((o, i, ops) => o.op === 'eq' && ops[i + 1]?.op === 'eq') // (two words in a row)
    if (!first || first.a >= START) { stat['start differs']++; return }
    let sp = pi, se = best.entry
    for (let left = first.b; ;) {
      const len = d.words[sp][se].length
      if (left < len) break
      left -= len
      if (++se >= d.words[sp].length) { sp++; se = 0 }
    }
    found.push({ file: r.file, page: sp, entry: se, book: r.book, idx: best.idx, unit: r.id, score: Math.round(best.score * 100) / 100, g: best.from })
  })
  // per file: the longest chain in the same order in both editions
  const out: Anchor[] = []
  const byFile = new Map<string, Anchor[]>()
  for (const a of found) { const l = byFile.get(a.file); if (l) l.push(a); else byFile.set(a.file, [a]) }
  for (const list of byFile.values()) {
    list.sort((a, b) => a.page - b.page || a.entry - b.entry || a.g - b.g)
    const len = list.map(() => 1), prev = list.map(() => -1)
    let end = 0
    list.forEach((a, i) => {
      for (let j = 0; j < i; j++) {
        const b = list[j]
        if (b.g < a.g && (b.page < a.page || b.entry < a.entry) && len[j] + 1 > len[i]) { len[i] = len[j] + 1; prev[i] = j }
      }
      if (len[i] > len[end]) end = i
    })
    const keep: Anchor[] = []
    for (let i = end; i >= 0; i = prev[i]) keep.push(list[i])
    stat['out of order'] += list.length - keep.length
    out.push(...keep.reverse())
  }
  stat.anchors = out.length
  out.sort((a, b) => a.file.localeCompare(b.file) || a.page - b.page || a.entry - b.entry)
  fs.writeFileSync(OUT, ['file\tpage\tentry\tbook\tidx\tunit\tscore', ...out.map(a => [a.file, a.page, a.entry, a.book, a.idx, a.unit, a.score].join('\t'))].join('\n') + '\n')
  console.log(Object.entries(stat).map(([k, v]) => `${k}: ${v}`).join(', '))
}
main()
