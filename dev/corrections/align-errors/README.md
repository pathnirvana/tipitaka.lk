# Alignment-based error correction

Corrections to the BJT text (Pāḷi and Sinhala) that start from the error flags of the Pāḷi↔Sinhala word alignment.
One book (file prefix: `vp-prj`, `dn-1`, …) is done at a time, always in the same steps, so that the lists the
proofreader sees and the changes applied are comparable from book to book.

All commands run in this folder. Per-book working files live in `<prefix>/`.

## Sources

| What | Where |
|---|---|
| Error flags | `/Volumes/2TB/node/misc-ai/DPD-sinhala/work/batch/*.errors.tsv` (codes: `ty` typo, `sm` Sinhala missing, `pm` Pāḷi missing, `mm` mismatch) |
| Alignment records | `dev/alignments/<file>.json` |
| Typed text | `public/static/text/<file>.json` |
| Print OCR | `dev/ocr/<bookId>/<prefix>_Page_NNN.json`; scan page = `pageNum` + offset (table `BOOK` in `../pali-print/diff.py`); the Sinhala page is the Pāḷi page + 1 |
| Scans | `/Volumes/2TB/node/pitaka.lk/bjt/newbooks/<bookId>/` |
| CST | `/Volumes/2TB/node/critical/pali-sources/cst/deva master/<book>.mul.xml` |
| Earlier normalisations | `dev/word-list/common-errors/` (done-replacements, ignore lists) |
| Tree keys for links | `e2e/legacy/goldens/tree.json` |

## Steps

### 1. Collect the flags and the evidence

```
python3 ev.py <prefix>       # <prefix>/flags.json: every flag with the entry text, whether the word is still there, OCR counts
python3 pdiff.py <prefix>    # <prefix>/pdiff.json: each flagged paragraph against the OCR, both sides
python3 view.py <prefix>     # <prefix>/cards.txt: one evidence card per flag
```

A card shows the typed words around the flag on both sides (the Sinhala place is found through the alignment links),
where the print differs, the word frequencies and what the normalisation lists say.

### 2. Judge every flag

Read all the cards and write one line per flag in `<prefix>/dec.tsv` (`n`, verdict, proposed fix, note):

| Verdict | Meaning |
|---|---|
| `A` | the typed text departs from the print and the print is right |
| `B` | the book itself is wrong (misprint, or a slip of the translator) and the fix is a word or two |
| `G` | gap of the book: Pāḷi words the printed Sinhala does not render. No change, recorded |
| `F` | false positive |
| `X` | already corrected |
| `C` | not yet decided: read the scan or the whole paragraph, then turn it into one of the above |

Rules for the judgement:

- **Print first.** Compare with the OCR; where the OCR is doubtful, or the change is more than a letter, read the scan
  (`crop.py <prefix> <out> <n>…` crops by flag, `crop2.py <bookId> <out> <label>:<scan>:<word>…` by page and word).
  Whole sentences that the typist skipped or typed twice must always be read on the scan.
- **Normalisation lists.** A print≠typed difference that a done-replacements list explains is not a typing error.
  A word on an ignore list was judged correct before.
- **Pāḷi side: CST is the third witness.** Print and CST agree against the typed text → `A`. The typed word equals
  CST against the print → never `A`; it goes to the review list (the earlier print pass kept such words on purpose).
  The print disagrees with CST and the BJT Sinhala sides with CST → review list.
- **Sinhala side.** Old Sinhala forms are not errors (කාසසඟ, පිළින, යේ නම්, උනු, බුහුනනි, කැසුබු, ලිය යුතු).
  Pāḷi words quoted in the Sinhala are printed with short ෙ / ො; the OCR often gives them long.
- **Not errors:** peyyāla and paragraph numbers that differ between the sides in the book, the translator's regular
  additions (හෝ කරවා), free renderings, paragraph boundaries that differ between the sides in the book.
- Gaps of the book are never filled.

### 3. Write the edits

`<prefix>/edits.txt`, one line per edit:

```
n|auto or review|p or s|from|to|evidence
```

- `auto`: verdict `A`. `review`: verdict `B`, and every Pāḷi change where print and CST differ.
- `from` is typed as it stands (ZWJ may be left out); for an insertion or removal it includes enough neighbouring
  words to be unique in the entry. `evidence` is the short reason the proofreader will read.
- Every `A` and `B` verdict must have an edit line. Check this before going on (two were missed in vp-prj).

```
python3 apply.py <prefix> all      # dry run: every `from` must be found
python3 review.py <prefix>         # <prefix>/review.md, a plain list of everything
```

`apply.py` replaces only the letters that differ, so the ZWJs of the unchanged letters stay as typed. Letters inserted
on the Sinhala side get a ZWJ in the consonant pairs listed in `zwj-pairs.json` (ක්‍ෂ, ත්‍ථ, ර්‍ම, ්‍ය, ්‍ර, …).
The tables `LAST` and `ALL` at the end of `apply.py` say which occurrence is meant when `from` occurs more than once.

### 4. Build the review page

This must be done **before** anything is applied: the crops and the before/after text are taken from the uncorrected text.

```
python3 artifact.py <prefix> <page dir>   # items.json and crops/<id>.jpg
python3 freq.py <page dir>                # word counts for the Pāḷi slips
```

The page (`<prefix>/page/index.html`) is published as an artifact with `items.json` and the crops as files, and the
`db` capability. False positives are not on it. Three tabs:

| Tab | Items | The proofreader's choices |
|---|---|---|
| Review | `review` edits | Apply the proposal / Keep the text / Other (own reading), and a note |
| Auto | `auto` edits | Do not apply, and a note |
| Book gaps | `G` verdicts and other errors of the printed Sinhala with no simple fix | Leave as it is / Other, and a note |

Every slip has:

- the BJT page and a `pitaka.lk/main/<tree key>` link;
- the text with the change marked (only the words that change);
- the reason, in one or two sentences;
- a crop of the printed lines from the side where the change is, with a link to the whole page;
- for a change on the Pāḷi side, the CST passage with the corresponding words marked;
- for a change on the Pāḷi side that replaces one word by another, how often the present and the proposed word occur
  elsewhere in the BJT Pāḷi, and the other places of the present word (so the same error can be fixed everywhere).

Decisions are kept in the page's database: collection `decisions`, document `<prefix>-<item id>`, fields `choice`
(`skip` on the Auto tab; `apply` / `keep` / `custom` on Review; `keep` / `custom` on Book gaps), `value`, `note`,
and `reply` for the answer written back to the proofreader.

Before the page is sent on, look at a sample of the crops: each must show the right paragraph.

### 5. Apply

1. Read the decisions and the comment threads of the artifact.
2. Auto list: apply all except the items marked `skip`. Review list: apply `apply` as proposed and `custom` with the
   proofreader's reading; leave `keep`.

```
python3 apply.py <prefix> auto apply      # or: review apply
git diff --stat public/static/text        # only the edited lines may differ (the files are written with indent=4)
```

3. Where a wrong Pāḷi word also occurs elsewhere (the counts on the slip), fix those places too once the reading is
   decided, each checked against its own printed page.

Nothing is committed until the user asks.

### 6. Re-hash the alignments

```
python3 rehash.py <prefix>          # dry run
python3 rehash.py <prefix> apply
```

A record is re-hashed only when it was fresh before the correction (its hashes match the text of the last commit)
and the number of words on both sides is unchanged, so every word number still points at the same word. Entries
where words were added, removed, split or joined stay stale; the script lists them, and they go back to the
DPD-sinhala side for realignment. Run it before the corrected text is committed (it compares with `HEAD`).

## Things that are still book-specific

- `artifact.py`: the CST file (`CSTF`) and the table `T` of notes for the "other errors" slips.
- `apply.py`: the tables `LAST` and `ALL`.
- `review.py`: the table `T`.

Move these into the book's folder when the second book is started.

## Progress

| Book | Flags | Auto | Review | Gaps | False positives | State |
|---|---|---|---|---|---|---|
| vp-prj | 394 | 130 | 44 | 52 | 168 | Auto list checked by the proofreader and applied 2026-12-08 (plus one more අනෙකාසං on p. 434, found by the word count); alignments re-hashed (95; 23 entries left for realignment); review list open. Page: https://claude.ai/artifact/MmksvgA3H9W3vjjG2ZUqaJ |
