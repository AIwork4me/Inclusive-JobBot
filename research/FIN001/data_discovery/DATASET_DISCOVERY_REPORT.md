# FIN01-01 — Public Dataset Discovery (RAW EVIDENCE)

- Task: FIN01-01 public dataset discovery for a Chinese + English finance document / financial-reasoning research foundation.
- Repository under review (read-only): `<repo>`, branch `codex/ij0-tool-calling`. No file inside that repository was modified.
- Evidence date of observation: 2026-12-01 (Asia/Shanghai). Every URL below was fetched during this session.

## 0. Method, labels and tooling limitations

**Labels used throughout**

| Label | Meaning |
| --- | --- |
| `CLAIMED` | A number or term stated by the maintainer in a README / paper / site / dataset card. Not independently counted. |
| `LISTING_OBSERVED` | I fetched a real file listing (Hugging Face `tree` API, GitHub contents API, GitHub release assets, Zenodo files API) and counted entries / summed bytes myself. |
| `UNVERIFIED` | I could not establish the fact from a primary source. The reason is always stated. Never replaced by a guess. |

**Tooling limitation (material to reproducibility).** The `web_fetch` tool in this sandbox could not connect to `huggingface.co`, `zenodo.org` or `github.com` HTML (transport error `fetch failed`), and `www.sec.gov` returned HTTP 403 without a declared browser user-agent. Those hosts were fetched with the host's HTTPS client (`PowerShell Invoke-WebRequest`, documented browser UA string, HTTP status recorded) and the bodies cached locally. `raw.githubusercontent.com`, `api.github.com`, `arxiv.org`, `davar-lab.github.io`, `rrc.cvc.uab.es`, `guillaumejaume.github.io` and `cfinbench.github.io` were fetched with `web_fetch`. This distinction does not change the URLs or the bytes, but a reviewer re-running the check must use a client that can reach Hugging Face and Zenodo.

**Negative findings are recorded as findings.** Where a licence file does not exist (XFUND, FUNSD) that absence is the evidence, and the licence is marked `UNVERIFIED` rather than inferred from reputation.

## 1. OmniDocBench

| Field | Value |
| --- | --- |
| Official source | https://github.com/opendatalab/OmniDocBench |
| Data host | https://huggingface.co/datasets/opendatalab/OmniDocBench ; mirror https://opendatalab.com/OpenDataLab/OmniDocBench |
| Paper | https://arxiv.org/abs/2412.07626 |
| Maintainer | OpenDataLab (repo `opendatalab`); README copyright contact `OpenDataLab@pjlab.org.cn` |
| Licence (code repo) | **Apache License 2.0** — `https://raw.githubusercontent.com/opendatalab/OmniDocBench/main/LICENSE` (HTTP 200, 11,357 bytes, text begins `Apache License / Version 2.0, January 2004`) |
| Licence (dataset) | README `## Copyright Statement`, exact text: *"The PDFs are collected from public online channels and community user contributions. Content that is not allowed for distribution has been removed. The dataset is for research purposes only and not for commercial use."* (source: `https://raw.githubusercontent.com/opendatalab/OmniDocBench/main/README.md`) |
| Hugging Face licence tag | **absent.** `https://huggingface.co/api/datasets/opendatalab/OmniDocBench` returns `cardData: {}` and `tags` contain no `license:*` entry. The HF page therefore does **not** grant a licence. |
| Published count `CLAIMED` | "1651 PDF pages, covering 10 document types, 5 layout types, and 5 language types" (README) |
| Observed listing `LISTING_OBSERVED` | HF `tree/main`: 12 root entries = 11 files + 1 directory `images`. Files: `OmniDocBench.json` 42,208,096 B; `with_mask.json` 50,227 B; `.gitattributes` 19,254 B; `README.md` 13,441 B; `README_ZH.md` 12,501 B; 6 preview images (largest `show_pdf_types_1.png` 29,624,773 B). |
| Observed total file count `LISTING_OBSERVED` | HF API `siblings` = **1,662 files**; `usedStorage` = **3,290,943,814 bytes** (3.07 GiB, whole repository incl. page images); `downloads` 51,212; `gated: false`; `private: false`; `lastModified` 2026-06-26. |
| Formats | PDF page images (imagefolder layout) + JSON annotation (`OmniDocBench.json`, 42.2 MB) |
| Languages | Chinese and English are the only languages used in text evaluation (README Known Issues); README also claims "5 language types" across the corpus |
| Annotation structure | 28 block-level + 4 span-level categories; per-region recognition text, LaTeX for formulas, LaTeX **and** HTML for tables; reading-order annotation; 5 page-level, 3 text-level, 6 table-level attribute tags |
| Known limitations | Research-only, non-commercial; README `## Known Issues`: models emit non-standard formats (multi-column text as tables, formulas as Unicode) causing matching failures; symbol recognition inconsistent across models |
| Downloadable without credentials | Yes — HF `gated: false`, no login. `LISTING_OBSERVED` on a public tree API call. |
| Commercial use | **RESTRICTED** (README forbids commercial use even though the repository code licence is Apache-2.0) |

## 2. FATURA

| Field | Value |
| --- | --- |
| Official source | https://zenodo.org/records/8261508 (DOI `10.5281/zenodo.8261508`) |
| Paper | https://arxiv.org/abs/2311.11856 — "FATURA: A Multi-Layout Invoice Image Dataset for Document Analysis and Understanding" |
| Maintainer | Zenodo creators: `Limam, Mahmoud; Dhiaf, Marwa; Kessentini, Yousri` (record metadata). No GitHub repository was found for FATURA; a GitHub search returned only an unrelated `jeanevitoria/invoices-automation`. |
| Licence | **Creative Commons Attribution 4.0 International (CC-BY-4.0)** — Zenodo API `metadata.license = {"id":"cc-by-4.0"}` on `https://zenodo.org/api/records/8261508`. The record does not restate the deed text. |
| `license_verified` | true (record metadata field, machine-readable) |
| Published count `CLAIMED` | "10000 jpg images and 3x10000 json annotation files … generated from 50 different templates. For each template, 200 images were generated … 24 different classes" (Zenodo description) |
| Observed `LISTING_OBSERVED` | Zenodo `files` array: exactly **1 file** — `FATURA.zip`, **363,504,027 bytes** (346.7 MiB), direct download `https://zenodo.org/api/records/8261508/files/FATURA.zip/content`. `access_right: open`. |
| Formats | JPG images + JSON annotations in three formats (original, COCO, Hugging Face Transformers compatible) |
| Languages | `UNVERIFIED` — the Zenodo record does not state the language of invoice text; the paper was not fetched for this field |
| Annotation structure | Bounding boxes + box text + object class; 24 classes; two published evaluation splits (per-template random split; unseen-template split); background-colour augmentation list |
| Known limitations | Fully synthetic, template-generated invoices (50 templates x 200 images), explicitly "somewhat imbalanced" class distribution; not real Chinese VAT invoices |
| Downloadable without credentials | Yes — open access, single archive, no form |
| Commercial use | **ALLOWED** — CC-BY-4.0 by identity permits commercial use with attribution (no clause text is quoted in the record itself) |

## 3. SCID (Scanned Chinese Invoice Dataset) — non-commercial restriction

| Field | Value |
| --- | --- |
| Official source | https://davar-lab.github.io/dataset/scid.html |
| Paper | 中国图象图形学报 2023, 28(08):2298-2313, DOI 10.11834/jig.220911 (cited on the page) |
| Maintainer | DAVAR Lab page; the Terms of Use assign the annotations to **Hikvision Research Institute** ("Hikvision Resarch Institute" as spelled) |
| Licence | **Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International** |
| Exact clause (quoted verbatim) | *"The public annotations belong to Hikvision Resarch Institute and are licensed under the Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International License."* — https://davar-lab.github.io/dataset/scid.html, section `Terms of Use`. The link target is `http://creativecommons.org/licenses/by-nc-sa/4.0/`. |
| `license_verified` | true (licence named and quoted on the primary page) |
| Published count | `UNVERIFIED` for a number — the page states only "six types of invoices": Taxi Invoice, Train Invoice, Passenger Invoice, Toll Invoice, Air Itinerary Invoice, Quota Invoice. No image count is published. |
| Observed download path `LISTING_OBSERVED` | Page offers `https://drive.ticklink.com/disk/fileDownload?link=mVD3EthW&` with "Access code: az49". I fetched that URL: **HTTP 200, 473,385-byte HTML landing page** (file-sharing front end). I did **not** complete the archive download, so the transferred size is `UNVERIFIED`. A second mirror is offered at `https://www.scidb.cn/en/detail?dataSetId=8a4bf3ef7ec84d2f962897a0e1e86d5b&version=V1` (page fetched, HTTP 200). |
| Credentials / form | No application form is active: the paragraph about `Application_Form_for_Using_SCID.doc` and mailing a signed scan is present only as an HTML comment (`<!-- ... -->`) in the served page. Access is gated by a share link + access code, not by an e-mail request. |
| Formats | JPG invoice images; per-document `ocr.json` (text instances: `texts`, `bboxes`, `height`, `width`) and `gt.json` (entity key-values such as `发票代码`, `发票号码`, `金额`) |
| Languages | Chinese |
| Known limitations | Six Chinese invoice types only; annotations are desensitised; the download is a share-link with an access code (not a stable public URL); licence forbids commercial use and requires ShareAlike |
| Commercial use | **RESTRICTED** — NC clause quoted above. Must stay quarantined from commercial training absent separate permission. |

## 4. CORD

| Field | Value |
| --- | --- |
| Official source | https://github.com/clovaai/cord |
| Data host | https://huggingface.co/datasets/naver-clova-ix/cord-v2 (v1/v2 released on HF per README update log) |
| Paper | https://openreview.net/pdf?id=SJl3z659UH |
| Maintainer | Clova AI (Naver) GitHub organisation `clovaai` |
| Licence | **CC BY 4.0** — README header: *"This work is licensed under a Creative Commons Attribution 4.0 International License."* Repo file `LICENSE-CC-BY` (18,650 bytes) `LISTING_OBSERVED` in the contents API. HF cardData `license: cc-by-4.0`. |
| Published count `CLAIMED` | "over 11,000 Indonesian receipts collected from shops and restaurants" (README Key Features) but only *"1,000 sample dataset has been released"* (README update 2019-12-26) |
| Observed `LISTING_OBSERVED` | HF `naver-clova-ix/cord-v2` `data/`: **6 parquet files**, sizes 234,202,795 + 490,224,630 + 441,418,432 + 443,802,181 + 455,555,434 + 242,080,800 = **2,307,284,272 bytes** (2.15 GiB). `downloads` 21,865; `gated: false`. |
| Formats | Receipt images + JSON (`valid_line`, `gt_parse`, `sub_group_id`, `roi`, `repeating_symbol`, `is_key`); HF distribution is parquet |
| Languages | Indonesian |
| Annotation structure | 5 superclass / 42 subclass labels (README class table, "total 30" published fields), line groups via `row_id`, multi-level hierarchy |
| Known limitations | Receipts, not tax invoices; README states *"Some class labels shown in the original paper were removed due to Indonesian legal issues. In particular, the `store_info`, `payment_info`, and `etc` fields have been removed from the target class to be published."* |
| Downloadable without credentials | Yes — HF public, `gated: false` |
| Commercial use | **ALLOWED** (CC BY 4.0) |

## 5. SROIE

| Field | Value |
| --- | --- |
| Official source | https://rrc.cvc.uab.es/?ch=13 (ICDAR 2019 Robust Reading Challenge on Scanned Receipts OCR and Information Extraction) |
| Widely used mirror | https://github.com/zzzDavid/ICDAR-2019-SROIE |
| Maintainer | ICDAR / RRC challenge organisers (official); mirror maintained by `zzzDavid` and co-authors named in its LICENSE |
| Licence | `UNVERIFIED` at the official source — no licence or terms page was found on the RRC pages I fetched (`?ch=13`, `?ch=13&com=downloads`). The mirror's own `LICENSE` is **MIT** (1,097 bytes, `Copyright (c) 2019 Niansong Zhang, Songyi Yang, Shegjie Xiu`) and covers only that repository's packaging, not the underlying ICDAR data. |
| Published count `CLAIMED` | 1,000 scanned receipt images; "trainval" 600 + "test" 400 (mirror README). The official split is `UNVERIFIED`. |
| Observed listing `LISTING_OBSERVED` | Mirror repo root: 12 entries — dirs `Media`, `data`, `scripts`, `task1`, `task1_revamp`, `task2`, `task3`, `task3_revamp`; files `.gitignore` 2,074 B, `LICENSE` 1,097 B, `README.md` 5,531 B, `environment.yml` 146 B. `data/` contains dirs `box`, `img`, `key` (per-file counts not enumerated). |
| Formats | JPG images; `box/*.txt` (8 coordinates + transcript per line, ICDAR-2015 style); `key/*.json` with `company`, `address`, `date`, `total` |
| Languages | English |
| Known limitations | Receipts only; 4 key fields; mirror README states the original release "has a few mistakes" corrected by `scripts/check_data.py`; official download sits behind the RRC account system |
| Downloadable without credentials | **No, not officially.** RRC downloads page states verbatim: *"You will need to register to get access to the download section."* (`https://rrc.cvc.uab.es/?ch=13&com=downloads`, HTTP 200) |
| Commercial use | `UNKNOWN` — no rights statement from the data owner was found |

## 6. XFUND

| Field | Value |
| --- | --- |
| Official source | https://github.com/doc-analysis/XFUND |
| Data host | GitHub release `v1.0`: https://github.com/doc-analysis/XFUND/releases/tag/v1.0 |
| Maintainer | `doc-analysis` GitHub organisation (affiliation not stated in the repository) |
| Licence | **`UNVERIFIED`** — the repository contains exactly one file, `README.md` (7,831 bytes, `LISTING_OBSERVED` via contents API), and `LICENSE` returns HTTP 404. The README contains no licence statement. GitHub API reports no licence object. |
| Published count `CLAIMED` | 7 languages (zh, ja, es, fr, it, de, pt) with per-language train/test entity counts, e.g. ZH training 7,411 / testing 2,332 entities. **Document counts are not given** → `UNVERIFIED`. |
| Observed `LISTING_OBSERVED` | Release `v1.0` (published 2021-05-31T19:30:00Z) has **28 assets** = 7 languages x (train.zip, train.json, val.zip, val.json); total **1,407,707,170 bytes** (1.31 GiB). Examples: `zh.train.zip` 206,389,536 B / 15,515 downloads; `zh.val.zip` 69,217,820 B; `de.train.zip` 203,929,222 B. |
| Formats | ZIP of page images + JSON (FUNSD-style `form` array of words with `box`, `text`, `label`, `linking`) |
| Languages | Chinese, Japanese, Spanish, French, Italian, German, Portuguese |
| Annotation structure | Semantic entity labels {header, question, answer, other} + relations; FUNSD-compatible |
| Known limitations | Forms only (no invoices/ledgers); licence status unknown, so redistribution/training rights cannot be established |
| Downloadable without credentials | Yes — GitHub release assets are public and direct |
| Commercial use | `UNKNOWN` (no licence) |

## 7. FUNSD

| Field | Value |
| --- | --- |
| Official source | https://guillaumejaume.github.io/FUNSD/ |
| Paper | https://arxiv.org/pdf/1905.13538.pdf (linked from the site) |
| Maintainer | Guillaume Jaume (site: "Modified by Guillaume Jaume"); authors G. Jaume, H. K. Ekenel, J. Thiran |
| Licence | **`UNVERIFIED`** — the site navigation contains a `License` item but no licence text or link is present in the served HTML (no `creativecommons` string anywhere; nav resolves to `/FUNSD/`, `/FUNSD/description`, `/FUNSD/download`, `/FUNSD/work`, `/FUNSD/contact`). The GitHub repo `guillaumejaume/FUNSD` is the **website only** (description "A port of the Airspace theme by ThemeFisher to Jekyll", size 23,718 KB) and GitHub API reports `license: {"key":"other","spdx_id":"NOASSERTION"}`. |
| Published count `CLAIMED` | 199 fully annotated forms, 31,485 words, 9,707 semantic entities, 5,304 relations |
| Observed `LISTING_OBSERVED` | Site pages only; **no dataset archive listing observed**. `https://guillaumejaume.github.io/FUNSD/download/` (HTTP 200) says: *"Hit the download button and have fun(SD)! Please take the time to read the license before downloading the FUNSD dataset."* followed by an HTML-commented line `EMPTY LINK FOR NOW... dataset available not before 20th of May.` |
| Formats | Scanned form images + JSON annotations |
| Languages | English |
| Annotation structure | Word-level boxes, 4 semantic entity classes (question, answer, header, other), 5,304 relations |
| Known limitations | 199 noisy scanned forms; no official machine-readable download link observed on the primary site; licence not published |
| Downloadable without credentials | `UNVERIFIED` — no working official link was observed; third-party mirrors exist but are not primary |
| Commercial use | `UNKNOWN` |

## 8. CUAD

| Field | Value |
| --- | --- |
| Official source | https://www.atticusprojectai.org/cuad/ |
| Repo | https://github.com/TheAtticusProject/cuad |
| HF | https://huggingface.co/datasets/theatticusproject/cuad (and `cuad-qa`) |
| Paper | https://arxiv.org/abs/2103.06268 (NeurIPS 2021 Datasets & Benchmarks) |
| Maintainer | The Atticus Project, Inc. |
| Licence | **CC BY 4.0** — site badge/attribute `CC BY 4.0`; HF cardData `license: cc-by-4.0`. Note the GitHub repository itself reports **no licence** (`license: null`), so the licence evidence is the site + dataset card. |
| Published count `CLAIMED` | "13,000+ labels in 510 commercial legal contracts … 41 types of legal clauses" |
| Observed `LISTING_OBSERVED` | GitHub root: **9 entries** — `data.zip` 18,309,308 B, `train.py` 36,664 B, `utils.py` 24,502 B, `category_descriptions.csv` 8,987 B, `evaluate.py` 7,132 B, `scrape.py` 5,480 B, `run.sh` 668 B, `readme.md` 2,140 B, `contract_review.png` 324,025 B. HF: `CUAD_v1/` directory, `usedStorage` 464,307,856 B, 38,149 downloads, `gated: false`. |
| Formats | PDF contracts inside `data.zip`; JSON/CSV annotations; HF exposes `text` |
| Languages | English |
| Annotation structure | 41 clause categories, per-clause answer spans, start/end positions, `category_descriptions.csv` |
| Known limitations | US commercial contracts (M&A oriented); clause extraction only — no accounting figures; site: use is "subject to our privacy policy and disclaimer" |
| Downloadable without credentials | Yes — GitHub `data.zip` direct; HF `gated: false` |
| Commercial use | **ALLOWED** (CC BY 4.0) |

## 9. ContractNLI

| Field | Value |
| --- | --- |
| Official source | https://stanfordnlp.github.io/contract-nli/ |
| Repo | https://github.com/stanfordnlp/contract-nli (branch `gh-pages`) |
| Paper | https://aclanthology.org/2021.findings-emnlp.164/ |
| Maintainer | Stanford NLP; site contact `koreeda@stanford.edu` |
| Licence | **CC-BY-4.0** — GitHub API licence object `{"key":"cc-by-4.0","spdx_id":"CC-BY-4.0"}`; repo `LICENSE` 18,656 bytes; the site links `/contract-nli/LICENSE` |
| Published count `CLAIMED` | *"We have 17 hypotheses annotated on 607 non-disclosure agreements (NDAs)."* |
| Observed `LISTING_OBSERVED` | Repo contents: `LICENSE` 18,656 B, `index.md` 10,914 B, `README.md` 160 B, `_config.yml` 46 B, `.gitignore` 663 B, `_layouts/` dir, `resources/` dir. The archive is `resources/contract-nli.zip` (its byte size was not retrieved → `UNVERIFIED`). |
| Formats | JSON (`documents[]` with `id`, `file_name`, `text`, spans) + PDF contracts |
| Languages | English |
| Annotation structure | 17 fixed hypotheses x 607 contracts; labels entailment / contradiction / neutral + evidence spans |
| Known limitations | NDAs only; label distribution imbalanced; "training data being scarce" (site) |
| Downloadable without credentials | Yes — direct zip link on the public site |
| Commercial use | **ALLOWED** (CC BY 4.0) |

## 10. FinQA

| Field | Value |
| --- | --- |
| Official source | https://finqasite.github.io/ |
| Repo | https://github.com/czyssrs/FinQA |
| Paper | https://arxiv.org/abs/2109.00122 (EMNLP 2021) |
| Maintainer | `czyssrs` (paper authors); site states data/code are in GitHub |
| Licence | **MIT** — GitHub API licence `{"key":"mit","spdx_id":"MIT"}` on `czyssrs/FinQA` |
| Published count `CLAIMED` | "2.8k financial reports for 8k Q&A pairs" (site); the exact split counts are not stated on the pages I fetched → `UNVERIFIED` |
| Observed `LISTING_OBSERVED` | `dataset/` = **4 files**: `train.json` 78,216,616 B, `test.json` 14,395,143 B, `dev.json` 10,954,658 B, `private_test.json` 5,597,114 B → **109,163,531 bytes** (104.1 MiB) |
| Formats | JSON: pre-text, post-text, table (nested list), question, gold answer, `qa` program, `gold_inds` supporting facts |
| Languages | English |
| Annotation structure | Fully annotated reasoning programs (arithmetic over table/text cells) + supporting facts; public test has gold answers, `private_test.json` does not (leaderboard evaluation) |
| Known limitations | Report-level QA, not transaction-level accounting; README documents a historical label-leak bug fixed 05/04/2022 — older baseline numbers are inflated |
| Downloadable without credentials | Yes — files are in the public repo |
| Commercial use | **ALLOWED** (MIT) |

## 11. TAT-QA

| Field | Value |
| --- | --- |
| Official source | https://github.com/NExTplusplus/TAT-QA |
| Repo licence file | `LICENSE` 1,068 B; GitHub API `{"key":"mit","spdx_id":"MIT"}` |
| Maintainer | `NExTplusplus` GitHub organisation (affiliation not asserted here) |
| Licence | **MIT** |
| Published count `CLAIMED` | Repo description: "contains 16,552 questions associated with 2,757 hybrid contexts from real-world financial reports" |
| Observed `LISTING_OBSERVED` | `dataset_raw/` = **4 files**: `tatqa_dataset_train.json` 12,845,647 B, `tatqa_dataset_test_gold.json` 2,167,546 B, `tatqa_dataset_dev.json` 1,637,431 B, `tatqa_dataset_test.json` 1,146,306 B → **17,796,930 bytes** (17.0 MiB). Root listing also has `tatqa_eval.py`, `tatqa_metric.py`, `sample_prediction.json` 163,005 B, `dataset_tagop/`, `tag_op/`. |
| Formats | JSON (table + paragraphs + question + answer + `answer_from` + derived numeric spans); tag-op intermediate format |
| Languages | English |
| Annotation structure | Answer type (span / multi-span / arithmetic), scale, derivation steps; `dataset_tagop` holds tagging/operation supervision |
| Known limitations | Hybrid table+text QA over financial reports; not invoice- or ledger-level; no Chinese content |
| Downloadable without credentials | Yes — public repo |
| Commercial use | **ALLOWED** (MIT) |

## 12. FinanceBench

| Field | Value |
| --- | --- |
| Official source | https://huggingface.co/datasets/PatronusAI/financebench |
| Repo | https://github.com/patronus-ai/financebench (PDFs at `/pdfs`) |
| Paper | https://arxiv.org/abs/2311.11944 |
| Maintainer | Patronus AI (`PatronusAI`) |
| Licence | **CC BY-NC 4.0** — HF `cardData: {"license":"cc-by-nc-4.0"}` and tag `license:cc-by-nc-4.0` |
| Published count `CLAIMED` | "10,231 questions about publicly traded companies" total; the public release is "an open source sample of 150 annotated examples" |
| Observed `LISTING_OBSERVED` | HF `tree/main` = **3 files**: `financebench_merged.jsonl` **958,087 B**, `README.md` 1,412 B, `.gitattributes` 2,307 B; API `usedStorage` 6,077,635 B; 6,945 downloads; `gated: false`. Repo root lists `/data/` JSONL files (`financebench_open_source.jsonl`, plus closed-source split) — the repo file listing itself was not enumerated. |
| Formats | JSONL (`financebench_id`, `question`, `answer`, `dataset_subset_label` = OPEN_SOURCE/CLOSED_SOURCE, `evidence[]`, `justification`); PDFs in repo |
| Languages | English |
| Annotation structure | Question, gold answer, evidence list, justification, company/doc metadata, `dataset_subset_label` |
| Known limitations | Only 150 of 10,231 questions are public; the rest is not downloadable: README says *"To evaluate your models on the full FinanceBench dataset … you can email us at contact@patronus.ai"*; NC licence forbids commercial use |
| Downloadable without credentials | **Partially** — the 150-case sample yes; the full benchmark no (e-mail request) |
| Commercial use | **RESTRICTED** (CC BY-NC 4.0) |

## 13. FinEval

| Field | Value |
| --- | --- |
| Official source | https://github.com/SUFE-AIFLM-Lab/FinEval |
| HF | https://huggingface.co/datasets/SUFE-AIFLM-Lab/FinEval |
| Paper | https://arxiv.org/abs/2308.09975 |
| Maintainer | `SUFE-AIFLM-Lab` GitHub organisation |
| Licence — **CONFLICT** | GitHub repo: **Apache License 2.0** (`LICENSE` 11,357 bytes in repo listing; API `spdx_id: Apache-2.0`; README badge `License-Apache--2.0`). Hugging Face dataset card: **CC BY-NC-SA 4.0** (`cardData.license = "cc-by-nc-sa-4.0"`, tag `license:cc-by-nc-sa-4.0`). The two primary sources disagree; the stricter (NC-SA) must govern any reuse. |
| Published count `CLAIMED` | Paper abstract: **8,351 questions** = 4,661 academic multiple-choice over 34 subjects + 1,434 industry + 1,640 security + 616 agent. Current README claims "over 26,000 question types" for the newer release (v2) — the two numbers describe different versions. |
| Observed `LISTING_OBSERVED` | HF `tree/main` = **4 files**: `FinEval.zip` **507,039 B**, `FinEvalLogo.jpg` 11,779 B, `README.md` 5,585 B, `.gitattributes` 2,307 B; `usedStorage` 1,025,898 B; 755 downloads; `gated: false`. GitHub repo has `data-v2/`, `multimodeldata/`, `code/`, `docs/`. |
| Formats | Zipped JSON question banks (multiple-choice); HF ships a single zip |
| Languages | Chinese |
| Annotation structure | Multiple-choice question + options + answer key; subject/category labels |
| Known limitations | Exam-style knowledge recall, not document grounding; answers are date-sensitive; licence ambiguity between code and data hosts |
| Downloadable without credentials | Yes — HF public zip and GitHub `data-v2/` |
| Commercial use | **RESTRICTED** (HF NC-SA); the Apache-2.0 code licence does not clearly extend to the question bank |

## 14. CFinBench

| Field | Value |
| --- | --- |
| Official source | https://cfinbench.github.io/ |
| Code repo | https://github.com/yanbinwei/CFinBench-Eval |
| Maintainer | `yanbinwei` GitHub account (affiliation `UNVERIFIED`) |
| Licence (code) | **Apache License 2.0** — `LICENSE` 11,357 B in repo listing; README badge `License-Apache--2.0` linking to that file |
| Licence (dataset) | **`UNVERIFIED` / no statement** — the project site publishes no licence section; the data is a Google Drive link with no accompanying terms |
| Published count `CLAIMED` | "99,100 questions spanning 43 second-level categories with 3 question types" across 4 first-level categories (Financial Subject, Financial Qualification, Financial Practice, Financial Law) |
| Observed download path | Site links the dataset to `https://drive.google.com/file/d/1f80Od4j-N2uWDwNag0EfQoDFcoCsf3NQ/view?usp=sharing` (Google Drive single file, no form). The Drive file listing was **not** fetched → size/count `UNVERIFIED`. |
| Formats | `UNVERIFIED` — no file listing observed |
| Languages | Chinese |
| Annotation structure | Single-choice / multiple-choice / judgment items with answers; category taxonomy of 4 + 43 categories |
| Known limitations | Pure knowledge-exam benchmark (multiple choice), no documents; licence of the question bank is unstated; distribution through an anonymous Google Drive file is not a durable citation target |
| Downloadable without credentials | Yes (public Drive link), but no integrity metadata |
| Commercial use | `UNKNOWN` (no data licence) |

## 15. SEC EDGAR

| Field | Value |
| --- | --- |
| Official source | https://www.sec.gov/search-filings/edgar-application-programming-interfaces |
| Related | https://www.sec.gov/os/webmaster-faq ; https://data.sec.gov/ |
| Maintainer | U.S. Securities and Exchange Commission |
| Licence / reuse clause (quoted verbatim) | *"Information presented on sec.gov is considered public information and may be copied or further distributed by users of the web site without the SEC's permission. Please consider appropriate citation to the SEC as the source."* — https://www.sec.gov/about/privacy-information, section `Website Dissemination` |
| Access conditions (quoted) | *"Note that our current maximum access rate is 10 requests per second. This is carefully monitored to preserve equitable access for all users."* and *"Please declare your user agent in request headers"* — https://www.sec.gov/os/webmaster-faq |
| Bulk / API | *"In addition, a bulk ZIP file is available to download all the JSON structures for an API. This ZIP file is updated and republished nightly at approximately 3:00 a.m. ET."*; endpoints `data.sec.gov/submissions/`, `/api/xbrl/companyconcept/`, `/api/xbrl/companyfacts/`, `/api/xbrl/frames/` |
| Observed download `LISTING_OBSERVED` | `https://data.sec.gov/submissions/CIK0000320193.json` → **HTTP 200, 164,938 bytes** JSON (Apple Inc. submission history). The same request without a browser user-agent returned **HTTP 403** — a declared UA is practically required. |
| Published count | Open-ended corpus: all EDGAR filers, all filings since 1993/2001 (per-API XBRL coverage). Not a fixed dataset size. |
| Formats | JSON REST APIs, XBRL (US-GAAP/IFRS taxonomies, inline XBRL), EDGAR full-index, bulk ZIP archives, HTML/PDF filings |
| Languages | English |
| Annotation structure | Filing metadata (`cik`, `form`, `filingDate`, `accessionNumber`, `primaryDocument`), XBRL facts with taxonomy tag, unit, period, value, `accn`, `fy`, `fp`, `form`, `filed` |
| Known limitations | US issuers only; published reports, not private ledgers or invoices; 10 req/s ceiling; XBRL facts vary by filer taxonomy extensions; no Chinese A-share coverage |
| Commercial use | **ALLOWED** (explicit SEC statement above) |

## 16. CNINFO (巨潮资讯网)

| Field | Value |
| --- | --- |
| Official source | https://www.cninfo.com.cn/ |
| Maintainer | `UNVERIFIED` — the portal's operator/terms page was not located in the fetched content (footer links observed were `webapi.cninfo.com.cn/#/enDataServices`, SZSE SSO login, `vote.sseinfo.com/bizRules`) |
| Licence / terms | **`UNVERIFIED`** — no copyright/licence/terms page was found or fetched. The portal exposes login/registration and a `数据API` / `数据商城` (data marketplace) entry, suggesting separate commercial data products, but no terms text was retrieved. |
| Published count | Not a fixed dataset: announcement/disclosure portal for listed companies |
| Observed access `LISTING_OBSERVED` | `POST http://www.cninfo.com.cn/new/hisAnnouncement/query` with a plain form body (`stock=000001,gssz0000001`, January 2024) returned **HTTP 200 JSON** *without credentials*: `totalAnnouncement: 3`, records including `announcementTitle: "关联交易公告"`, `adjunctUrl: "finalpage/2024-01-23/1218968511.PDF"`, `adjunctSize: 156`, `adjunctType: "PDF"`. Following the path, `http://static.cninfo.com.cn/finalpage/2024-01-23/1218968511.PDF` returned **HTTP 200, 158,287 bytes, `Content-Type: application/pdf`**. |
| Formats | PDF announcements via JSON query API; the HTML portal is a JS application |
| Languages | Chinese |
| Annotation structure | None — raw disclosure documents; metadata fields only (`secCode`, `secName`, `announcementTitle`, `announcementTime` as epoch ms, `adjunctUrl`, `adjunctSize`, `columnId`) |
| Known limitations | Document portal, not an annotated dataset; no stable public API contract documented in the fetched pages; reuse rights unstated; announcements are statutory disclosures, not transaction ledgers |
| Commercial use | `UNKNOWN` |

## 17. ADDITIONAL — DocVQA

| Field | Value |
| --- | --- |
| Official source | https://rrc.cvc.uab.es/?ch=17 |
| Paper | https://arxiv.org/abs/2007.00398 |
| Maintainer | RRC / DocVQA challenge organisers |
| Licence | **`UNVERIFIED`** — the downloads page exposes no licence text without an account; it states verbatim: *"You will need to register to get access to the download section. Registering is a one-step process and is only meant as an expression of interest, it does not imply participation in any of the tasks."* |
| Published count `CLAIMED` | Paper abstract: "50,000 questions defined on 12,000+ document images" |
| Observed | No file listing obtainable without registration → `download_observed: false` |
| Formats | Document images + JSON question/answer annotations (per the challenge tasks) |
| Languages | English |
| Annotation structure | Single-page VQA (Task 1), document-collection VQA (Task 2), and later multi-page MP-DocVQA; answers are free text or extractive spans |
| Known limitations | Registration-gated; document images are forms/reports, not Chinese financial documents |
| Commercial use | `UNKNOWN` |

## 18. ADDITIONAL — CDLA (Chinese Document Layout Analysis)

| Field | Value |
| --- | --- |
| Official source | https://github.com/buptlihang/CDLA |
| Maintainer | `buptlihang` GitHub account (BUPT-affiliated name; affiliation not asserted) |
| Licence | **`UNVERIFIED`** — GitHub API returns `license: null`; the Chinese README contains no licence section |
| Published count `CLAIMED` | "共包含5000张训练集和1000张验证集" (5,000 training + 1,000 validation images), 10 labels: Text, Title, Figure, Figure caption, Table, Table caption, Header, Footer, Reference, Equation |
| Observed download path | Baidu NetDisk `https://pan.baidu.com/s/1449mhds2ze5JLk-88yKVAA` (code `tp0d`) and Google Drive `https://drive.google.com/file/d/14SUsp_TG8OPdK0VthRXBcAbYzIBjSNLm/view?usp=sharing`. Neither listing was fetched (Baidu requires an account) → size `UNVERIFIED` |
| Formats | Page images + per-image labelme JSON (`shapes[]` with `label`, `points` polygon, `shape_type`, `imageHeight`, `imageWidth`) |
| Languages | Chinese |
| Annotation structure | Polygon layout regions, 10 classes, labelme-compatible |
| Known limitations | Layout only (no key-value extraction, no amounts); academic-paper domain rather than invoices; no licence means redistribution rights are undefined |
| Commercial use | `UNKNOWN` |

## 19. ADDITIONAL — CFBenchmark (Chinese Financial Assistant Benchmark)

| Field | Value |
| --- | --- |
| Official source | https://github.com/TongjiFinLab/CFBenchmark |
| HF | https://huggingface.co/datasets/TongjiFinLab/CFBenchmark |
| Paper | https://arxiv.org/abs/2311.05812 |
| Maintainer | `TongjiFinLab` GitHub organisation |
| Licence | **Apache License 2.0** — GitHub API `{"key":"apache-2.0"}`, README badge `License-Apache--2.0`, and HF `cardData.license: "apache-2.0"` + tag `license:apache-2.0`. Code and data hosts agree here. |
| Published count | `UNVERIFIED` — the README does not state a question count on the portions fetched |
| Observed `LISTING_OBSERVED` | HF `tree/main` = **43 sibling entries** (dirs `CFBenchmark/`, `codes/`, `fewshot/`, `imgs/`; files `README.md` 13,999 B, `README-CN.md` 12,779 B, `labels_info.pkl` 5,965 B, `requirements.txt` 103 B, `.gitattributes` 2,307 B); `usedStorage` **29,708,545 B**; 648 downloads. Repo root has `LICENSE` 11,357 B, `configs/`, `docs/`, `opencompass/`, `tools/`. |
| Formats | Text/JSON task data (HF `format:text`), pkl label map, OpenCompass configs |
| Languages | Chinese content; note the HF tag says `language:en` (tag and content appear inconsistent — recorded as observed metadata) |
| Annotation structure | Task prompts with reference answers across financial NLP tasks (classification/summarisation/generation) |
| Known limitations | Assistant-style financial NLP tasks, not document extraction; benchmark is thin (n<1K per HF size tag) |
| Commercial use | **ALLOWED** (Apache-2.0 on both hosts) |

## 20. ADDITIONAL — FinBen

| Field | Value |
| --- | --- |
| Official source | https://github.com/The-FinAI/FinBen |
| Data | HF collection `TheFinAI/finben-and-pixiu-english-financial-evaluation` |
| Paper | https://arxiv.org/abs/2402.12659 |
| Maintainer | The FinAI (`The-FinAI`) |
| Licence | **MIT** for the harness — GitHub API `{"key":"mit"}`, README badge `License-MIT` linking `LICENSE`. The constituent datasets live in separate HF repositories under their own licences, which were **not** individually audited here → per-dataset rights `UNVERIFIED`. |
| Published count | `UNVERIFIED` — repository describes "a wide range of tasks covering … financial document analysis, quantitative reasoning, and domain-specific language understanding" without a verified task count in the fetched text |
| Observed | Repository `size` 26 KB (code/harness only; no data files). No data listing observed. |
| Formats | `lm-eval` task configs; underlying datasets in HF parquet/JSON |
| Languages | English (collection name states "english-financial-evaluation") |
| Annotation structure | Inherited from constituent datasets; harness-standardised metrics |
| Known limitations | Aggregator, not a single licensed corpus — a licence audit of each member dataset is still required before any use |
| Commercial use | **ALLOWED for the MIT harness**; `UNKNOWN` for the aggregated data |

## 21. Cross-cutting observations

1. **Hugging Face cards and GitHub repositories disagree on licence for at least two projects.** FinEval is Apache-2.0 in the repository and CC BY-NC-SA 4.0 on the dataset card; OmniDocBench is Apache-2.0 in the repository but "research purposes only, not for commercial use" in the README, with **no** licence tag on the Hugging Face page.
2. **A missing LICENSE file is common and cannot be read as permission.** XFUND ships no licence file at all (repository contains only `README.md`); FUNSD publishes a `License` navigation item with no licence text; CDLA has `license: null`; the CUAD GitHub repo has no licence even though the site and dataset card say CC BY 4.0.
3. **Two of the sixteen mandatory sources are credential-gated**: SROIE and DocVQA both state "You will need to register to get access to the download section." FinanceBench is partially gated: 150 of 10,231 questions are public, the remainder requires e-mail contact.
4. **Only two of the twenty are explicitly non-commercial on the dataset itself**: SCID (CC BY-NC-SA 4.0, quoted) and FinanceBench (CC BY-NC 4.0). FinEval becomes a third if the Hugging Face card governs.
5. **Chinese coverage is thin at the transaction level.** The Chinese assets found are SCID (six invoice types, NC), CDLA (layout only), CFinBench and FinEval (exam questions), CFBenchmark (NLP tasks), and CNINFO (raw announcements). None provides invoice-to-ledger reconciliation pairs, so JT01–JT08 transaction-level truth cannot be sourced from these public corpora alone.

## 22. Mandatory-candidate status summary

| # | Dataset | Licence status | Commercial | Download observed |
| --- | --- | --- | --- | --- |
| 1 | OmniDocBench | Apache-2.0 (repo) + research-only (data) | RESTRICTED | true |
| 2 | FATURA | CC-BY-4.0 | ALLOWED | true |
| 3 | SCID | CC BY-NC-SA 4.0 | RESTRICTED | partial |
| 4 | CORD | CC BY 4.0 | ALLOWED | true |
| 5 | SROIE | UNVERIFIED (MIT on mirror only) | UNKNOWN | false |
| 6 | XFUND | UNVERIFIED (no LICENSE file) | UNKNOWN | true |
| 7 | FUNSD | UNVERIFIED (no licence text) | UNKNOWN | false |
| 8 | CUAD | CC BY 4.0 | ALLOWED | true |
| 9 | ContractNLI | CC-BY-4.0 | ALLOWED | true |
| 10 | FinQA | MIT | ALLOWED | true |
| 11 | TAT-QA | MIT | ALLOWED | true |
| 12 | FinanceBench | CC BY-NC 4.0 | RESTRICTED | partial |
| 13 | FinEval | Apache-2.0 (repo) vs CC BY-NC-SA 4.0 (HF) | RESTRICTED | true |
| 14 | CFinBench | Apache-2.0 (code only; data unstated) | UNKNOWN | false |
| 15 | SEC EDGAR | Public information, explicit reuse grant | ALLOWED | true |
| 16 | CNINFO | UNVERIFIED (no terms found) | UNKNOWN | true |
| 17 | DocVQA (additional) | UNVERIFIED (registration-gated) | UNKNOWN | false |
| 18 | CDLA (additional) | UNVERIFIED (no licence) | UNKNOWN | false |
| 19 | CFBenchmark (additional) | Apache-2.0 | ALLOWED | true |
| 20 | FinBen (additional) | MIT (harness); data per member dataset | UNKNOWN | false |

## 23. Machine-readable index

```json
[
  {
    "id": "omnidocbench",
    "name": "OmniDocBench",
    "source_url": "https://github.com/opendatalab/OmniDocBench",
    "primary_evidence_urls": [
      "https://raw.githubusercontent.com/opendatalab/OmniDocBench/main/README.md",
      "https://raw.githubusercontent.com/opendatalab/OmniDocBench/main/LICENSE",
      "https://huggingface.co/api/datasets/opendatalab/OmniDocBench",
      "https://huggingface.co/api/datasets/opendatalab/OmniDocBench/tree/main"
    ],
    "license": "Apache-2.0 (repository code); dataset README states 'for research purposes only and not for commercial use'",
    "license_verified": true,
    "commercial_use": "RESTRICTED",
    "published_count": "1651 PDF pages (CLAIMED)",
    "observed_file_count": 1662,
    "size_bytes_if_known": 3290943814,
    "formats": [
      "pdf",
      "json"
    ],
    "languages": [
      "zh",
      "en"
    ],
    "task_mapping": [
      "layout",
      "table",
      "reading-order",
      "formula",
      "OCR"
    ],
    "notes": "HF page has no licence tag (cardData empty). HF root listing 12 entries; OmniDocBench.json = 42,208,096 B. downloads 51,212.",
    "download_observed": true
  },
  {
    "id": "fatura",
    "name": "FATURA",
    "source_url": "https://zenodo.org/records/8261508",
    "primary_evidence_urls": [
      "https://zenodo.org/api/records/8261508",
      "https://arxiv.org/abs/2311.11856"
    ],
    "license": "CC-BY-4.0",
    "license_verified": true,
    "commercial_use": "ALLOWED",
    "published_count": "10000 images / 50 layouts / 24 classes (CLAIMED)",
    "observed_file_count": 1,
    "size_bytes_if_known": 363504027,
    "formats": [
      "jpg",
      "json"
    ],
    "languages": [],
    "task_mapping": [
      "invoice-layout",
      "key-information-extraction"
    ],
    "notes": "Single archive FATURA.zip; open access; no GitHub repo found.",
    "download_observed": true
  },
  {
    "id": "scid",
    "name": "SCID",
    "source_url": "https://davar-lab.github.io/dataset/scid.html",
    "primary_evidence_urls": [
      "https://davar-lab.github.io/dataset/scid.html",
      "https://drive.ticklink.com/disk/fileDownload?link=mVD3EthW&"
    ],
    "license": "CC BY-NC-SA 4.0",
    "license_verified": true,
    "commercial_use": "RESTRICTED",
    "published_count": "6 invoice types; image count UNVERIFIED",
    "observed_file_count": null,
    "size_bytes_if_known": null,
    "formats": [
      "jpg",
      "json"
    ],
    "languages": [
      "zh"
    ],
    "task_mapping": [
      "invoice-key-information-extraction",
      "OCR"
    ],
    "notes": "Quoted: 'The public annotations belong to Hikvision Resarch Institute and are licensed under the Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International License.' Share link + access code az49; landing page HTTP 200 (473,385 B); archive not downloaded.",
    "download_observed": false
  },
  {
    "id": "cord",
    "name": "CORD",
    "source_url": "https://github.com/clovaai/cord",
    "primary_evidence_urls": [
      "https://raw.githubusercontent.com/clovaai/cord/master/README.md",
      "https://api.github.com/repos/clovaai/cord/contents/",
      "https://huggingface.co/datasets/naver-clova-ix/cord-v2",
      "https://huggingface.co/api/datasets/naver-clova-ix/cord-v2/tree/main/data"
    ],
    "license": "CC BY 4.0",
    "license_verified": true,
    "commercial_use": "ALLOWED",
    "published_count": "11000+ receipts collected; 1000 released (CLAIMED)",
    "observed_file_count": 6,
    "size_bytes_if_known": 2307284272,
    "formats": [
      "parquet",
      "jpg",
      "json"
    ],
    "languages": [
      "id"
    ],
    "task_mapping": [
      "receipt-parsing",
      "OCR",
      "key-information-extraction"
    ],
    "notes": "HF cord-v2: 6 parquet files summed to 2,307,284,272 B; gated false.",
    "download_observed": true
  },
  {
    "id": "sroie",
    "name": "SROIE",
    "source_url": "https://rrc.cvc.uab.es/?ch=13",
    "primary_evidence_urls": [
      "https://rrc.cvc.uab.es/?ch=13",
      "https://rrc.cvc.uab.es/?ch=13&com=downloads",
      "https://github.com/zzzDavid/ICDAR-2019-SROIE"
    ],
    "license": "UNVERIFIED",
    "license_verified": false,
    "commercial_use": "UNKNOWN",
    "published_count": "1000 receipts (CLAIMED, mirror README); official split UNVERIFIED",
    "observed_file_count": 12,
    "size_bytes_if_known": null,
    "formats": [
      "jpg",
      "txt",
      "json"
    ],
    "languages": [
      "en"
    ],
    "task_mapping": [
      "receipt-OCR",
      "key-information-extraction"
    ],
    "notes": "Official downloads require registration. Mirror LICENSE is MIT (covers mirror repo only).",
    "download_observed": false
  },
  {
    "id": "xfund",
    "name": "XFUND",
    "source_url": "https://github.com/doc-analysis/XFUND",
    "primary_evidence_urls": [
      "https://raw.githubusercontent.com/doc-analysis/XFUND/master/README.md",
      "https://api.github.com/repos/doc-analysis/XFUND/contents/",
      "https://api.github.com/repos/doc-analysis/XFUND/releases"
    ],
    "license": "UNVERIFIED (no LICENSE file in repository)",
    "license_verified": false,
    "commercial_use": "UNKNOWN",
    "published_count": "7 languages; per-language entity counts (CLAIMED); document counts not published",
    "observed_file_count": 28,
    "size_bytes_if_known": 1407707170,
    "formats": [
      "zip",
      "json"
    ],
    "languages": [
      "zh",
      "ja",
      "es",
      "fr",
      "it",
      "de",
      "pt"
    ],
    "task_mapping": [
      "form-understanding",
      "key-value-extraction"
    ],
    "notes": "Release v1.0: 28 assets, 1,407,707,170 B total. Repository contains only README.md.",
    "download_observed": true
  },
  {
    "id": "funsd",
    "name": "FUNSD",
    "source_url": "https://guillaumejaume.github.io/FUNSD/",
    "primary_evidence_urls": [
      "https://guillaumejaume.github.io/FUNSD/",
      "https://guillaumejaume.github.io/FUNSD/download/",
      "https://api.github.com/repos/guillaumejaume/FUNSD"
    ],
    "license": "UNVERIFIED (no licence text published)",
    "license_verified": false,
    "commercial_use": "UNKNOWN",
    "published_count": "199 forms / 31485 words / 9707 entities / 5304 relations (CLAIMED)",
    "observed_file_count": null,
    "size_bytes_if_known": null,
    "formats": [
      "jpg",
      "json"
    ],
    "languages": [
      "en"
    ],
    "task_mapping": [
      "form-understanding",
      "key-information-extraction"
    ],
    "notes": "Download page shows an HTML-commented 'EMPTY LINK FOR NOW'. GitHub repo is the website only (license NOASSERTION).",
    "download_observed": false
  },
  {
    "id": "cuad",
    "name": "CUAD",
    "source_url": "https://www.atticusprojectai.org/cuad/",
    "primary_evidence_urls": [
      "https://www.atticusprojectai.org/cuad/",
      "https://api.github.com/repos/TheAtticusProject/cuad/contents/",
      "https://huggingface.co/api/datasets/theatticusproject/cuad"
    ],
    "license": "CC BY 4.0",
    "license_verified": true,
    "commercial_use": "ALLOWED",
    "published_count": "510 contracts / 13000+ labels / 41 clause types (CLAIMED)",
    "observed_file_count": 9,
    "size_bytes_if_known": 18309308,
    "formats": [
      "pdf",
      "json",
      "csv"
    ],
    "languages": [
      "en"
    ],
    "task_mapping": [
      "clause-extraction",
      "contract-review"
    ],
    "notes": "data.zip 18,309,308 B; HF CUAD_v1 usedStorage 464,307,856 B; GitHub repo has no license field.",
    "download_observed": true
  },
  {
    "id": "contractnli",
    "name": "ContractNLI",
    "source_url": "https://stanfordnlp.github.io/contract-nli/",
    "primary_evidence_urls": [
      "https://stanfordnlp.github.io/contract-nli/",
      "https://api.github.com/repos/stanfordnlp/contract-nli",
      "https://api.github.com/repos/stanfordnlp/contract-nli/contents/"
    ],
    "license": "CC-BY-4.0",
    "license_verified": true,
    "commercial_use": "ALLOWED",
    "published_count": "17 hypotheses x 607 NDAs (CLAIMED)",
    "observed_file_count": null,
    "size_bytes_if_known": null,
    "formats": [
      "json",
      "pdf"
    ],
    "languages": [
      "en"
    ],
    "task_mapping": [
      "document-level-NLI",
      "contract-review",
      "evidence-spans"
    ],
    "notes": "LICENSE 18,656 B in repo; archive resources/contract-nli.zip size not retrieved.",
    "download_observed": true
  },
  {
    "id": "finqa",
    "name": "FinQA",
    "source_url": "https://finqasite.github.io/",
    "primary_evidence_urls": [
      "https://finqasite.github.io/",
      "https://raw.githubusercontent.com/czyssrs/FinQA/main/README.md",
      "https://api.github.com/repos/czyssrs/FinQA/contents/dataset",
      "https://api.github.com/repos/czyssrs/FinQA"
    ],
    "license": "MIT",
    "license_verified": true,
    "commercial_use": "ALLOWED",
    "published_count": "~8k Q&A over 2.8k reports (CLAIMED)",
    "observed_file_count": 4,
    "size_bytes_if_known": 109163531,
    "formats": [
      "json"
    ],
    "languages": [
      "en"
    ],
    "task_mapping": [
      "financial-table-text-QA",
      "numerical-reasoning"
    ],
    "notes": "dataset/ 4 files summed 109,163,531 B.",
    "download_observed": true
  },
  {
    "id": "tatqa",
    "name": "TAT-QA",
    "source_url": "https://github.com/NExTplusplus/TAT-QA",
    "primary_evidence_urls": [
      "https://api.github.com/repos/NExTplusplus/TAT-QA",
      "https://api.github.com/repos/NExTplusplus/TAT-QA/contents/dataset_raw"
    ],
    "license": "MIT",
    "license_verified": true,
    "commercial_use": "ALLOWED",
    "published_count": "16552 questions over 2757 hybrid contexts (CLAIMED)",
    "observed_file_count": 4,
    "size_bytes_if_known": 17796930,
    "formats": [
      "json"
    ],
    "languages": [
      "en"
    ],
    "task_mapping": [
      "financial-table-text-QA",
      "numerical-reasoning"
    ],
    "notes": "dataset_raw/ 4 files summed 17,796,930 B.",
    "download_observed": true
  },
  {
    "id": "financebench",
    "name": "FinanceBench",
    "source_url": "https://huggingface.co/datasets/PatronusAI/financebench",
    "primary_evidence_urls": [
      "https://huggingface.co/api/datasets/PatronusAI/financebench",
      "https://huggingface.co/api/datasets/PatronusAI/financebench/tree/main",
      "https://raw.githubusercontent.com/patronus-ai/financebench/main/README.md",
      "https://arxiv.org/abs/2311.11944"
    ],
    "license": "CC BY-NC 4.0",
    "license_verified": true,
    "commercial_use": "RESTRICTED",
    "published_count": "10231 questions total; 150 public sample (CLAIMED)",
    "observed_file_count": 3,
    "size_bytes_if_known": 958087,
    "formats": [
      "jsonl",
      "pdf"
    ],
    "languages": [
      "en"
    ],
    "task_mapping": [
      "open-book-financial-QA",
      "evidence-retrieval"
    ],
    "notes": "financebench_merged.jsonl 958,087 B. Full set requires e-mail to contact@patronus.ai.",
    "download_observed": true
  },
  {
    "id": "fineval",
    "name": "FinEval",
    "source_url": "https://github.com/SUFE-AIFLM-Lab/FinEval",
    "primary_evidence_urls": [
      "https://huggingface.co/api/datasets/SUFE-AIFLM-Lab/FinEval",
      "https://huggingface.co/api/datasets/SUFE-AIFLM-Lab/FinEval/tree/main",
      "https://api.github.com/repos/SUFE-AIFLM-Lab/FinEval",
      "https://arxiv.org/abs/2308.09975"
    ],
    "license": "Apache-2.0 (repository) vs CC BY-NC-SA 4.0 (Hugging Face dataset card)",
    "license_verified": true,
    "commercial_use": "RESTRICTED",
    "published_count": "8351 questions (paper, CLAIMED); README v2 claims 26000+",
    "observed_file_count": 4,
    "size_bytes_if_known": 507039,
    "formats": [
      "zip",
      "json"
    ],
    "languages": [
      "zh"
    ],
    "task_mapping": [
      "financial-knowledge-MCQ",
      "accounting-exam"
    ],
    "notes": "Licence conflict between hosts; FinEval.zip 507,039 B on HF.",
    "download_observed": true
  },
  {
    "id": "cfinbench",
    "name": "CFinBench",
    "source_url": "https://cfinbench.github.io/",
    "primary_evidence_urls": [
      "https://cfinbench.github.io/",
      "https://raw.githubusercontent.com/yanbinwei/CFinBench-Eval/master/README.md",
      "https://api.github.com/repos/yanbinwei/CFinBench-Eval/contents/"
    ],
    "license": "Apache-2.0 (code only); dataset licence UNVERIFIED",
    "license_verified": false,
    "commercial_use": "UNKNOWN",
    "published_count": "99100 questions / 43 categories (CLAIMED)",
    "observed_file_count": null,
    "size_bytes_if_known": null,
    "formats": [],
    "languages": [
      "zh"
    ],
    "task_mapping": [
      "financial-knowledge-MCQ",
      "accounting-exam"
    ],
    "notes": "Data via Google Drive file id 1f80Od4j-N2uWDwNag0EfQoDFcoCsf3NQ; no listing fetched.",
    "download_observed": false
  },
  {
    "id": "sec-edgar",
    "name": "SEC EDGAR",
    "source_url": "https://www.sec.gov/search-filings/edgar-application-programming-interfaces",
    "primary_evidence_urls": [
      "https://www.sec.gov/search-filings/edgar-application-programming-interfaces",
      "https://www.sec.gov/os/webmaster-faq",
      "https://www.sec.gov/about/privacy-information",
      "https://data.sec.gov/submissions/CIK0000320193.json"
    ],
    "license": "Public information; SEC permits copying and further distribution",
    "license_verified": true,
    "commercial_use": "ALLOWED",
    "published_count": "Open corpus of all EDGAR filings (not a fixed count)",
    "observed_file_count": null,
    "size_bytes_if_known": 164938,
    "formats": [
      "json",
      "xbrl",
      "html",
      "pdf",
      "zip"
    ],
    "languages": [
      "en"
    ],
    "task_mapping": [
      "financial-statement-retrieval",
      "XBRL-numeric-crosscheck"
    ],
    "notes": "Quoted: 'Information presented on sec.gov is considered public information and may be copied or further distributed by users of the web site without the SEC's permission.' 10 req/s limit; UA required (403 without).",
    "download_observed": true
  },
  {
    "id": "cninfo",
    "name": "CNINFO (巨潮资讯网)",
    "source_url": "https://www.cninfo.com.cn/",
    "primary_evidence_urls": [
      "https://www.cninfo.com.cn/",
      "http://www.cninfo.com.cn/new/hisAnnouncement/query",
      "http://static.cninfo.com.cn/finalpage/2024-01-23/1218968511.PDF"
    ],
    "license": "UNVERIFIED (no terms page found)",
    "license_verified": false,
    "commercial_use": "UNKNOWN",
    "published_count": "Portal, not a fixed dataset",
    "observed_file_count": null,
    "size_bytes_if_known": 158287,
    "formats": [
      "pdf",
      "json"
    ],
    "languages": [
      "zh"
    ],
    "task_mapping": [
      "announcement-retrieval",
      "disclosure-documents"
    ],
    "notes": "POST query API returned JSON without credentials (3 announcements for 000001, Jan 2024); observed PDF 158,287 B, application/pdf.",
    "download_observed": true
  },
  {
    "id": "docvqa",
    "name": "DocVQA",
    "source_url": "https://rrc.cvc.uab.es/?ch=17",
    "primary_evidence_urls": [
      "https://rrc.cvc.uab.es/?ch=17",
      "https://rrc.cvc.uab.es/?ch=17&com=downloads",
      "https://arxiv.org/abs/2007.00398"
    ],
    "license": "UNVERIFIED (registration-gated, no terms displayed)",
    "license_verified": false,
    "commercial_use": "UNKNOWN",
    "published_count": "50000 questions on 12000+ images (paper, CLAIMED)",
    "observed_file_count": null,
    "size_bytes_if_known": null,
    "formats": [
      "jpg",
      "json"
    ],
    "languages": [
      "en"
    ],
    "task_mapping": [
      "document-VQA"
    ],
    "notes": "Downloads page: 'You will need to register to get access to the download section.'",
    "download_observed": false
  },
  {
    "id": "cdla",
    "name": "CDLA (Chinese Document Layout Analysis)",
    "source_url": "https://github.com/buptlihang/CDLA",
    "primary_evidence_urls": [
      "https://raw.githubusercontent.com/buptlihang/CDLA/master/README.md",
      "https://api.github.com/repos/buptlihang/CDLA"
    ],
    "license": "UNVERIFIED (no LICENSE; GitHub license null)",
    "license_verified": false,
    "commercial_use": "UNKNOWN",
    "published_count": "5000 train + 1000 val images (CLAIMED)",
    "observed_file_count": null,
    "size_bytes_if_known": null,
    "formats": [
      "jpg",
      "json"
    ],
    "languages": [
      "zh"
    ],
    "task_mapping": [
      "layout-analysis"
    ],
    "notes": "Baidu NetDisk (code tp0d) and Google Drive links; no listing fetched.",
    "download_observed": false
  },
  {
    "id": "cfbenchmark",
    "name": "CFBenchmark",
    "source_url": "https://github.com/TongjiFinLab/CFBenchmark",
    "primary_evidence_urls": [
      "https://api.github.com/repos/TongjiFinLab/CFBenchmark",
      "https://huggingface.co/api/datasets/TongjiFinLab/CFBenchmark",
      "https://huggingface.co/api/datasets/TongjiFinLab/CFBenchmark/tree/main"
    ],
    "license": "Apache-2.0",
    "license_verified": true,
    "commercial_use": "ALLOWED",
    "published_count": "UNVERIFIED (no count in fetched text)",
    "observed_file_count": 43,
    "size_bytes_if_known": 29708545,
    "formats": [
      "text",
      "json",
      "pkl"
    ],
    "languages": [
      "zh"
    ],
    "task_mapping": [
      "financial-NLP-tasks"
    ],
    "notes": "HF 43 siblings, usedStorage 29,708,545 B; HF language tag says en (inconsistent with content).",
    "download_observed": true
  },
  {
    "id": "finben",
    "name": "FinBen",
    "source_url": "https://github.com/The-FinAI/FinBen",
    "primary_evidence_urls": [
      "https://api.github.com/repos/The-FinAI/FinBen",
      "https://raw.githubusercontent.com/The-FinAI/FinBen/master/README.md"
    ],
    "license": "MIT (harness); constituent datasets separate",
    "license_verified": true,
    "commercial_use": "UNKNOWN",
    "published_count": "UNVERIFIED",
    "observed_file_count": null,
    "size_bytes_if_known": null,
    "formats": [
      "yaml",
      "json"
    ],
    "languages": [
      "en"
    ],
    "task_mapping": [
      "financial-benchmark-suite"
    ],
    "notes": "Repo size 26 KB (harness only); data in HF collection with per-dataset licences.",
    "download_observed": false
  }
]
```
