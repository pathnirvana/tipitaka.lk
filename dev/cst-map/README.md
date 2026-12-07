# The BJT ↔ CST map

One alignment of tipitaka.lk's Pāḷi (the Buddha Jayanti edition; the aṭṭhakathā files too) with the CST text of tipitaka.app
(VRI Chaṭṭha Saṅgāyana), word by word. Everything that needs to know "where is this in CST" or "what does CST read
here" uses it:

- the site: links of an entry to tipitaka.app (`entry_cst`), mūla ↔ aṭṭhakathā links, glosses, places and people
  (`build/cst.ts`);
- the proofreading pipeline (`misc-ai/bjt-scans/pipeline/cst_map.py`): the CST reading at a suspected word.

It replaces `dev/cst-links` (format `bjt-cst/1`, removed 2026-12-07), which was a second alignment of the same texts.

## Files

| File | What |
|---|---|
| `<file>.json` | the map of a text file, format `lk-cst/3` (below); made by `map.ts` |
| `anchors.tsv` | the entry and CST paragraph 5,281 suttas start at; made by `anchors.ts` from the unit table of J. Contreras's tipitaka-collation-engine, each row checked by text |
| `overrides.tsv` | placements checked by a model (Opus 5.5, 2026-11) or a person, for entries the words do not place: `paras` is `book#idx …` or `-` (no counterpart) |
| `report.md` | coverage per file and the entries not mapped |
| `map.ts` | makes the maps: `npx tsx dev/cst-map/map.ts [--file dn-1]` (2 minutes for all) |
| `anchors.ts` | `npx tsx dev/cst-map/anchors.ts <tipitaka-collation-engine>/data/units/tipitaka.json` |
| `check.ts` | scores the word pairs: `npx tsx dev/cst-map/check.ts <collated-tipitaka>` |
| `export.ts` | exports tipitaka.app's data to `dev/cst-data` |

## Format (`lk-cst/3`)

```
{"format":"lk-cst/3","upstream":"<tipitaka-xml commit>","entries":{
 "<page_idx>:<entry_idx>": [ph, conf, "book#idx book#idx", runs, diffs, x?], …}}
```

- `ph`: sha1 of the entry's Pāḷi text, 12 hex digits. The record is stale once the text changes: rerun `map.ts`.
- `conf`: the share of the entry's words paired with CST words.
- paragraphs: the CST paragraphs holding at least a fifth of the paired words (`book` is the VRI file stem, `idx` is
  `para.idx` of tipitaka.app's `db/text.db`).
- `runs`: `"lkW book#idx cstW len;…"` - the entry's words from `lkW` are the paragraph's words from `cstW`, `len` in a row.
  lk words are `shared/tokenize.ts` (v1) numbers; CST words are those of `tokenize(vriToLk(text))` in `dev/cst/align.ts`.
  Paired words are the same word, perhaps in another spelling (`foldWord`: niggahita, ḷ/l, ṇ/n, vy/by, vowel length).
  `-පෙ-` and the words of CST's variant notes `{…}` are never paired.
- `diffs`: `[first, end, CST's words, kind]` - where the editions differ. lk's words `first..end-1` stand against CST's words
  (Sinhala script; `""`: CST has none). `first = end`: CST has words lk lacks at that point. Kinds: `word-division`,
  `niggahita`, `spelling-ḷ/ṇ`, `spelling-vy/by`, `lengthening`, `doubling`, `spelling`, `peyyala`, `small-omission`,
  `omission`, `close-variant`, `variant`, `cst-noted-reading` (CST's own variant note gives lk's reading, e.g. "(sī.)").
- `x`: absent when the entry was found in its own place. `1`: its chunk was not found between its anchors and is linked to
  the same words elsewhere in CST (BJT writes out what CST abbreviates there, or repeats verses of another jātaka); the
  differences then include that parallel's own names and vocatives. `2`: placed by `overrides.tsv`, no word pairs.

For an agent reading the differences: weigh one less when `x` is 1 or `conf` is low; a `peyyala` or `word-division`
difference is not a different reading; headings are not mapped.

## How good it is

`check.ts` compares the pairs with the critical apparatus of the Collated Tipiṭaka (github.com/jorgecaa/collated-tipitaka,
made by the tipitaka-collation-engine): 150,152 notes that say what the Buddha Jayanti edition reads at a CST word, or
that it reads as CST does. 2026-12-07:

| The note says | The map |
|---|---|
| BJT reads as CST (79,547) | 98.5% the same word (73,903 identical, 4,472 another spelling); 1,172 a different word, 814 of them in the Abhidhamma (in the cases read, mostly the Paṭṭhāna's words divided differently: `න ආහාරෙ` / `naāhāre`) |
| BJT differs (59,472) | 93.3% the map has the note's reading at that word; 2.7% another reading; 4.0% lk reads as CST (our text was corrected since, or the note's place was another) |
| not mapped | 6,623 notes |

Before the pairs allowed spelling differences (format `lk-cst/2`) the second row was 85%, with 10% "another reading":
a word that differs by a letter could not be paired, and the alignment held on to a nearby `-පෙ-` instead.

## Where BJT and CST differ in structure

Both trees use keys like `sn-3-1-3-2-1`, but the same key does not always mean the same text, so the map goes by words
and by the anchors, never by keys.

- **An extra or missing level.** In the Khandhasaṃyutta (`sn-3-1-*`) BJT groups the vaggas into three paṇṇāsakas; CST has
  the vaggas directly under the saṃyutta. The same shift appears in some AN paṇṇāsakas (`an-5-6`, `an-6-3`, `an-7-2`,
  `an-7-3`, `an-10-5`) and in `sn-2-2`, `sn-2-3`, `sn-2-5`, `sn-2-7`, `sn-5-1`.
- **Vaggas and suttas numbered differently.** Repetitive sutta groups are split, joined or numbered differently (AN 4:
  BJT's Sappurisa suttas `an-4-5-1-*` sit where CST has other titles under the same keys).
- **CST abbreviates where BJT writes out**, most in SN 3-5: these entries are linked to the written-out parallel (`x: 1`)
  or not at all.
- **A file spans two CST books**: `an-4-5`, `an-5-4`, `an-9`, `sn-3-1-2`.
- **Titles differ by design**: headings are not mapped.
