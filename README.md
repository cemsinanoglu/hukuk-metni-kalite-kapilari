**English** · [Türkçe](README.tr.md)

# hukuk-metni-kalite-kapilari

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

**Three small pre-send checks for Turkish legal text (petitions, notices, opinions, articles): plain-language metrics, unverified absolute claims, and safe find-and-replace.**

Author: Av. Cem Sinanoğlu · Pure Python 3.9+, standard library only, no network access.

> These tools measure **language and form**. They do not tell you whether a text is legally correct and do not replace checking statutes, case law or deadlines. Every warning is a suggestion; the writer decides.

## Contents

| File | What it does |
|---|---|
| `hukuk_dil_olcer.py` | "Controlled legal Turkish" metrics: sentences over 25 words, average sentence length, repeated subjects, archaic words (*işbu*, *mezkûr*…), chained connectives (*olup*, *suretiyle*…), passive ratio, and a word budget per filing type. With `--yz` it counts patterns typical of AI-written Turkish prose (categories inspired by Wikipedia's [Signs of AI writing](https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing); the Turkish list is our own). Quoted passages are excluded from sentence and word metrics; the word budget counts the whole text, quotes included. |
| `kesin_ifade.py` | Flags absolute claims before sending: "not in the file", "final", "done", "sufficient", "3 times", "deadline passed", so the sender checks the evidence once more. |
| `guvenli_duzelt.py` | Tests a correction plan (old text → new text) before writing: stops on zero or multiple matches, catches truncated patterns, scans changed paragraphs for broken joins, lists other paragraphs carrying the same claim. If any item fails, the output file is not written (a `--rapor` report file still is). Output may not be the input file; writes are atomic. Per-item options: `hepsi`, `n`, `kirpik_onay`, `birlesme_onay` (see the Turkish README). |

## Usage

```bash
python3 hukuk_dil_olcer.py petition.docx --tur ara
python3 hukuk_dil_olcer.py article.md --yz
python3 kesin_ifade.py --dosya message.txt
python3 guvenli_duzelt.py --girdi v1.md --cikti v2.md --plan plan.json --kuru
```

Self-tests: `--test` (first two) and `--oz-test` (third). The tools' messages are in Turkish.

Exit codes: `0` pass / nothing found / written · `1` suggestions or findings / blocked, not written · `2` unreadable input or usage error.

## License

MIT — see [LICENSE](LICENSE).
