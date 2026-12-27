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
python3 look.py <prefix>     # <prefix>/look.txt: per flag the printed lines at that place, the CST words, the counts in the book / the corpus
```

`<prefix>/book.json` must exist first: `{"cst": [CST files of the book], "last": [], "all": [], "notes": {}}`.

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
- **Doubled consonant after a repha** (කීර්‍තතිය, ධර්‍මම-) is typed without a hal, as it looks in print: about 230 places. Not an error.
- **Sinhala side.** Old Sinhala forms are not errors (කාසසඟ, පිළින, යේ නම්, උනු, බුහුනනි, කැසුබු, ලිය යුතු).
  Pāḷi words quoted in the Sinhala are printed with short ෙ / ො; the OCR often gives them long.
- **Not errors:** peyyāla and paragraph numbers that differ between the sides in the book, the translator's regular
  additions (හෝ කරවා), free renderings, paragraph boundaries that differ between the sides in the book.
- **The earlier Pāḷi print pass comes first.** `../pali-print/<book>/decisions.json` has every place where the typed
  Pāḷi differs from the print, with what that pass decided, and `changes.json` what it changed. Before the edit list is
  final, run `python3 prior.py <prefix>`, which looks up every Pāḷi edit there. An edit must never undo one of its changes. Where it kept the typed word
  (`dec` = `typed`: CST has the typed reading), the edit goes on the review list and the slip says so, however clear
  the print looks (the typed Pāḷi carries slips that only CST has, such as උකට්ඨං and අපරිපාචිත්තෙ, so many of these are
  real, but the proofreader decides). Places it left open (`read`, `print?`) can be `A` once the scan is read.
  Words typed between `__ __` were marked on purpose as taken from another edition: leave them.
- **A wrong form is usually wrong more than once.** For every corrected word, count it in the whole book and check each
  place against its own printed page (උකෙච්නීකම් 15 times, අදිකම්මිකාවට 10 times in vp-pct).
- **Slips of the book that go on the auto list** (asked by the user on 2026-12-11, to save the proofreader's time):
  a `B` verdict is `auto` when the right word is beyond doubt, that is, when at least two independent witnesses agree
  and none speaks for the print: the other language, the same formula or the neighbouring case in the same passage,
  the lemma against the rule it quotes, CST (Pāḷi side), the count in the corpus, the earlier normalisation list.
  Typical: a printed form that is not a word (ගරුධච්චෙහි), a word broken by a line end or a stray space, a case in an
  offence table that repeats its neighbour against the Pāḷi (දුකුළා / පචිති, සහිත / රහිත). The reason on the slip
  starts with "slip of the book" and names the witnesses; the page marks these and can show them separately.
  A `B` stays `review` when two spellings or wordings are possible.
- Gaps of the book are not filled by us. Each gets a proposal on the review page (step 4); it is applied only where
  the proofreader chooses it.

### 3. Write the edits

`<prefix>/edits.txt`, one line per edit:

```
n|auto or review|p or s|from|to|evidence
```

- `auto`: verdict `A`, and the `B` verdicts that meet the rule above. `review`: the other `B` verdicts.
- `*` before `from` corrects every occurrence in the entry. A place that has no flag of its own (found by the word
  count) is written `file@page:entry` in place of `n`.
- `from` is typed as it stands (ZWJ may be left out); for an insertion or removal it includes enough neighbouring
  words to be unique in the entry. `evidence` is the short reason the proofreader will read.
- Every `A` and `B` verdict must have an edit line. Check this before going on (two were missed in vp-prj).

```
python3 apply.py <prefix> all      # dry run: every `from` must be found
python3 review.py <prefix>         # <prefix>/review.md, a plain list of everything
```

`apply.py` replaces only the letters that differ, so the ZWJs of the unchanged letters stay as typed. Letters inserted
on the Sinhala side get a ZWJ in the consonant pairs listed in `zwj-pairs.json` (ක්‍ෂ, ත්‍ථ, ර්‍ම, ්‍ය, ්‍ර, …).
When `from` occurs more than once the first is taken (the dry run says so); `last` and `all` in `<prefix>/book.json`
list the flags where the last, or both, are meant.

### 4. Build the review page

This must be done **before** anything is applied: the crops and the before/after text are taken from the uncorrected text.

```
python3 artifact.py <prefix> <page dir>   # items.json and crops/<id>.jpg
python3 freq.py <page dir>                # word counts for the Pāḷi slips
python3 gaps.py <prefix> <page dir>       # proposals for the book gaps, from <prefix>/gaps.txt
```

`<prefix>/gaps.txt` has one line per gap: `n|from|to|why`. The proposal fills the gap in the translator's own words:
look up how the same Pāḷi is rendered elsewhere in the volume (same page first, then the same formula elsewhere) and
copy that wording, fitted to the sentence. `why` names the place it was taken from (page of the printed Sinhala), and
says so when there is no parallel and the wording is ours. Where the print marks an omission with dots, say that the
abbreviation is the translator's. `gaps.py <prefix>` alone checks that every `from` occurs exactly once.

The page (`<prefix>/page/index.html`) is published as an artifact with `items.json` and the crops as files, and the
`db` capability. False positives are not on it. Three tabs:

| Tab | Items | The proofreader's choices |
|---|---|---|
| Review | `review` edits | Apply the proposal / Keep the text / Other (own reading), and a note |
| Auto | `auto` edits | Do not apply, and a note |
| Book gaps | `G` verdicts and other errors of the printed Sinhala with no simple fix | Apply the proposal / Leave as it is / Other, and a note |

Every slip has:

- the BJT page and a `tipitaka.lk/<tree key>/<page>-<entry>` link, which opens the BJT Pāḷi and Sinhala at the paragraph (asked by
  the proofreader 2026-12-27; pitaka.lk/main has the modern Sinhala). The places are in `PARA` in the page: make it anew for each book;
- the text with the change marked (only the words that change);
- the reason, in one or two sentences;
- a crop of the printed lines from the side where the change is, with a link to the whole page;
- for a gap, the Pāḷi and the Sinhala with the untranslated words marked, the proposal and where its wording comes from;
- for a change on the Pāḷi side, the CST passage with the corresponding words marked;
- for a change on the Pāḷi side that replaces one word by another, how often the present and the proposed word occur
  elsewhere in the BJT Pāḷi, and the other places of the present word (so the same error can be fixed everywhere).

Decisions are kept in the page's database: collection `decisions`, document `<prefix>-<item id>`, fields `choice`
(`skip` on the Auto tab; `apply` / `keep` / `custom` on Review and on Book gaps), `value`, `note`,
and `reply` for the answer written back to the proofreader.

Before the page is sent on, look at a sample of the crops: each must show the right paragraph.

### 5. Apply

1. Read the decisions and the comment threads of the artifact, and write the choices to `<prefix>/decisions.json`
   (`{"<item id>": {"choice", "value", "note"}}`); `apply.py` follows it. Read the notes too: some answer in `value` or
   `note` instead of a choice.
2. Auto list: apply all except the items marked `skip`. Review list: apply `apply` as proposed and `custom` with the
   proofreader's reading; leave `keep`. Book gaps: the same, from `gaps.txt`; a gap with no choice stays as printed.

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
DPD-sinhala side for realignment. If that side writes the folder again from the uncorrected text, the re-hashes are
lost (this happened in 78e1b38): run it again with `base=<commit whose text the records were made from>`. Run it before the corrected text is committed (it compares with `HEAD`).

## Book-specific settings

`<prefix>/book.json`: `cst` (the CST files of the book), `last` and `all` (see step 3), `notes` (text for the "other
errors" slips, by flag number). The page (`<prefix>/page/index.html`) is copied from the last book; change the title,
the introduction, `BOOK` and the volume name in the page reference.

## Progress

| Book | Flags | Auto | Review | Gaps | False positives | State |
|---|---|---|---|---|---|---|
| vp-pct | 334 | 162 (44 of them slips of the book) | 19 | 20 | 163 | Page built 2026-12-11, nothing applied yet: https://claude.ai/artifact/88qfft7bgbGyJS4Tb4DoYm |
| vp-prj | 394 | 130 | 44 | 52 | 168 | Auto list checked by the proofreader and applied 2026-12-08 (plus one more අනෙකාසං on p. 434, found by the word count); alignments re-hashed (95; 23 entries left for realignment); review list decided by the proofreader and applied 2026-12-27: 35 of 44, plus පාරිවට්ටකා on p. 524 found by the word count; kept as typed: #55, #88, #199, the කීර්‍තතිය group #65-67, #69, #70 (typed = print, false positives) and #360 (print has ඡඩ්ඩෙති; user decided 2026-12-27); the 95 re-hashes of the auto list, lost in 78e1b38, were restored and 27 more added, 31 entries left for realignment; checked against the Pāḷi print pass 2026-12-11 (`prior.py`): no change of that pass was undone, two applied auto edits (#210, #224) went against a place it kept and are marked on the page for the proofreader; proposals for the 52 gaps added to the page 2026-12-10 (`gaps.txt`), awaiting her choices. Page: https://claude.ai/artifact/MmksvgA3H9W3vjjG2ZUqaJ |
