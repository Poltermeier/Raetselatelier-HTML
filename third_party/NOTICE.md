# Third-party components

## python-chess / chess 1.11.2

The application uses the unmodified `chess` Python package by Niklas Fiekas
and contributors for legal chess moves, FEN handling and notation.

- Project: https://github.com/niklasf/python-chess
- Documentation: https://python-chess.readthedocs.io/
- Version: 1.11.2
- License: GNU General Public License version 3 or later; see
  `python-chess-LICENSE.txt`.
- Corresponding source: [chess-1.11.2.tar.gz](chess-1.11.2.tar.gz).
  The application source is in this repository.

## Chess puzzle positions

The legacy chess catalog retained for regression tests is a curated and independently verified subset of
the Lichess puzzle database, released under CC0-1.0:
https://database.lichess.org/#puzzles . Each record in
`raetselkalender/data/chess_positions.json` retains its original puzzle ID,
source link, rating and attribution. The source data must be interpreted after
applying the first move of the database record; that setup move is not the
player's answer.

## Stockfish

This port bundles the unmodified Stockfish 19 Lite, single-thread WebAssembly
build from the [stockfish 19.0.1 npm package](https://www.npmjs.com/package/stockfish/v/19.0.1).
It is released under the [GNU General Public License version 3](Stockfish-GPL-3.0.txt).

- Complete corresponding source and build instructions: [Stockfish.js v19.0.1](https://github.com/nmrugg/stockfish.js/tree/8d9ca57043594a8fa6ae0b73fb685d9105bf51df).
- Build command in that source checkout: `npm run build-single-lite`.
- Original engine project: [Stockfish](https://github.com/official-stockfish/Stockfish).

The former catalog preparation tool `tools/prepare_chess_catalog.py` remains
available in the desktop repository for reproducing the legacy regression data. New tasks do not select
from that catalog.

## Chess piece artwork

The twelve bundled PNG piece images are rendered from the SVGs supplied by
python-chess 1.11.2, originally by Colin M. L. Burnett. Those piece images
are triple licensed under the GFDL, BSD and GPL; they are included here under
the GPL alongside python-chess. The original SVG source is in `chess/svg.py`
in the included chess source distribution, and the conversion recipe is
`tools/render_chess_pieces.py` in the desktop repository. Documentation and attribution:
https://python-chess.readthedocs.io/en/latest/svg.html .


## Abalone opponent

The search, evaluation weights and four levels in `raetselkalender/abalone.py`
are ported to Python from [abalone-game](https://github.com/ItayBenben/abalone-game/tree/72b27ad26e3844d696fc42ca4902ea8f35975425)
by Itay Benben, released under the [MIT License](abalone-game-MIT.txt). The port
updates the evaluation incrementally. Board, controls and texts are original
to this project.

## Pyodide

The unmodified browser runtime files in `runtime/pyodide/` are from
[Pyodide 0.27.7](https://github.com/pyodide/pyodide/tree/0.27.7), distributed under the
[Mozilla Public License 2.0](pyodide-LICENSE.txt). The standard library bundles
[Python 3.12.7](https://github.com/python/cpython/tree/v3.12.7) under the
[Python Software Foundation License](CPython-LICENSE.txt).

## German word puzzles

The German game vocabulary in `raetselkalender/data/german_words.json` and
the bundled copy in the browser archive are adapted from the following
[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) sources.

- **OdeNet**, by Melanie Siegel, Francis Bond and contributors. The build
  extracts German lemmas from the lexical entries. [Pinned source and attribution](https://github.com/hdaSprachtechnologie/odenet/tree/8ba741223048c28f67d4c38560ea4c0ee89568bb)
- **FrequencyWords**, by Hermit Dave, based on OpenSubtitles 2018. The build
  uses the full German frequency list to keep attested single words. [Pinned German list](https://github.com/hermitdave/FrequencyWords/blob/525f9b560de45753a5ea01069454e72e9aa541c6/content/2018/de/de_full.txt) · [Attribution and data license](https://github.com/hermitdave/FrequencyWords/blob/525f9b560de45753a5ea01069454e72e9aa541c6/README.md)
- **German POS Dictionary** from LanguageTool contributors. The data
  originates from Morphy by Wolfgang Lezius and includes extensions by
  korrekturen.de. The build uses lemmas, parts of speech and inflected
  forms. [Pinned source](https://github.com/languagetool-org/german-pos-dict/tree/a0d7adc94c13c0532e087b839159452663f7ea93) · [Attribution and data license](https://github.com/languagetool-org/german-pos-dict/blob/a0d7adc94c13c0532e087b839159452663f7ea93/LICENSE)

- **DWDS-Wörterbuch, Stichwortliste** (DWDS, Berlin-Brandenburgische Akademie
  der Wissenschaften), release dated 2022-07-27. The build extracts single-word
  headwords from the LMF XML and omits entries tagged as proper names. This
  source is used for Spelling Bee. [Dataset and CC BY-SA 4.0 terms](https://clarin.bbaw.de/de/objects/dwds%3A2/) · [Archive download](https://hdl.handle.net/21.11120/0000-000B-17AD-9)

The derived data, including the editorial category selections for this project,
are shared under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).
The build combines attested lemmas and inflected forms, normalizes case and
Unicode, filters by German letter set and length, and adds curated category
words for Wortring. Wordle draws its solutions from frequent attested base
forms and the editorial selection. Spelling Bee uses a separate list of
attested DWDS and OdeNet headwords and frequent LanguageTool forms whose base
word is listed in one of those dictionaries. The list is retained for saved
games. New Spelling Bee boards use DWDS full articles with at least 30
occurrences in the German corpus or other DWDS headwords with a part of speech
and at least 300 occurrences. Regular LanguageTool inflections of these
headwords need at least 250 occurrences. The form filter omits imperatives,
genitive-only forms and nominalized adjectives or infinitives. Editorial
inclusions retain familiar forms and editorial exclusions catch corpus
fragments, uncommon variants and unsuitable English entries. Frequency also
helps keep enough familiar answers on each board.

A second editorial pass in [word_editorial.py](../tools/word_editorial.py)
removes words that are not part of German usage: English and other foreign
words, proper names, corpus fragments, contractions, misspellings, pre-1996
spellings such as „mußte“ and offensive terms. The pass was reviewed by hand
against Hunspell `de_DE` and the LanguageTool form list above. Retired entries
are kept in the `retired` section of `german_words.json` so that older seeds
and saved games still produce the boards they were published with.
`build_word_data.py` applies the pass automatically.

Schlängelwort and Wörter im Wort also use the project’s own editorial
selection in [long_word_themes.json](../raetselkalender/data/long_word_themes.json).
These longer German compounds are released under CC BY-SA 4.0 alongside the
existing themes. The two puzzles draw on the existing dictionary for
validation. Their boards, examples and clue selection are original to this
project.

The lattices for Wortgeflecht in
[word_lattices.json](../raetselkalender/data/word_lattices.json) are built from
the Wordle solutions above by `tools/build_word_lattices.py` and are shared
under CC BY-SA 4.0 as well.

To reproduce the dataset, download the pinned
[OdeNet XML](https://raw.githubusercontent.com/hdaSprachtechnologie/odenet/8ba741223048c28f67d4c38560ea4c0ee89568bb/odenet_oneline.xml),
[German frequency data](https://raw.githubusercontent.com/hermitdave/FrequencyWords/525f9b560de45753a5ea01069454e72e9aa541c6/content/2018/de/de_full.txt),
and LanguageTool's
[`german.dict`](https://raw.githubusercontent.com/languagetool-org/german-pos-dict/a0d7adc94c13c0532e087b839159452663f7ea93/src/main/resources/org/languagetool/resource/de/german.dict)
and [`german.info`](https://raw.githubusercontent.com/languagetool-org/german-pos-dict/a0d7adc94c13c0532e087b839159452663f7ea93/src/main/resources/org/languagetool/resource/de/german.info).
Keep the two dictionary files in the same directory. Unpack
[Morfologik Tools 2.1.9](https://github.com/morfologik/morfologik-stemming/releases/tag/2.1.9)
and run the following from the repository root, adjusting the paths to the
downloaded source files and the extracted Morfologik package. Save the DWDS
archive linked above as `dwds-headwords.zip` (SHA-256
`d75b9456573ef97184c7dc2bf6e8e5fbc22886f58a10345f157d40c876fcde9e`).

```sh
java -cp 'path/to/morfologik-tools-2.1.9/lib/*' morfologik.tools.Launcher dict_decompile -i german.dict -o german-forms.txt
unzip -p dwds-headwords.zip dwdswb-headwords.lmf.xml > dwdswb-headwords.lmf.xml
python tools/build_word_data.py odenet_oneline.xml de_full.txt german-forms.txt dwdswb-headwords.lmf.xml
```

**Gruppen** uses the editorial themes from `german_words.json` alongside
the project's original German category datasets for
[medium](../raetselkalender/data/gruppen_mittel.json) and
[hard](../raetselkalender/data/gruppen.json) difficulty. The additional words
and expressions are listed with their editorial categories. The second
revision fixed misspelled or ambiguous entries and added further themes. The grouping datasets are shared under
[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).
