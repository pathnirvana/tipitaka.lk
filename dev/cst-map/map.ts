/**
 * Maps the entries of tipitaka.lk's texts to the paragraphs of tipitaka.app's CST text (../cst/db/text.db), by words:
 * the mūla (BJT edition) to CST's mūla, the aṭṭhakathā (VRI's text, phase 3 sync) to CST's aṭṭhakathā. The map links
 * tipitaka.lk to the app's data: mūla <-> aṭṭhakathā paragraph links, places and people (settings, mentions).
 *
 *   npx tsx dev/cst-map/map.ts [--file dn-1] [--no-anchors]
 *
 * Each file is cut into chunks of about CHUNK words (at entry boundaries, headings left out: they are lk's own); a chunk
 * is located in CST by word trigrams and aligned word by word (Myers). Words are paired by their fold (foldWord in
 * dev/cst/align.ts: the same word in the two editions' spellings - niggahita, ḷ/l, ṇ/n, vy/by, vowel length); -පෙ- and
 * the words of CST's variant notes {…} are never paired. An entry maps to the CST paragraphs that hold at least
 * MIN_SHARE of its paired words. Output dev/cst-map/<file>.json (format lk-cst/3):
 *   { upstream, entries: { "<page>:<entry>": [ph, conf, "book#idx book#idx", runs, diffs, x?] } }
 * ph: sha1-12 of the entry's Pāḷi text (the record is stale when the text changes), conf: share of the entry's words
 * paired. report.md lists the coverage per file and the entries not mapped.
 * runs (tipitaka.app's glosses are word spans): "lkW book#idx cstW len;..." - the entry's words lkW.. (shared/tokenize
 * word numbers, as the web renders them) are the paragraph's words cstW.. (words of tokenize(vriToLk(text)) in
 * dev/cst/align.ts), len words in a row.
 * diffs: where the editions differ, [first, end, CST's words, kind] - lk's words first..end-1 (shared/tokenize numbers;
 * first = end: CST has words lk lacks at that point) against CST's words there ("" when CST has none). Kinds
 * (classifyDiff): word-division, niggahita, spelling-ḷ/ṇ, spelling-vy/by, lengthening, doubling, spelling, peyyala,
 * small-omission, omission, close-variant, variant, cst-noted-reading (CST's own variant note gives lk's reading).
 * x: 1 = the entry's chunk was not found in its own place (between its anchors) and is linked to the same words
 * elsewhere in CST (CST abbreviates there; the differences then include the parallel's own names and vocatives);
 * 2 = placed by a model or a person (overrides.tsv), no word pairs.
 * Anchors (anchors.tsv, made by anchors.ts from the unit table of the tipitaka-collation-engine: the entry and the CST
 * paragraph a sutta starts at, checked by text): a chunk starts at each anchor and is looked for only between the CST
 * places of the anchors around it, so a sutta is not taken for a similar one elsewhere (the Bhaddekaratta suttas, the
 * repeated suttas of SN and AN). Only text that is not found there is looked for in all of CST, as without anchors.
 * check.ts scores the word pairs against the critical apparatus of the Collated Tipiṭaka.
 */
import fs from 'node:fs'
import path from 'node:path'
import crypto from 'node:crypto'
import { loadCst, tokenize, myers, foldWord, classifyDiff, PEYYALA, type GTok, type VPara } from '../cst/align'
import { tokenize as tokenizeV1 } from '../../shared/tokenize'

const TEXT_DIR = 'public/static/text'
const OUT_DIR = 'dev/cst-map', ANCHORS = 'dev/cst-map/anchors.tsv', OVERRIDES = 'dev/cst-map/overrides.tsv'
const SLACK = 60 // words after the next anchor's place still searched (the entries before a sutta's first paragraph)
const ONLY = (() => { const i = process.argv.indexOf('--file'); return i > 0 ? process.argv[i + 1] : '' })()
const NO_ANCHORS = process.argv.includes('--no-anchors') // (to compare: the map without anchors.tsv)
const CHUNK = 300 // words per located chunk
const MIN_SHARE = 0.2 // of an entry's matched words for a paragraph to be listed
const textHash = (s: string) => crypto.createHash('sha1').update(s).digest('hex').slice(0, 12)

type Cst = ReturnType<typeof loadCst>
interface Entry { page: number; idx: number; type: string; text: string; words: string[]; v1: number[] } // v1: shared/tokenize word number of each word

/**
 * the CST position of a chunk: the offset most word trigrams agree on. Passages repeat (the sīla sections of the
 * Dīgha, peyyāla), so among the offsets nearly as good as the best the one closest to `expected` (where the previous
 * chunk ended) wins
 */
function locate(cst: Cst, words: string[], expected: number, lo = -Infinity, hi = Infinity): { best: number; votes: number } {
  const votes = new Map<number, number>()
  for (let j = 0; j + 2 < words.length; j++) {
    for (const p of cst.tri.get(words[j] + ' ' + words[j + 1] + ' ' + words[j + 2]) ?? []) {
      if (p - j >= lo && p - j <= hi) votes.set(p - j, (votes.get(p - j) ?? 0) + 1) // (between the anchors only)
    }
  }
  // offsets a few words apart are the same place (insertions / omissions inside the chunk)
  const near = new Map<number, number>()
  for (const [o, v] of votes) { const k = Math.round(o / 20); near.set(k, (near.get(k) ?? 0) + v) }
  let max = 0
  for (const v of near.values()) max = Math.max(max, v)
  let best = -1, n = 0, dist = Infinity
  for (const [o, v] of votes) {
    const v20 = near.get(Math.round(o / 20)) ?? 0
    if (v20 < 0.6 * max) continue
    const d = expected >= 0 ? Math.abs(o - expected) : 0
    if (d < dist || (d === dist && v > n)) { best = o; n = v20; dist = d }
  }
  return { best, votes: n }
}

/** the shared/tokenize (v1) word number of each align.ts word (by offset; -1: none) */
function v1Numbers(text: string, toks: { s: number }[]): number[] {
  const v1 = tokenizeV1(text)
  let k = 0
  return toks.map(t => {
    while (k < v1.length && v1[k].e <= t.s) k++
    return k < v1.length && v1[k].s <= t.s ? k : -1
  })
}

function mapFile(file: string, cst: Cst, ids: Map<string, number>, cstIds: Int32Array, paraStart: Int32Array, anchors: Map<string, number>) {
  const doc = JSON.parse(fs.readFileSync(path.join(TEXT_DIR, file + '.json'), 'utf-8')) as { pages: { pali: { entries: { type: string; text: string }[] } }[] }
  const entries: Entry[] = []
  doc.pages.forEach((pg, p) => pg.pali.entries.forEach((e, i) => {
    const toks = tokenize(e.text)
    entries.push({ page: p, idx: i, type: e.type, text: e.text, words: toks.map(t => t.w), v1: v1Numbers(e.text, toks) })
  }))
  // words are paired by their fold (the same word in the two editions' spellings); -පෙ- is never paired: it is not text,
  // and an alignment that holds on to it pulls the words around it apart
  let lone = -1e9
  const id = (w: string) => { if (w === PEYYALA) return lone--; const f = foldWord(w); let n = ids.get(f); if (n === undefined) ids.set(f, n = ids.size); return n }
  type Diff = [number, number, string, string] // lk words [first, end) (v1 numbers; first = end: CST has words lk lacks there), CST's words, kind
  const diffs: Diff[][] = entries.map(() => [])
  const parallel = entries.map(() => false)
  const cstWord = (g: number) => cst.toks[g].w
  /** the readings of the variant note after a CST word (its words up to the text's next word) */
  const noteAfter = (g: number) => { const out: string[] = []; for (let k = g + 1; k < cst.toks.length && cst.toks[k].note && cst.toks[k].para === cst.toks[g].para; k++) out.push(cst.toks[k].w); return out }
  // per entry: CST paragraph -> matched words
  const hits = entries.map(() => new Map<number, number>())
  // per entry: v1 word -> CST global word (matched words)
  const pairs = entries.map(() => new Map<number, number>())
  // chunks of whole entries (an entry longer than CHUNK is its own chunk)
  // a chunk also starts at an anchor (a sutta's start): [entry, the CST word its paragraph starts at]
  const anchorAt = new Map<number, number>()
  entries.forEach((en, ei) => { const g = anchors.get(`${en.page}:${en.idx}`); if (g !== undefined && en.type !== 'heading' && en.words.length) anchorAt.set(ei, g) })
  const anchorList = [...anchorAt].sort((a, b) => a[0] - b[0])
  const chunks: number[][] = []
  let cur: number[] = [], n = 0
  entries.forEach((en, ei) => {
    if (en.type === 'heading' || !en.words.length) return
    if (cur.length && (n + en.words.length > CHUNK || anchorAt.has(ei))) { chunks.push(cur); cur = []; n = 0 }
    cur.push(ei); n += en.words.length
  })
  if (cur.length) chunks.push(cur)
  let located = 0, expected = -1, ai = -1 // ai: the last anchor at or before the chunk
  for (const ch of chunks) {
    const words = ch.flatMap(ei => entries[ei].words), owner = ch.flatMap(ei => entries[ei].words.map(() => ei))
    const wordNo = ch.flatMap(ei => entries[ei].v1)
    while (ai + 1 < anchorList.length && anchorList[ai + 1][0] <= ch[0]) ai++
    const prev = ai >= 0 ? anchorList[ai][1] : undefined, next = ai + 1 < anchorList.length ? anchorList[ai + 1][1] : undefined
    const lo = prev ?? -Infinity, hi = next !== undefined && (prev === undefined || next > prev) ? next + SLACK : Infinity
    const atAnchor = prev !== undefined && anchorAt.has(ch[0])
    if (atAnchor) expected = prev
    else if (expected < lo || expected > hi) expected = prev ?? -1
    // a chunk at an anchor is where the anchor says (a short sutta has too few trigrams to be found). A chunk that is not
    // between its anchors is text CST does not have there (abbreviated, or verses BJT repeats from another jātaka): it
    // goes to the same words elsewhere in CST, as without anchors, and the chunks after it are looked for from where the
    // ones before it ended; when it is nowhere, it follows the chunk before it
    const enough = Math.max(3, 0.05 * words.length), bounded = lo > -Infinity || hi < Infinity
    let { best, votes } = atAnchor ? { best: prev, votes: Infinity } : locate(cst, words, expected, lo, hi)
    let elsewhere = false
    if ((best < 0 || votes < enough) && bounded) {
      const anywhere = locate(cst, words, -1)
      if (anywhere.best >= 0 && anywhere.votes >= enough) { ({ best, votes } = anywhere); elsewhere = true }
      else if (expected >= 0) { best = expected; votes = Infinity }
    }
    if (best < 0 || votes < enough) continue
    located++
    if (!elsewhere) expected = best + words.length
    const from = Math.max(0, best - 60, elsewhere ? 0 : lo), to = Math.min(cst.toks.length, best + Math.ceil(words.length * 1.5) + 120, elsewhere ? Infinity : hi + SLACK)
    const ops = myers(words.map(id), Array.from(cstIds.subarray(from, to)), 4000)
    if (!ops) continue
    if (elsewhere) for (const ei of ch) parallel[ei] = true
    const firstEq = ops.findIndex(o => o.op === 'eq'), lastEq = ops.length - 1 - [...ops].reverse().findIndex(o => o.op === 'eq')
    const push = (ei: number, a: number, b: number, C: number[], A: string[]) => {
      if (a < 0 || b < a) return
      const cw = C.map(cstWord)
      // lk's reading is one CST notes as a variant (sī.: the Sinhalese edition) after its own word
      const noted = A.length && C.length && foldWord(noteAfter(C[C.length - 1]).join('')).includes(foldWord(A.join('')))
      diffs[ei].push([a, b, cw.length > 30 ? cw.slice(0, 30).join(' ') + ' …' : cw.join(' '), noted ? 'cst-noted-reading' : classifyDiff(A, cw)])
    }
    for (let k = 0; k < ops.length; k++) {
      const o = ops[k]
      if (o.op === 'eq') {
        const ei = owner[o.a], m = hits[ei], g = o.b + from, para = cst.toks[g].para
        m.set(para, (m.get(para) ?? 0) + 1)
        const w = wordNo[o.a]
        if (w >= 0 && !pairs[ei].has(w)) pairs[ei].set(w, g)
        if (w >= 0 && words[o.a] !== cstWord(g)) push(ei, w, w + 1, [g], [words[o.a]]) // the same word, spelled differently
        continue
      }
      // a stretch that differs: lk's words (del) against CST's (ins; a note's words are not its text)
      const dels: number[] = [], inss: number[] = []
      let e = k
      for (; e < ops.length && ops[e].op !== 'eq'; e++) { if (ops[e].op === 'del') dels.push(ops[e].a); else if (!cst.toks[ops[e].b + from].note) inss.push(ops[e].b + from) }
      const edge = k < firstEq || e - 1 > lastEq // before the first or after the last pair: the searched CST words around the chunk are not its text
      k = e - 1
      if (edge && (!dels.length || inss.length > dels.length + 2)) continue
      if (!dels.length) {
        if (!inss.length) continue
        // CST has words lk lacks: at the next lk word, or at the end of the entry before it
        const na = ops[e].a, pa = na - 1
        if (pa < 0) continue
        if (owner[pa] !== owner[na]) push(owner[pa], wordNo[pa] + 1, wordNo[pa] + 1, inss, [])
        else push(owner[na], wordNo[na], wordNo[na], inss, [])
        continue
      }
      // lk's words by entry: the first entry's are read against CST's words, the others have none
      let s = 0
      while (s < dels.length) {
        let t = s
        while (t + 1 < dels.length && owner[dels[t + 1]] === owner[dels[s]]) t++
        const nums = dels.slice(s, t + 1).map(a => wordNo[a]).filter(w => w >= 0)
        if (nums.length) push(owner[dels[s]], nums[0], nums[nums.length - 1] + 1, s === 0 ? inss : [], dels.slice(s, t + 1).map(a => words[a]))
        s = t + 1
      }
    }
  }
  // entries -> paragraphs
  const out: Record<string, [string, number, string, string, Diff[], number?]> = {}
  let mapped = 0, words = 0, matchedWords = 0
  const unmapped: string[] = []
  entries.forEach((en, ei) => {
    if (en.type === 'heading' || !en.words.length) return
    words += en.words.length
    const m = hits[ei]
    const total = [...m.values()].reduce((a, b) => a + b, 0)
    matchedWords += total
    const paras = [...m].filter(([, n]) => n >= Math.max(1, MIN_SHARE * total)).map(([p]) => p).sort((a, b) => a - b)
    const conf = total / en.words.length
    if (!paras.length || conf < 0.25) { unmapped.push(`${en.page}:${en.idx}`); return }
    mapped++
    const rec: [string, number, string, string, Diff[], number?] = [textHash(en.text), Math.round(conf * 100) / 100, paras.map(p => `${cst.paras[p].bookName}#${cst.paras[p].idx}`).join(' '), runs(pairs[ei]), diffs[ei]]
    if (parallel[ei]) rec.push(1)
    out[`${en.page}:${en.idx}`] = rec
  })
  /** v1 word -> CST global word pairs as runs "lkW book#idx cstW len" */
  function runs(m: Map<number, number>): string {
    const out: string[] = []
    let r: [number, number, number, number] | null = null // lkW, para, cstW, len
    for (const [w, g] of [...m].sort((a, b) => a[0] - b[0])) {
      const para = cst.toks[g].para, cw = g - paraStart[para]
      if (r && w === r[0] + r[3] && para === r[1] && cw === r[2] + r[3]) { r[3]++; continue }
      if (r) out.push(`${r[0]} ${cst.paras[r[1]].bookName}#${cst.paras[r[1]].idx} ${r[2]} ${r[3]}`)
      r = [w, para, cw, 1]
    }
    if (r) out.push(`${r[0]} ${cst.paras[r[1]].bookName}#${cst.paras[r[1]].idx} ${r[2]} ${r[3]}`)
    return out.join(';')
  }
  const body = entries.filter(e => e.type !== 'heading' && e.words.length).length
  return { out, stats: { entries: body, mapped, words, matchedWords, chunks: chunks.length, located }, unmapped }
}

/** anchors.tsv: file -> "page:entry" -> the CST word (of this collection's words) the sutta's paragraph starts at */
function readAnchors(cst: Cst, paraStart: Int32Array): Map<string, Map<string, number>> {
  const out = new Map<string, Map<string, number>>()
  if (NO_ANCHORS || !fs.existsSync(ANCHORS)) return out
  const paraAt = new Map(cst.paras.map((p, i) => [`${p.bookName}#${p.idx}`, i]))
  for (const line of fs.readFileSync(ANCHORS, 'utf-8').split('\n').slice(1)) {
    const [file, page, entry, book, idx] = line.split('\t')
    const para = paraAt.get(`${book}#${idx}`)
    if (para === undefined || paraStart[para] < 0) continue
    let m = out.get(file)
    if (!m) out.set(file, m = new Map())
    m.set(`${page}:${entry}`, paraStart[para])
  }
  return out
}

/** overrides.tsv: file -> the placements of entries (fresh ones: the entry's text hash is the row's) */
function readOverrides(): Map<string, { key: string; ph: string; paras: string }[]> {
  const out = new Map<string, { key: string; ph: string; paras: string }[]>()
  if (!fs.existsSync(OVERRIDES)) return out
  const docs = new Map<string, { pages: { pali: { entries: { text: string }[] } }[] }>()
  for (const line of fs.readFileSync(OVERRIDES, 'utf-8').split('\n').slice(1)) {
    const [file, key, ph, paras] = line.split('\t')
    if (!paras || (ONLY && file !== ONLY)) continue
    if (!docs.has(file)) docs.set(file, JSON.parse(fs.readFileSync(path.join(TEXT_DIR, file + '.json'), 'utf-8')))
    const [p, e] = key.split(':').map(Number), text = docs.get(file)!.pages[p]?.pali.entries[e]?.text
    if (text === undefined || textHash(text) !== ph) continue
    const l = out.get(file)
    if (l) l.push({ key, ph, paras }); else out.set(file, [{ key, ph, paras }])
  }
  return out
}
const reviewed = { placed: 0, none: 0 }

function main() {
  const files = fs.readdirSync(TEXT_DIR).filter(f => f.endsWith('.json')).map(f => f.slice(0, -5)).filter(f => !f.startsWith('anya') && (!ONLY || f === ONLY)).sort()
  const byColl = { mula: files.filter(f => !f.startsWith('atta-')), atta: files.filter(f => f.startsWith('atta-')) }
  fs.mkdirSync(OUT_DIR, { recursive: true })
  const rows: string[] = []
  const tot = { entries: 0, mapped: 0, words: 0, matched: 0 }
  for (const [coll, list] of Object.entries(byColl)) {
    if (!list.length) continue
    const t0 = Date.now()
    const cst = loadCst([coll])
    console.log(`CST ${coll}: ${cst.paras.length} paragraphs, ${cst.toks.length} words in ${((Date.now() - t0) / 1000).toFixed(1)} s`)
    const ids = new Map<string, number>()
    // CST words by their fold; a variant note's words and …pe… are never paired (each its own negative number)
    const cstIds = Int32Array.from(cst.toks, (t, i) => {
      if (t.note || t.w === PEYYALA) return -(i + 1)
      const f = foldWord(t.w)
      let n = ids.get(f); if (n === undefined) ids.set(f, n = ids.size); return n
    })
    const paraStart = new Int32Array(cst.paras.length).fill(-1)
    cst.toks.forEach((t, i) => { if (paraStart[t.para] < 0) paraStart[t.para] = i })
    const anchors = readAnchors(cst, paraStart)
    const overrides = readOverrides()
    for (const f of list) {
      const { out, stats, unmapped } = mapFile(f, cst, ids, cstIds, paraStart, anchors.get(f) ?? new Map())
      // placements a model or a person checked: used where the words did not place the entry in its own sutta
      for (const o of overrides.get(f) ?? []) {
        const rec = out[o.key], i = unmapped.indexOf(o.key)
        if (o.paras === '-') { if (rec && rec[1] < 0.5 && !rec[5]) { delete out[o.key]; stats.mapped--; unmapped.push(o.key); reviewed.none++ } continue }
        if (rec && rec[1] >= 0.5 && !rec[5]) continue
        if (rec && rec[2].split(' ').some(p => o.paras.split(' ').includes(p))) continue
        out[o.key] = [o.ph, rec && rec[5] ? rec[1] : 0, o.paras, '', [], 2]
        if (i >= 0) { unmapped.splice(i, 1); stats.mapped++ }
        reviewed.placed++
      }
      fs.writeFileSync(path.join(OUT_DIR, f + '.json'), JSON.stringify({ format: 'lk-cst/3', upstream: cst.upstream, entries: out }) + '\n')
      tot.entries += stats.entries; tot.mapped += stats.mapped; tot.words += stats.words; tot.matched += stats.matchedWords
      const pct = (100 * stats.mapped / Math.max(1, stats.entries)).toFixed(1)
      rows.push(`| ${f} | ${stats.entries} | ${pct}% | ${(100 * stats.matchedWords / Math.max(1, stats.words)).toFixed(1)}% | ${stats.located}/${stats.chunks} | ${unmapped.slice(0, 8).join(' ')}${unmapped.length > 8 ? ` … (${unmapped.length})` : ''} |`)
      console.log(`${f}: ${pct}% of ${stats.entries} entries mapped, ${(100 * stats.matchedWords / Math.max(1, stats.words)).toFixed(1)}% of words matched`)
    }
  }
  if (ONLY) return
  fs.writeFileSync(path.join(OUT_DIR, 'report.md'), [
    '# tipitaka.lk entries -> CST paragraphs', '',
    `${new Date().toISOString().slice(0, 10)}: ${tot.mapped} of ${tot.entries} entries mapped (${(100 * tot.mapped / tot.entries).toFixed(1)}%), ${(100 * tot.matched / tot.words).toFixed(1)}% of words matched.`, '',
    '| file | entries | mapped | words matched | chunks located | not mapped (page:entry) |', '|---|---|---|---|---|---|', ...rows, '',
  ].join('\n'))
  console.log(`\n${tot.mapped}/${tot.entries} entries mapped (${(100 * tot.mapped / tot.entries).toFixed(1)}%); from overrides.tsv: ${reviewed.placed} placed, ${reviewed.none} taken out`)
}
main()
// (types used by the shared module's API)
export type { GTok, VPara }
