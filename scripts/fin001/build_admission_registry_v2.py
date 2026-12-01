"""Build the FIN01.1 A00 successor admission registry (V2) with corrected,
separated rights classification.

Inputs (committed):
  datasets/FIN001/manifests/DATASET_ADMISSION_REGISTRY.json   (V1, preserved)

Output:
  datasets/FIN001/manifests/DATASET_ADMISSION_REGISTRY_V2.json

Every rights_v2 record carries primary-source evidence: URL + verbatim quote
(+ source revision where observed). Unknown rights stay UNKNOWN. The A00
priority re-verification pass (2026-12-01) covered the eleven priority
datasets; the remaining nine carry their V1 assessment marked UNVERIFIED in
this pass. allowed_uses are NOT expanded by A00: license facts are corrected
here, and effective-use authorization is a separate A01 contract.
"""

from __future__ import annotations

import datetime
import json
import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parents[2]
V1 = REPO / "datasets" / "FIN001" / "manifests" / "DATASET_ADMISSION_REGISTRY.json"
OUT = REPO / "datasets" / "FIN001" / "manifests" / "DATASET_ADMISSION_REGISTRY_V2.json"

NOW = "2026-12-01"
METHOD_PRIMARY = ("primary-source re-verification via GitHub API (gh), project sites, "
                  "HuggingFace dataset API and paper texts; quotes verbatim")

# --------------------------------------------------------------------------- #
# A00 corrections table. Quotes are verbatim from the cited source.
# --------------------------------------------------------------------------- #
R: dict[str, dict] = {}

R["FINQA"] = {
    "code_license": {
        "code": "MIT", "confidence": "HIGH",
        "evidence_url": "https://github.com/czyssrs/FinQA/blob/main/LICENSE",
        "quote": "MIT License / Copyright (c) 2021 Zhiyu Chen",
    },
    "dataset_license": {
        "code": "CC-BY-4.0", "confidence": "HIGH",
        "evidence_url": "https://finqasite.github.io/",
        "quote": "The dataset is under a Creative Commons Attribution 4.0 International License.",
    },
    "underlying_document_rights": {
        "code": "COPYRIGHT_NOT_ADDRESSED_BY_AUTHORS", "confidence": "HIGH",
        "evidence_url": "https://arxiv.org/abs/2109.00122",
        "quote": ("We develop FinQA based on the publicly available earnings reports of S&P 500 "
                  "companies from 1999 to 2019, collected in the FinTabNet dataset (Zheng et al. (2021))."),
    },
    "commercial_use": "ALLOWED", "redistribution": "ALLOWED_WITH_ATTRIBUTION",
    "derivative_model_terms": "PERMITTED_BY_DATASET_LICENSE",
    "required_attribution": "Chen et al., FinQA: A Dataset of Numerical Reasoning over Financial Data, EMNLP 2021",
    "source_revision": "github.com/czyssrs/FinQA last push 2022-06-06; site footer (c) UCSB NLP Group",
    "verification": {"status": "PRIMARY_SOURCE_VERIFIED", "method": METHOD_PRIMARY, "checked_utc": NOW},
    "corrections": [{
        "field": "license.code", "was": "MIT", "now": "CC-BY-4.0",
        "reason": ("V1 copied the repository software LICENSE (MIT) into the dataset license field. "
                   "The dataset terms are stated separately on the project site as CC BY 4.0; the "
                   "repo itself contains no dataset license file."),
        "evidence_url": "https://finqasite.github.io/",
    }, {
        "field": "license.evidence_quote", "was": "dataset/ 4 files summed 109,163,531 B.",
        "now": "The dataset is under a Creative Commons Attribution 4.0 International License.",
        "reason": "V1 quoted a byte inventory, not a license statement.",
        "evidence_url": "https://finqasite.github.io/",
    }],
}

R["TATQA"] = {
    "code_license": {
        "code": "MIT", "confidence": "HIGH",
        "evidence_url": "https://github.com/NExTplusplus/TAT-QA/blob/main/LICENSE",
        "quote": "MIT License / Copyright (c) 2021 Fengbin Zhu",
    },
    "dataset_license": {
        "code": "CC-BY-4.0", "confidence": "HIGH",
        "evidence_url": "https://github.com/NExTplusplus/TAT-QA",
        "quote": ("The TAT-QA dataset is under the license of Creative Commons (CC BY) Attribution "
                  "4.0 International"),
        "note": ("License timeline: the initial README (commit c54088c5, 2021-05-15) said blanket "
                 "'MIT'; the explicit CC BY 4.0 dataset section was added 2024-02-14 (commit "
                 "644770eb). Confirmed on the project site and the HF card "
                 "(license: cc-by-4.0, lastModified 2024-10-11)."),
    },
    "underlying_document_rights": {
        "code": "COPYRIGHT_NOT_ADDRESSED_BY_AUTHORS", "confidence": "HIGH",
        "evidence_url": "https://arxiv.org/abs/2105.07624",
        "quote": "we extract samples from real financial reports to build a new large-scale QA dataset",
    },
    "commercial_use": "ALLOWED", "redistribution": "ALLOWED_WITH_ATTRIBUTION",
    "derivative_model_terms": "PERMITTED_BY_DATASET_LICENSE",
    "required_attribution": "Zhu et al., TAT-QA: A Question Answering Benchmark on Hybrid Tabular and Textual Content in Finance, ACL 2021",
    "source_revision": "github.com/NExTplusplus/TAT-QA last push 2024-12-09; HF next-tat/TAT-QA lastModified 2024-10-11",
    "verification": {"status": "PRIMARY_SOURCE_VERIFIED", "method": METHOD_PRIMARY, "checked_utc": NOW},
    "corrections": [{
        "field": "license.code", "was": "MIT", "now": "CC-BY-4.0",
        "reason": ("V1 copied the repository software LICENSE (MIT) into the dataset license field. "
                   "The dataset terms are CC BY 4.0 per README, project site and HF card."),
        "evidence_url": "https://github.com/NExTplusplus/TAT-QA",
    }, {
        "field": "license.evidence_quote", "was": "dataset_raw/ 4 files summed 17,796,930 B.",
        "now": "The TAT-QA dataset is under the license of Creative Commons (CC BY) Attribution 4.0 International",
        "reason": "V1 quoted a byte inventory, not a license statement.",
        "evidence_url": "https://github.com/NExTplusplus/TAT-QA",
    }],
}

R["CUAD"] = {
    "code_license": {
        "code": "NONE", "confidence": "HIGH",
        "evidence_url": "https://github.com/TheAtticusProject/cuad",
        "quote": "no LICENSE file in the repository root; GitHub license metadata: null",
    },
    "dataset_license": {
        "code": "CC-BY-4.0", "confidence": "HIGH",
        "evidence_url": "https://www.atticusprojectai.org/legal/",
        "quote": "CUAD - CC BY 4.0",
        "note": ("The CUAD Labeling Handbook is separately CC0 1.0 on the same page. The HF card "
                 "theatticusproject/cuad declares license: cc-by-4.0."),
    },
    "underlying_document_rights": {
        "code": "SEC_EDGAR_PUBLIC_FILINGS", "confidence": "HIGH",
        "evidence_url": "https://arxiv.org/abs/2103.06268",
        "quote": ('We collected these contracts from the Electronic Data Gathering, Analysis, and '
                  'Retrieval ("EDGAR") system, which is maintained by the U.S. Securities and '
                  'Exchange Commission (SEC).'),
        "note": ("Filer copyright is not transferred; the Atticus Project makes no explicit statement "
                 "about filer copyright. Downloader privacy: the Atticus disclaimer states personal "
                 "data processing consent applies when accessing or downloading datasets."),
    },
    "commercial_use": "ALLOWED", "redistribution": "ALLOWED_WITH_ATTRIBUTION",
    "derivative_model_terms": "PERMITTED_BY_DATASET_LICENSE",
    "required_attribution": "Hendrycks et al., CUAD: An Expert-Annotated NLP Dataset for Legal Contract Review, NeurIPS 2021 Datasets and Benchmarks",
    "source_revision": "github.com/TheAtticusProject/cuad last push 2023-07-13; site (c) 2025 The Atticus Project, Inc.",
    "verification": {"status": "PRIMARY_SOURCE_VERIFIED", "method": METHOD_PRIMARY, "checked_utc": NOW},
    "corrections": [{
        "field": "primary_evidence_urls / reference identity", "was": "zenodo.org/records/8261508 cited as a CUAD reference",
        "now": "Zenodo 8261508 is the FATURA dataset record, not CUAD",
        "reason": ("Zenodo 8261508 (DOI 10.5281/zenodo.8261508) is 'FATURA Dataset' published "
                   "2023-08-06. CUAD's only Zenodo presence is record 4599830 (fine-tuned model "
                   "checkpoints); CUAD v1 itself downloads from atticusprojectai.org/cuad."),
        "evidence_url": "https://zenodo.org/records/8261508",
    }, {
        "field": "license.evidence_quote", "was": "data.zip 18,309,308 B; ... GitHub repo has no license field.",
        "now": "CUAD - CC BY 4.0",
        "reason": "V1 quoted byte inventories; the license statement lives on the Atticus legal page.",
        "evidence_url": "https://www.atticusprojectai.org/legal/",
    }],
}

R["FATURA"] = {
    "code_license": {
        "code": "NONE", "confidence": "HIGH",
        "evidence_url": "https://github.com/ksroja/fatura",
        "quote": "no GitHub repository exists (github.com/ksroja/fatura returns 404)",
    },
    "dataset_license": {
        "code": "CC-BY-4.0", "confidence": "MED",
        "evidence_url": "https://zenodo.org/records/8261508",
        "quote": "Zenodo record 8261508, 'FATURA Dataset', published 2023-08-06, version 1, FATURA.zip 363.5 MB",
        "note": ("The Zenodo Rights box states CC BY 4.0; it was captured via the record's search "
                 "index because direct rendering failed from this host. Re-verify the Rights box "
                 "visually before any redistribution. Paper: arXiv 2311.11856 - 'The dataset is "
                 "freely accessible at https://zenodo.org/record/8261508'."),
    },
    "underlying_document_rights": {
        "code": "SYNTHETIC", "confidence": "HIGH",
        "evidence_url": "https://arxiv.org/abs/2311.11856",
        "quote": ("The dataset consists of 10000 jpg images and 3x10000 json annotation files. The "
                  "images are generated from 50 different templates."),
        "note": "Template generation 'designed to strike a balance between realism and diversity while addressing crucial privacy concerns.' (paper)",
    },
    "commercial_use": "ALLOWED", "redistribution": "ALLOWED_WITH_ATTRIBUTION",
    "derivative_model_terms": "PERMITTED_BY_DATASET_LICENSE",
    "required_attribution": "Paper arXiv 2311.11856 (FATURA: A Multi-Layout Invoice Dataset for OCR and KIE)",
    "source_revision": "Zenodo 8261508 version 1 (2023-08-06)",
    "verification": {"status": "PARTIAL", "method": METHOD_PRIMARY + "; Zenodo rights box not directly rendered",
                     "checked_utc": NOW},
    "corrections": [],
}

R["CORD"] = {
    "code_license": {
        "code": "CC-BY-4.0", "confidence": "HIGH",
        "evidence_url": "https://github.com/clovaai/cord/blob/master/LICENSE-CC-BY",
        "quote": "Attribution 4.0 International",
        "note": ("The license file is LICENSE-CC-BY and covers the whole work including code - CC BY "
                 "4.0 is not a software license; do not claim MIT/Apache for CORD code."),
    },
    "dataset_license": {
        "code": "CC-BY-4.0", "confidence": "HIGH",
        "evidence_url": "https://github.com/clovaai/cord",
        "quote": "This work is licensed under a Creative Commons Attribution 4.0 International License.",
    },
    "underlying_document_rights": {
        "code": "NOT_ADDRESSED", "confidence": "MED",
        "evidence_url": "https://github.com/clovaai/cord",
        "quote": "no privacy/anonymization statement found in the README",
    },
    "commercial_use": "ALLOWED", "redistribution": "ALLOWED_WITH_ATTRIBUTION",
    "derivative_model_terms": "PERMITTED_BY_DATASET_LICENSE",
    "required_attribution": "Park et al., CORD: A Consolidated Receipt Dataset for Post-OCR Parsing, SPLW 2019",
    "source_revision": "github.com/clovaai/cord last push 2022-07-20",
    "verification": {"status": "PRIMARY_SOURCE_VERIFIED", "method": METHOD_PRIMARY, "checked_utc": NOW},
    "corrections": [{
        "field": "license.evidence_quote", "was": "HF cord-v2: 6 parquet files summed to 2,307,284,272 B; gated false.",
        "now": "This work is licensed under a Creative Commons Attribution 4.0 International License.",
        "reason": "V1 quoted a byte inventory of a third-party HF mirror, not the license statement.",
        "evidence_url": "https://github.com/clovaai/cord",
    }],
}

R["CONTRACTNLI"] = {
    "code_license": {
        "code": "CC-BY-4.0", "confidence": "HIGH",
        "evidence_url": "https://github.com/stanfordnlp/contract-nli/blob/main/LICENSE",
        "quote": "Attribution 4.0 International",
    },
    "dataset_license": {
        "code": "CC-BY-4.0", "confidence": "HIGH",
        "evidence_url": "https://stanfordnlp.github.io/contract-nli/",
        "quote": ("The Dataset is being made available to you pursuant to, and you understand and "
                  "agree that you will have the rights to access, review, download or otherwise "
                  "make use of the Dataset, in accordance with the terms and conditions of the "
                  "Creative Commons Attribution 4.0 International Public License."),
        "note": "Terms issued by Hitachi America, Ltd.; DMCA contact and removal procedure included.",
    },
    "underlying_document_rights": {
        "code": "EDGAR_PUBLIC_INFORMATION_PLUS_FAIR_USE_WEB", "confidence": "HIGH",
        "evidence_url": "https://arxiv.org/abs/2110.01799",
        "quote": ("EDGAR states that all filed documents are public information and can be "
                  "redistributed without a further consent"),
        "note": ("Web-crawled NDAs included under a stated fair-use position with a contact form "
                 "for concerned individuals or organizations."),
    },
    "commercial_use": "ALLOWED", "redistribution": "ALLOWED_WITH_ATTRIBUTION",
    "derivative_model_terms": "PERMITTED_BY_DATASET_LICENSE",
    "required_attribution": "Koreeda et al., ContractNLI: A Dataset for Document-Level Natural Language Inference for Contracts, EMNLP 2021",
    "source_revision": "github.com/stanfordnlp/contract-nli last push 2022-02-11",
    "verification": {"status": "PRIMARY_SOURCE_VERIFIED", "method": METHOD_PRIMARY, "checked_utc": NOW},
    "corrections": [{
        "field": "source identity", "was": "(V1 listed the stanfordnlp page)",
        "now": "confirmed official source: stanfordnlp.github.io/contract-nli + stanfordnlp/contract-nli (contractnli.com is an unrelated commercial product)",
        "reason": "Identity confirmation; prevents future mis-citation of contractnli.com.",
        "evidence_url": "https://stanfordnlp.github.io/contract-nli/",
    }],
}

R["OMNIDOCBENCH"] = {
    "code_license": {
        "code": "Apache-2.0", "confidence": "HIGH",
        "evidence_url": "https://github.com/opendatalab/OmniDocBench/blob/main/LICENSE",
        "quote": "Apache License / Version 2.0, January 2004",
    },
    "dataset_license": {
        "code": "CUSTOM-RESEARCH-ONLY", "confidence": "HIGH",
        "evidence_url": "https://github.com/opendatalab/OmniDocBench",
        "quote": ("The PDFs are collected from public online channels and community user "
                  "contributions. Content that is not allowed for distribution has been removed. "
                  "The dataset is for research purposes only and not for commercial use."),
        "note": ("HF dataset opendatalab/OmniDocBench carries no license tag; the README Copyright "
                 "Statement is the only terms text."),
    },
    "underlying_document_rights": {
        "code": "THIRD_PARTY_PDFS_REDACTED", "confidence": "HIGH",
        "evidence_url": "https://github.com/opendatalab/OmniDocBench",
        "quote": "Content that is not allowed for distribution has been removed.",
    },
    "commercial_use": "PROHIBITED", "redistribution": "RESEARCH_SCOPE_ONLY",
    "derivative_model_terms": "RESEARCH_SCOPE_ONLY",
    "required_attribution": "cite the OmniDocBench paper per README; copyright concerns to OpenDataLab@pjlab.org.cn",
    "source_revision": "github.com/opendatalab/OmniDocBench last push 2026-11-30; HF lastModified 2026-06-26",
    "verification": {"status": "PRIMARY_SOURCE_VERIFIED", "method": METHOD_PRIMARY, "checked_utc": NOW},
    "corrections": [{
        "field": "license.commercial_use", "was": "RESTRICTED", "now": "PROHIBITED (per stated terms)",
        "reason": 'The Copyright Statement says "for research purposes only and not for commercial use".',
        "evidence_url": "https://github.com/opendatalab/OmniDocBench",
    }],
}

R["SCID"] = {
    "code_license": {
        "code": "NONE", "confidence": "HIGH",
        "evidence_url": "https://davar-lab.github.io/dataset/scid.html",
        "quote": "no code repository accompanies the dataset page",
    },
    "dataset_license": {
        "code": "CC-BY-NC-SA-4.0", "confidence": "LOW",
        "evidence_url": "https://davar-lab.github.io/dataset/scid.html",
        "quote": ("The public annotations belong to Hikvision Research Institute and are licensed "
                  "under the Creative Commons ... (V1 captured quote; NonCommercial-ShareAlike)"),
        "note": ("A00 status: PARTIAL. The current official page carries no visible license "
                 "statement; the quoted annotation-license text was captured by the FIN01 V1 pass. "
                 "Historical access was permission-gated (signed application form to "
                 "qiaoliang6@hikvision.com). ScienceDB mirror requires login for the license "
                 "field. Treat terms as unclear; QUARANTINED stands."),
    },
    "underlying_document_rights": {
        "code": "REAL_SCANS_DESENSITIZED", "confidence": "HIGH",
        "evidence_url": "https://davar-lab.github.io/dataset/scid.html",
        "quote": "All images have been were desensitized. [sic - original page text]",
    },
    "commercial_use": "UNKNOWN", "redistribution": "UNKNOWN",
    "derivative_model_terms": "NON_COMMERCIAL_ONLY",
    "required_attribution": "Qiao Liang et al., SCID, Journal of Image and Graphics 28(8):2298-2313, 2023, DOI 10.11834/jig.220911",
    "source_revision": ("identity resolved 2026-12-01: SCID = Scanned Chinese Invoice Dataset, CSIG 2022 "
                        "competition, DARAR/DAVAR lab; ScienceDB dataSetId 8a4bf3ef7ec84d2f962897a0e1e86d5b; "
                        "40,716 images, 6 invoice types"),
    "verification": {"status": "PARTIAL", "method": METHOD_PRIMARY + "; license text not re-renderable from official sources this pass",
                     "checked_utc": NOW},
    "corrections": [{
        "field": "identity", "was": "(V1 did not record dataset identity)",
        "now": "Scanned Chinese Invoice Dataset (CSIG 2022, 6 Chinese invoice types, desensitized real scans)",
        "reason": "Identity resolution from the official DARAR lab page, ScienceDB record and the JIG data paper.",
        "evidence_url": "https://davar-lab.github.io/dataset/scid.html",
    }],
}

R["FINEVAL"] = {
    "code_license": {
        "code": "Apache-2.0", "confidence": "HIGH",
        "evidence_url": "https://github.com/SUFE-AIFLM-Lab/FinEval/blob/main/LICENSE",
        "quote": "Apache License / Version 2.0, January 2004",
    },
    "dataset_license": {
        "code": "CC-BY-NC-SA-4.0", "confidence": "HIGH",
        "evidence_url": "https://huggingface.co/datasets/SUFE-AIFLM-Lab/FinEval",
        "quote": "HF card front matter: license: cc-by-nc-sa-4.0",
        "note": ("Test labels withheld: 'Labels on the test split are not released, users are "
                 "required to submit their results to automatically obtain test accuracy.' "
                 "Content note: 'constructed using a combination of web scraping from financial "
                 "websites and generation by GPT-4.'"),
    },
    "underlying_document_rights": {
        "code": "NOT_ADDRESSED", "confidence": "MED",
        "evidence_url": "https://github.com/SUFE-AIFLM-Lab/FinEval",
        "quote": "no statement about underlying exam-question copyright",
    },
    "commercial_use": "PROHIBITED", "redistribution": "NON_COMMERCIAL_ONLY",
    "derivative_model_terms": "NON_COMMERCIAL_ONLY",
    "required_attribution": "cite the FinEval paper per README",
    "source_revision": "github.com/SUFE-AIFLM-Lab/FinEval last push 2025-06-23; HF card lastModified 2023-08-22",
    "verification": {"status": "PRIMARY_SOURCE_VERIFIED", "method": METHOD_PRIMARY, "checked_utc": NOW},
    "corrections": [],
}

R["CFINBENCH"] = {
    "code_license": {
        "code": "Apache-2.0", "confidence": "HIGH",
        "evidence_url": "https://github.com/yanbinwei/CFinBench-Eval",
        "quote": "This project is released under the Apache 2.0 license.",
        "note": "Evaluation harness is a fork of OpenCompass.",
    },
    "dataset_license": {
        "code": "UNKNOWN", "confidence": "LOW",
        "evidence_url": "https://github.com/yanbinwei/CFinBench-Eval",
        "quote": ("no dataset-license statement found in the repo; the website's CC BY-SA 4.0 "
                  "notice covers the site page, not the dataset archive"),
    },
    "underlying_document_rights": {
        "code": "NOT_ADDRESSED", "confidence": "MED",
        "evidence_url": "https://github.com/yanbinwei/CFinBench-Eval",
        "quote": "underlying Chinese exam/qualification/law question copyright is not addressed anywhere",
    },
    "commercial_use": "UNKNOWN", "redistribution": "UNKNOWN",
    "derivative_model_terms": "NOT_ADDRESSED",
    "required_attribution": "cite the CFinBench paper; dataset via the project page archive",
    "source_revision": ("repo identity corrected: official eval repo is yanbinwei/CFinBench-Eval "
                        "(last push 2024-10-14); XCBS-NLP/CFinBench does not exist (404); OpenBMB is not the source"),
    "verification": {"status": "PARTIAL", "method": METHOD_PRIMARY + "; dataset artifact license absent from all sources",
                     "checked_utc": NOW},
    "corrections": [{
        "field": "source identity", "was": "cfinbench.github.io (project page)",
        "now": "official eval repository: github.com/yanbinwei/CFinBench-Eval",
        "reason": "XCBS-NLP/CFinBench returns 404; the org hosts only project pages.",
        "evidence_url": "https://github.com/yanbinwei/CFinBench-Eval",
    }],
}

R["FINANCEBENCH"] = {
    "code_license": {
        "code": "NONE", "confidence": "HIGH",
        "evidence_url": "https://github.com/patronus-ai/financebench",
        "quote": "no LICENSE file; GitHub license metadata: null",
    },
    "dataset_license": {
        "code": "CC-BY-NC-4.0", "confidence": "HIGH",
        "evidence_url": "https://huggingface.co/datasets/PatronusAI/financebench",
        "quote": "HF card front matter: license: cc-by-nc-4.0",
        "note": ("Patronus FAQ: 'An open sample of 150 questions is free on GitHub and Hugging Face "
                 "for noncommercial use. The full set is available to license.' The full 10,231-"
                 "question set is proprietary."),
    },
    "underlying_document_rights": {
        "code": "SEC_FILINGS_FILER_COPYRIGHT", "confidence": "HIGH",
        "evidence_url": "https://github.com/patronus-ai/financebench",
        "quote": ("document metadata links EDGAR-filed 10-K/10-Q/8-K/earnings documents of public "
                  "companies; the repo redistributes the PDFs"),
    },
    "commercial_use": "PROHIBITED", "redistribution": "NON_COMMERCIAL_ONLY",
    "derivative_model_terms": "NON_COMMERCIAL_ONLY",
    "required_attribution": "cite the FinanceBench paper (Patronus AI); noncommercial scope only for the open sample",
    "source_revision": "github.com/patronus-ai/financebench last push 2024-12-03; HF card lastModified 2024-11-17",
    "verification": {"status": "PRIMARY_SOURCE_VERIFIED", "method": METHOD_PRIMARY, "checked_utc": NOW},
    "corrections": [{
        "field": "derivative_model_terms / full-set scope", "was": "(not recorded in V1)",
        "now": "open 150-example sample CC BY-NC 4.0; full 10,231-question set is proprietary and licensable from Patronus",
        "reason": "Patronus FAQ and schema.org structured data (license: CC BY-NC 4.0, isAccessibleForFree).",
        "evidence_url": "https://www.patronus.ai/financebench",
    }],
}

#: Datasets outside the A00 priority list keep their V1 assessment, explicitly
#: marked as not re-verified in this pass.
NOT_REVERIFIED = ["SROIE", "XFUND", "FUNSD", "SEC_EDGAR", "CNINFO", "DOCVQA", "CDLA",
                  "CFBENCHMARK", "FINBEN"]


def rights_for(dataset_id: str, source_url: str) -> dict:
    if dataset_id in R:
        return R[dataset_id]
    unverified = "not re-verified in the FIN01.1 A00 priority pass (2026-12-01); V1 assessment carried forward"
    return {
        "code_license": {"code": "UNKNOWN", "evidence_url": source_url,
                         "quote": unverified, "confidence": "LOW"},
        "dataset_license": {"code": "UNKNOWN", "evidence_url": source_url,
                            "quote": unverified, "confidence": "LOW"},
        "underlying_document_rights": {"code": "UNKNOWN", "evidence_url": source_url,
                                       "quote": unverified, "confidence": "LOW"},
        "commercial_use": "UNKNOWN", "redistribution": "UNKNOWN",
        "derivative_model_terms": "NOT_ADDRESSED",
        "source_revision": "V1 assessment carried forward unchanged",
        "verification": {"status": "UNVERIFIED",
                         "method": "FIN01.1 A00 pass covered the eleven priority datasets only",
                         "checked_utc": NOW},
        "corrections": [],
    }


def main() -> int:
    v1 = json.loads(V1.read_text(encoding="utf-8"))
    entries = []
    for d in v1["datasets"]:
        e = dict(d)
        e["rights_v2"] = rights_for(d["dataset_id"], d.get("source_url", "https://github.com/"))
        # Apply the corrected license block where A00 established primary evidence.
        rv = R.get(d["dataset_id"])
        if rv:
            lic = dict(e.get("license") or {})
            for corr in rv["corrections"]:
                if corr["field"] == "license.code":
                    lic["code"] = corr["now"]
                    lic["name"] = corr["now"] + " (dataset terms)"
                    lic["url"] = corr["evidence_url"]
                if corr["field"] == "license.evidence_quote":
                    lic["evidence_quote"] = corr["now"]
                    lic["url"] = corr["evidence_url"]
            if rv["dataset_license"]["code"].startswith("CC-BY-4"):
                lic.setdefault("covers_annotations", True)
            e["license"] = lic
        entries.append(e)

    doc = {
        "schema_version": 2,
        "registry_id": "FIN01_DATASET_ADMISSION_REGISTRY_V2",
        "predecessor": {
            "registry_id": v1["registry_id"],
            "relationship": "successor; V1 preserved unchanged",
            "a00_report": "reports/FIN001/FIN011_A00_LICENSE_CORRECTION_REPORT.md",
        },
        "generated_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "review_status": "DRAFT_READY",
        "notes": ("FIN01.1 A00 successor registry. Separated code/dataset/underlying-document "
                  "rights with primary-source quotes in rights_v2. allowed_uses intentionally not "
                  "expanded here: effective-use authorization is the A01 contract. Independent "
                  "data reviewer: NOT_ASSIGNED."),
        "datasets": entries,
    }
    OUT.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    n_corr = sum(len(e["rights_v2"]["corrections"]) for e in entries)
    n_ver = sum(1 for e in entries if e["rights_v2"]["verification"]["status"] == "PRIMARY_SOURCE_VERIFIED")
    print(f"wrote {OUT.name}: {len(entries)} datasets, {n_ver} primary-source-verified, "
          f"{n_corr} corrections, {len(NOT_REVERIFIED)} carried UNVERIFIED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
