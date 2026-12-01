# CN_FINANCE_SOURCES_RAW — FIN01-06 authoritative Chinese accounting/tax source acquisition

- Research date (network observation window): **2026-12-01** (Asia/Shanghai)
- Scope: mainland China (CN) national law / administrative regulation / ministry standards only. No local-rule research.
- Method: direct `web_fetch` of the cited URL, then read the rendered body text. Where a page could not be read, `fetched:false`.
- **CLAIM vs OBSERVATION convention.** "Authority says" = text I actually read at the URL. "Project spec says" = FIN-001 spec text, not verified law. Anything I could not read is marked **UNVERIFIED**.
- No file inside `Inclusive-JobBot` was modified. Only this file (plus a throwaway `tmp/` download cache) was written under `<scratch>\fin01\research\`.

## Headline finding (affects every 2026 reference period)

**The VAT Law transition does NOT change the 13/9/6/0 rate structure.** The MOF/STA transition announcement keeps 13% / 9% / 6% / 0%, keeps the 3% levy rate, keeps 5% for a closed list of legacy real-estate items, and **re-creates** the 3%-reduced-to-1% small-scale relief for 2026-01-01 → 2027-12-31 — under a **new legal basis** and with a **narrower scope** than the 2023 announcement everyone still cites.

---

## 1. Enterprise Accounting Standards (企业会计准则)

| source_id | authority | title | doc_number | published | effective_from | effective_to | jurisdiction | url | fetched |
|---|---|---|---|---|---|---|---|---|---|
| CN-CAS-BASIC-2006 | 财政部 | 企业会计准则——基本准则 | 财政部令第33号 | 2006-02-15 | 2007-01-01 | open (as amended by 令第76号) | CN | http://fgk.mof.gov.cn/ui/src/views/law_html/83910.html | true |
| CN-CAS-ORDER-76 | 财政部 | 财政部关于修改《企业会计准则——基本准则》的决定 | 财政部令第76号 | 2014-07-23 | 2014-07-23 | open | CN | https://www.gov.cn/gongbao/content/2014/content_2775514.htm | true |
| CN-CAS-1-2006 | 财政部 | 企业会计准则第1号——存货（38项具体准则之一） | 财会〔2006〕3号 | 2006-02-15 | 2007-01-01（上市公司先行） | open | CN | http://kjs.mof.gov.cn/zhengwuxinxi/zhengcefabu/200805/t20080522_33653.html | **false** |
| CN-CAS-14-2017 | 财政部 | 企业会计准则第14号——收入 | 财会〔2017〕22号 | 2017-07-05 | 2018-01-01 / 2020-01-01 / 2021-01-01（分三类） | open | CN | http://fgk.mof.gov.cn/ui/src/views/law_html/84629.html | true |
| CN-CAS-30-2014 | 财政部 | 企业会计准则第30号——财务报表列报（2014修订） | 财会〔2014〕7号 | 2014-01-26 | 2014-07-01 | 被财会〔2026〕11号分批替代 | CN | http://fgk.mof.gov.cn/ui/src/views/law_html/73977.html | true |
| CN-CAS-30-2026 | 财政部 | 企业会计准则第30号——财务报表列报（2026修订） | 财会〔2026〕11号 | 2026-07-24（成文）；2026-08-05（政策发布） | 2027-01-01 / 2029-01-01 / 2030-01-01（分三类） | open | CN | https://m.mof.gov.cn/zcfb/202608/t20260805_3994927.htm | true |
| CN-CAS-31-2006 | 财政部 | 企业会计准则第31号——现金流量表 | 财会〔2006〕3号 | 2006-02-15 | 2007-01-01 | open | CN | http://kjs.mof.gov.cn/zhengwuxinxi/zhengcefabu/200805/t20080522_33653.html | **false** |

**Observed text (verbatim).**

- 基本准则 metadata: `（2006年2月15日财政部令第33号公布。此版本已被2014年7月23日财政部令第76号《财政部关于修改＜企业会计准则--基本准则＞的决定》修改并重新公布…）` · `【实施日期】2007年01月01日` · `第五十条　本准则自2007年1月1日起执行。`
- 令第76号: `《财政部关于修改〈企业会计准则——基本准则〉的决定》已经财政部部务会议审议通过，现予公布，自公布之日起施行。` The only substantive change: Art. 42(5) fair-value measurement definition.
- CAS 14: `在境内外同时上市的企业…自2018年1月1日起施行；其他境内上市企业，自2020年1月1日起施行；执行企业会计准则的非上市企业，自2021年1月1日起施行。同时，允许企业提前执行。` It also repeals the 2006 CAS 14 / CAS 15（建造合同）inside 财会〔2006〕3号 and the 2006 CAS 14 application guide.
- CAS 30 (2014): `自2014年7月1日起在所有执行企业会计准则的企业范围内施行`；repeals the CAS 30 inside 财会〔2006〕3号.
- CAS 30 (2026): `自2027年1月1日起执行；其他境内上市企业，自2029年1月1日起执行；执行企业会计准则的非上市企业，自2030年1月1日起执行。同时，允许企业提前执行。` and `执行本准则的企业，不再执行…（财会〔2014〕7号）`

**Ambiguity — 2026 reporting period.** For **FY2026** the text in force is still **财会〔2014〕7号**. The 2026 revision is published but its earliest mandatory application is FY2027 and only for A+H / IFRS-aligned issuers. A "current standards" list dated December 2026 that applies 财会〔2026〕11号 to FY2026 would be wrong.

**Could not fetch.** The MOF legacy URL for 财会〔2006〕3号 (`http://kjs.mof.gov.cn/zhengwuxinxi/zhengcefabu/200805/t20080522_33653.html`) now **redirects to `http://www.mof.gov.cn/404.htm`** (observed: HTTP 200 serving a 404 page). Therefore CAS 1 and CAS 31 full texts were **not** read at an MOF primary URL. Their survival is inferred only from fetched cross-references (see JSON). **CAS 1 / CAS 31 full text: UNVERIFIED at primary source.**

**General framework.** There is no separate "conceptual framework" instrument; the **基本准则** *is* the framework — Art. 3: `企业会计准则包括基本准则和具体准则，具体准则的制定应当遵循本准则。`

---

## 2. Small Enterprise Accounting Standards (小企业会计准则)

| source_id | authority | title | doc_number | published | effective_from | effective_to | jurisdiction | url | fetched |
|---|---|---|---|---|---|---|---|---|---|
| CN-SME-CAS-2011 | 财政部 | 小企业会计准则 | 财会〔2011〕17号 | 2011-10-18 | 2013-01-01 | open | CN | https://www.gov.cn/gongbao/content/2012/content_2121709.htm | true |

**Observed text.** `自2013年1月1日起在小企业范围内施行，鼓励小企业提前执行。我部于2004年4月27日发布的《小企业会计制度》（财会〔2004〕2号）同时废止。`
Scope (Art. 2): enterprises meeting the **小型企业** threshold of 《中小企业划型标准规定》, excluding (i) entities whose shares or bonds are publicly traded, (ii) financial institutions or other financially-natured small enterprises, (iii) parent and subsidiary companies in a group.
Art. 3: eligible entities may choose this standard **or** CAS, but `执行《企业会计准则》的小企业，不得在执行《企业会计准则》的同时，选择执行本准则的相关规定` and `已执行《企业会计准则》的上市公司、大中型企业和小企业，不得转为执行本准则`.
Art. 6: `小企业的资产应当按照成本计量，不计提资产减值准备。`

**Ambiguity.** Eligibility turns on industry-specific 划型标准 thresholds not reproduced here. Commercial titles 《小企业会计准则（2026年版）》 are compilations (standard text + CIT return + incentive guide) from 立信会计出版社; **no MOF-issued revision was located**. Any claim that 财会〔2011〕17号 was revised in 2025/2026 is UNVERIFIED.

---

## 3. VAT (增值税) — legislation, rates, small-scale rules

| source_id | authority | title | doc_number | published | effective_from | effective_to | jurisdiction | url | fetched |
|---|---|---|---|---|---|---|---|---|---|
| CN-VAT-LAW | 全国人大常委会 / 国家主席 | 中华人民共和国增值税法 | 主席令第四十一号 | 2024-12-25 | 2026-01-01 | open | CN | https://www.gov.cn/yaowen/liebiao/202412/content_6994557.htm | true |
| CN-VAT-LAW-ORDER | 国家主席 | 中华人民共和国主席令（第四十一号） | 主席令第四十一号 | 2024-12-25 | — | — | CN | http://www.npc.gov.cn/c2/c30834/202412/t20241225_442015.html | true |
| CN-VAT-REG-826 | 国务院 | 中华人民共和国增值税法实施条例 | 国务院令第826号 | 2025-12-25（签署） | 2026-01-01 | open | CN | https://fgk.chinatax.gov.cn/zcfgk/c100010/c5246349/content.html | true |
| CN-VAT-2026-10 | 财政部 税务总局 | 关于增值税法施行后增值税优惠政策衔接事项的公告 | 财政部 税务总局公告2026年第10号 | 2026-01-30 | 2026-01-01 | 2027-12-31（部分条款长期） | CN | https://fgk.chinatax.gov.cn/zcfgk/c102416/c5247434/content.html | true |
| CN-VAT-2026-9 | 财政部 税务总局 | 关于增值税征税具体范围有关事项的公告 | 财政部 税务总局公告2026年第9号 | 未知 | 未知 | 未知 | CN | 未定位 | **false** |
| CN-VAT-2023-19 | 财政部 税务总局 | 关于增值税小规模纳税人减免增值税政策的公告 | 财政部 税务总局公告2023年第19号 | 2023-08-01 | 2023-01-01 | **2026-01-01 起停止执行** | CN | https://fgk.chinatax.gov.cn/zcfgk/c102416/c5210457/content.html | true |

**Passed / effective.** `《中华人民共和国增值税法》已由中华人民共和国第十四届全国人民代表大会常务委员会第十三次会议于2024年12月25日通过，现予公布，自2026年1月1日起施行。` (主席令第四十一号, npc.gov.cn). Law Art. 38: `本法自2026年1月1日起施行。《中华人民共和国增值税暂行条例》同时废止。`

**Implementing regulations.** `《中华人民共和国增值税法实施条例》已经2025年12月19日国务院第75次常务会议通过，现予公布，自2026年1月1日起施行。` (国务院令第826号, 总理李强, 2025-12-25). fgk.chinatax.gov.cn renders it `全文有效`, 成文日期 2025-12-25. Six chapters, 54 articles; Art. 54: `本条例自2026年1月1日起施行。`

**Rate structure — from the Law itself (Chapter 2).**

| Article | Situation | Rate |
|---|---|---|
| Art. 10(1) | Goods, processing/repair/replacement services, tangible movable property leasing, imports (residual) | **13%** |
| Art. 10(2) | Transport, postal, basic telecom, construction, immovable property leasing/sale, land-use-right transfer; plus enumerated goods (agricultural products, edible vegetable oil/salt, water/gas/heating, books/newspapers/magazines, feed/fertiliser/pesticide/agricultural machinery/plastic film) | **9%** |
| Art. 10(3) | Services and intangibles (residual) | **6%** |
| Art. 10(4)(5) | Exported goods; qualifying cross-border services/intangibles | **0%** |
| Art. 11 | Simplified-method levy rate | **3%** |

**Small-scale taxpayer definition (Law Art. 9).** `本法所称小规模纳税人，是指年应征增值税销售额未超过五百万元的纳税人。` A small-scale taxpayer with sound accounting may register as a general taxpayer (Art. 9 para 2). Reg. Art. 36: `纳税人登记为一般纳税人后，不得转为小规模纳税人。` Reg. Art. 7: `自然人属于小规模纳税人。`

**What applies to a 2026 reference period (critical).** 2026 No.10 §1 sets the VAT **起征点** for 2026-01-01 → 2027-12-31: monthly **CNY 100,000**, quarterly **CNY 300,000**, per-transaction **CNY 1,000**。And §3(3)6:

> `自2026年1月1日至2027年12月31日，小规模纳税人发生除销售、出租不动产或者转让土地使用权之外的增值税应税交易，依照3%征收率减按1%征收率征收增值税；按规定预缴增值税的项目，当期在预缴地实现的全部价款、预收款（均不含增值税）合计达到增值税起征点的，减按1%预征率预缴增值税。`

So for 2026 the **1% levy rate remains available to small-scale taxpayers**, but the carve-out is now *real-estate-transaction based* (sale/lease of immovable property, transfer of land-use rights), not the former list.

**Supersession trap — verified.** 2026 No.10 §6: `本公告自2026年1月1日起实施。除本公告和增值税法、增值税法实施条例、《财政部 税务总局关于个人销售住房增值税政策的公告》（财政部 税务总局公告2025年第17号）外，在2025年12月31日前制发文件规定的国内环节增值税优惠政策同时停止执行。` Full-text grep: `2023年第19号` appears **nowhere** in 2026 No.10. The 2023-numbered items that *are* carried forward are 13, 14, 15, 16, 18, 27, 35, 41, 42, 43, 54, 56, 58, 59, 60, 61, 62, 63, 66, 67, 71 — **not 19**. Hence 财政部 税务总局公告2023年第19号 is **no longer the operative basis from 2026-01-01**, even though its own fgk page still renders `全文有效`. That field is not a reliable supersession signal.

**5% levy rate survives.** The Law states only 3% (Art. 11), but 2026 No.10 §3(2) preserves **5%** for a closed list of pre-2016-04-30 real-estate/construction items (old immovable-property leases and sales, old land-use-right transfers, old real-estate projects, certain toll roads). Reading Art. 11 alone understates the rate set.

**Other 2026 mechanics observed in the Implementing Regulations.**
- Art. 11: deductible vouchers = special VAT invoice, customs import VAT payment certificate, tax-payment certificate, agricultural purchase/sales invoice, other vouchers with an input-credit function.
- Art. 13/14: sales allowances, suspension or returns reduce current-period output tax / sales.
- Art. 21: `纳税人购进贷款服务的利息支出，及其向贷款方支付的与该贷款服务直接相关的投融资顾问费、手续费、咨询费等费用支出，对应的进项税额暂不得从销项税额中抵扣。` (**loan-service input VAT still non-deductible**.)
- Art. 25: mixed-use long-term assets — single asset original value **≤ CNY 5,000,000** → full input credit; **> CNY 5,000,000** → full credit at acquisition, then annual claw-back across the adjustment period.
- Art. 39: `取得销售款项索取凭据的当日` = contractual payment date, else the completion date.
- Art. 43: quarterly filing periods for small-scale taxpayers and for banks/finance companies/trusts/credit unions among general taxpayers.

**Not fetched.** 财政部 税务总局公告2026年第9号 (binding scope notes, incl. the 9% goods-scope commentary) is referenced repeatedly inside 2026 No.10 but was **not located**. **UNVERIFIED.**

---

## 4. Corporate income tax (企业所得税)

| source_id | authority | title | doc_number | published | effective_from | effective_to | jurisdiction | url | fetched |
|---|---|---|---|---|---|---|---|---|---|
| CN-CIT-LAW | 全国人民代表大会（经全国人大常委会两次修正） | 中华人民共和国企业所得税法 | 主席令第63号（2007）；2017-02-24、2018-12-29 修正 | 2007-03-16 | 2008-01-01 | open | CN | https://fgk.chinatax.gov.cn/zcfgk/c100009/c5193018/content.html | true |
| CN-CIT-SME-2023-12 | 财政部 税务总局 | 关于进一步支持小微企业和个体工商户发展有关税费政策的公告 | 财政部 税务总局公告2023年第12号 | 2023-08-02 | 2023-01-01 | 2027-12-31 | CN | http://fgk.mof.gov.cn/ui/src/views/law_html/1718939930546208769.html | true |

**Boundaries.** Art. 1: `在中华人民共和国境内，企业和其他取得收入的组织…为企业所得税的纳税人…个人独资企业、合伙企业不适用本法。` Art. 2: 居民企业 / 非居民企业. Art. 3: residents on worldwide income; non-residents on China-source income (and effectively-connected income where a PE exists).

**Standard rate (Art. 4).** `企业所得税的税率为25％。` `非居民企业取得本法第三条第三款规定的所得，适用税率为20％。` fgk marks the consolidated text `全文有效`, 成文日期 2018-12-29.

**Small-and-micro rule (2023 No.12 Art. 3, Art. 5).**

> Art. 3: `对小型微利企业减按25%计算应纳税所得额，按20%的税率缴纳企业所得税政策，延续执行至2027年12月31日。`
> Art. 5: `本公告所称小型微利企业，是指从事国家非限制和禁止行业，且同时符合年度应纳税所得额不超过300万元、从业人数不超过300人、资产总额不超过5000万元等三个条件的企业。`

⇒ effective **5%** (25% × 20%) on the whole ≤ CNY 3,000,000 band, flat, through 2027-12-31; the earlier tiered 2022 No.13 rule is subsumed. Art. 5 also fixes the headcount/asset quarterly-average formula and states `小型微利企业的判定以企业所得税年度汇算清缴结果为准。` Art. 2 halves eight surtaxes/property taxes for small-scale VAT taxpayers, 小型微利企业 and 个体户, 2023-01-01 → 2027-12-31.

**Ambiguity.** (i) The 5% is a **settlement-time** determination — a monthly 2026 income-tax expense cannot be booked as 25% × accounting profit nor as a flat 5% without evidencing all three tests. (ii) 小型微利 status is independent of VAT general/small-scale status. (iii) Preferential rates outside this scope (15% high-tech, western region, R&D super-deduction) were **not** researched.

---

## 5. Electronic voucher accounting data standards (电子凭证会计数据标准) and accounting-software rules

| source_id | authority | title | doc_number | published | effective_from | effective_to | jurisdiction | url | fetched |
|---|---|---|---|---|---|---|---|---|---|
| CN-EVOUCHER-2025-9 | 财政部 税务总局 人民银行 国资委 国家档案局 国家标准委 国家电子文件管理部际联席会议办公室 中国民航局 国铁集团（九部门） | 关于推广应用电子凭证会计数据标准的通知 | 财会〔2025〕9号 | 2025-05-19 | 2025-05-19（印发之日） | open | CN | https://www.gov.cn/zhengce/zhengceku/202505/content_7024318.htm | true |
| CN-EVOUCHER-STD-2025 | 财政部会计司 | 电子凭证会计数据标准（推广应用版），9个电子文件包 | 财会〔2025〕9号附件集 | 2025-05-19 | 2025-05-19 | open | CN | https://kjs.mof.gov.cn/zt/kuaijixinxihuajianshe/dzpzkjsjbzshsd/sjbz/202505/t20250519_3964020.htm | true |
| CN-ACCT-SW-2024-12 | 财政部 | 会计软件基本功能和服务规范 | 财会〔2024〕12号 | 2024-07-29 | 2025-01-01 | open | CN | https://www.gov.cn/gongbao/2024/issue_11606/202409/content_6976924.html | true |
| CN-ACCT-INFO-2024-11 | 财政部 | 会计信息化工作规范 | 财会〔2024〕11号 | 2024-07-26（据其被引述上下文，未直接读取） | 2025-01-01 | open | CN | 未定位 | **false** |

**What the standard set actually is (observed by downloading the attachments).** The page publishes **nine** ZIP packages. Each contains: 附件1 指南 (`.docx`), 附件2 元素清单 (`.xlsx`), 附件3 实例文档 (`.xml`), plus an **XBRL taxonomy** directory with `*_cor-20231231.xsd`, `*_entry_point_2023-12-31.xsd` and label/role/presentation linkbases. Verified listing for the 数电票 package:

```
《电子凭证会计数据标准——全面数字化的电子发票（推广应用版）》/
  einv-20231231/einv/einv_cor-20231231.xsd                  [13440]
  einv-20231231/einv/linkbase/einv-20231231_pre.xml         [53560]
  einv-20231231/einv/linkbase/einv-20231231_lab-cn.xml      [45295]
  einv-20231231/einv/linkbase/einv-20231231_rol.xsd         [1587]
  einv-20231231/einv_entry_point_2023-12-31.xsd             [3385]
  附件1：《…》指南.docx                                      [150437]
  附件2：《…》元素清单.xlsx                                  [21558]
  附件3：…/增值税专用发票instance - 示例/einv_spcl_20231231_22442000000921291350.xml [5132]
```

Instance-document root, read from the extracted XML:

```
<xbrli:xbrl … xmlns:einv="http://xbrl.mof.gov.cn/taxonomy/2023-12-31/einv" …>
  <link:schemaRef xlink:href="einv_entry_point_2023-12-31.xsd"/>
```

⇒ **A machine-readable schema exists and is downloadable** — but it is an **XBRL taxonomy dated 2023-12-31** published by MOF as an *accounting* data standard, not a tax-authority invoice-issuance schema. The other eight packages are 数电票(铁路电子客票) `rai-*`, 数电票(航空运输电子客票行程单) `atr-*`, 财政电子票据, 电子非税收入一般缴款书, 银行电子回单, 银行电子对账单, 增值税电子发票(普票+专票) `inv-*`, 国库集中支付电子凭证.

**Formats recognised by the standard (verbatim, 财会〔2025〕9号 §3(1)).**

> `目前电子凭证会计数据标准支持XML格式的数电发票（含增值税专用发票、普通发票、航空运输电子客票行程单、铁路电子客票等）、内嵌XBRL的OFD格式数电发票（含航空运输电子客票行程单、铁路电子客票）、内嵌XML的PDF格式财政电子票据、内嵌XBRL的PDF格式电子非税收入一般缴款书、内嵌XML的PDF或OFD格式国库集中支付电子凭证、内嵌XBRL的OFD格式银行电子回单和银行电子对账单等电子凭证。`

**Accounting-software obligation.** 财会〔2024〕12号 Art. 6: `会计软件应当遵循国家统一发布的电子凭证会计数据标准，在电子凭证输入、处理和输出等环节进行适配…` Art. 47: `本规范自2025年1月1日起施行。《会计核算软件基本功能规范》（财会字〔1994〕27号）同时废止。` The issuing notice gives existing software a 3-year upgrade runway from 2025-01-01; 财会〔2025〕9号 restates the same 3-year rule.

**Where to download.** `https://kjs.mof.gov.cn/zt/kuaijixinxihuajianshe/dzpzkjsjbzshsd/sjbz/202505/t20250519_3964020.htm`. The nine attachments, resolved against `…/sjbz/202505/`, are `P020250617561583232009.zip` (数电票), `P020250519372945377513.zip` (rail), `P020250519372945554296.zip` (air), `P020250519372945742266.zip`, `P020250519372945919678.zip`, `P020250519372946094260.zip`, `P020250519372946251875.zip`, `P020250519372946417875.zip` (VAT e-invoice), `P020250519372946579443.zip` (treasury).

---

## 6. Electronic invoice (全电发票 / 数电票) format standards

| source_id | authority | title | doc_number | published | effective_from | effective_to | jurisdiction | url | fetched |
|---|---|---|---|---|---|---|---|---|---|
| CN-EINV-2024-11 | 国家税务总局 | 关于推广应用全面数字化电子发票的公告 | 国家税务总局公告2024年第11号 | 2024-11-12 | 2024-12-01 | open | CN | https://www.gov.cn/zhengce/zhengceku/202411/content_6989164.htm | true |

**Observed text.** Art. 1: `数电发票是《中华人民共和国发票管理办法》中“电子发票”的一种，是将发票的票面要素全面数字化、号码全国统一赋予、开票额度智能授予、信息通过税务数字账户等方式在征纳主体之间自动流转的新型发票。数电发票与纸质发票具有同等法律效力。` Art. 2: single copy; categories = 电子发票（增值税专用发票／普通发票／航空运输电子客票行程单／铁路电子客票／机动车销售统一发票／二手车销售统一发票）. Art. 4: **20-digit** number. Art. 12: `本公告自2024年12月1日起施行。`

**Format finding (commonly misreported).** 公告2024年第11号 **does not prescribe OFD/XML/PDF**. It prescribes content (票面要素), numbering, quota, red-ink workflow and delivery. The file-format obligation comes from elsewhere:
1. 财会〔2025〕9号 §3(1) — the format matrix quoted in §5 (XML for 数电票; XBRL-in-OFD for 数电票 variants; XML-in-PDF for 财政电子票据; etc.), **fetched**.
2. 国家税务总局《企业自建和第三方电子发票服务平台建设标准规范》 — reportedly requires PDF/OFD/XML support. **Not fetched; UNVERIFIED.**

**Official schema.** A *tax-authority-issued* XSD for the 数电票 issuance payload was **not located: UNVERIFIED**. What is publicly downloadable and verified is the MOF XBRL accounting taxonomy (`einv_entry_point_2023-12-31.xsd`, namespace `http://xbrl.mof.gov.cn/taxonomy/2023-12-31/einv`). Treating that as "the e-invoice schema" is a category error: it carries post-receipt bookkeeping fields such as `WhetherEinvoiceHasBeenBooked`, `MatchingStateBetweenBusinessDocumentsAndVatEinvoice` and `NumberOfAccountingDocuments` that an issuer would never produce.

---

## 7. Consolidated answer for a FY2026 reference period

| Question | Answer for FY2026 | Basis (all fetched) |
|---|---|---|
| VAT standard rate, goods (trading entity) | **13%** | 增值税法 Art. 10(1) |
| VAT reduced rates | **9%** / **6%** | 增值税法 Art. 10(2)/(3) |
| Zero rate | exports; qualifying cross-border services/intangibles | 增值税法 Art. 10(4)/(5) |
| Levy rate (simplified) | **3%** statutory; **1%** for small-scale taxpayers 2026-01-01→2027-12-31, excluding sale/lease of immovable property and transfer of land-use rights; **5%** retained for a closed legacy real-estate list | 增值税法 Art. 11; 2026 No.10 §3(2), §3(3)6 |
| Small-scale threshold | annual taxable sales ≤ **CNY 5,000,000** | 增值税法 Art. 9 |
| Small-scale 起征点 | month **100,000** / quarter **300,000** / per-transaction **1,000** | 2026 No.10 §1 |
| Is the pre-2026 1% basis still valid? | **No** — 财政部 税务总局公告2023年第19号 stopped applying 2026-01-01 | 2026 No.10 §6 + full-text grep |
| CIT headline rate | **25%** | 企业所得税法 Art. 4 |
| CIT small-and-micro | **5% effective** (25% of income × 20%) on ≤ CNY 3,000,000, to 2027-12-31 | 2023 No.12 Art. 3/5 |
| Financial-statement presentation standard for FY2026 | **财会〔2014〕7号** (2026 revision not yet mandatory) | 财会〔2026〕11号 §1 |

---

## 8. Sources I could NOT fetch (explicit)

| Target | Attempted URL | Observed failure |
|---|---|---|
| CAS 1 存货 / CAS 31 现金流量表 full text at MOF | `http://kjs.mof.gov.cn/zhengwuxinxi/zhengcefabu/200805/t20080522_33653.html` | HTTP redirect to `http://www.mof.gov.cn/404.htm` (dead legacy link) |
| CAS 1 at Hainan tax-bureau law library (fallback) | `https://hainan.chinatax.gov.cn/lawlibrary/grsds/29191.jhtml` | `web fetch failed: TypeError: fetch failed` |
| 财政部 税务总局公告2026年第9号 (VAT scope notes) | not located | no URL found; referenced only inside 2026 No.10 |
| 会计信息化工作规范 财会〔2024〕11号 | not located | cited by 财会〔2024〕12号 Art. 1 and 财会〔2025〕9号 §2, both fetched |
| 《企业自建和第三方电子发票服务平台建设标准规范》 | not located | file-format requirement therefore UNVERIFIED |
| 企业会计准则解释第19号（财会〔2025〕32号） | not located at MOF | secondary sources disagree on issue date (2025-12-05 vs 2025-12-19); effective 2026-01-01 per listed-company announcements — **UNVERIFIED** |

---

## 9. Top interpretation risks

1. **Stale VAT preference basis.** 2023年第19号 is still served as `全文有效` and still says it runs to 2027-12-31, but 2026 No.10 §6 terminated pre-2026 domestic VAT preferences except those it lists, and No.19 is **not** in that list. The 1% rate survives, re-enacted in No.10 §3(3)6 with a **different carve-out scope**. Citing No.19 for 2026 is citing a superseded instrument.
2. **CAS 30 version drift inside the same year.** Two texts coexist in December 2026: 财会〔2014〕7号 (mandatory) and 财会〔2026〕11号 (published 2026-07-24, mandatory only 2027/2029/2030 by entity class). A "current as of Dec 2026" scrape will pick up the 2026 text and mis-state FY2026 presentation rules.
3. **Loan-service input VAT.** 实施条例 Art. 21 keeps interest and directly related fees non-deductible "暂" (for the time being). Modelling it as permanent, or as deductible, is wrong without a dated rule.
4. **Small-scale vs 小型微利 conflation.** VAT small-scale (sales ≤ CNY 5,000,000) and CIT 小型微利 (≤3m income, ≤300 staff, ≤50m assets, non-restricted industry) are independent tests with independent evidence. The FIN-001 profile says "general VAT taxpayer", which says nothing about CIT status; M12 must not assume 5%.
5. **E-invoice schema category error.** The only downloadable machine-readable schema is MOF's XBRL accounting taxonomy `einv-20231231`. It is a post-receipt bookkeeping model, not the issuance format. A parser built on it cannot validate a real invoice and will surface accounting annotations as if they were invoice facts.

---

## 10. Machine-readable index

```json
[
  {
    "id": "CN-CAS-BASIC-2006",
    "authority": "财政部",
    "title": "企业会计准则——基本准则",
    "doc_number": "财政部令第33号",
    "published": "2006-02-15",
    "effective_from": "2007-01-01",
    "effective_to": null,
    "jurisdiction": "CN",
    "url": "http://fgk.mof.gov.cn/ui/src/views/law_html/83910.html",
    "fetched": true,
    "evidence_quote": "（2006年2月15日财政部令第33号公布。此版本已被2014年7月23日财政部令第76号《财政部关于修改＜企业会计准则--基本准则＞的决定》修改并重新公布…）；【实施日期】2007年01月01日；第五十条　本准则自2007年1月1日起执行。",
    "ambiguity": "No separate conceptual-framework instrument exists in PRC GAAP; Art.3 makes this the framework ('企业会计准则包括基本准则和具体准则，具体准则的制定应当遵循本准则'). Page is the pre-2014 reprint; consolidated text requires 令第76号."
  },
  {
    "id": "CN-CAS-ORDER-76",
    "authority": "财政部",
    "title": "财政部关于修改《企业会计准则——基本准则》的决定",
    "doc_number": "财政部令第76号",
    "published": "2014-07-23",
    "effective_from": "2014-07-23",
    "effective_to": null,
    "jurisdiction": "CN",
    "url": "https://www.gov.cn/gongbao/content/2014/content_2775514.htm",
    "fetched": true,
    "evidence_quote": "《财政部关于修改〈企业会计准则——基本准则〉的决定》已经财政部部务会议审议通过，现予公布，自公布之日起施行。…将《企业会计准则——基本准则》第四十二条第五项修改为：'（五）公允价值。…' 本决定自发布之日起施行。",
    "ambiguity": "Only substantive change is the fair-value measurement definition. Effective on publication date, not 2007-01-01."
  },
  {
    "id": "CN-CAS-1-2006",
    "authority": "财政部",
    "title": "企业会计准则第1号——存货（38项具体准则之一）",
    "doc_number": "财会〔2006〕3号",
    "published": "2006-02-15",
    "effective_from": "2007-01-01",
    "effective_to": null,
    "jurisdiction": "CN",
    "url": "http://kjs.mof.gov.cn/zhengwuxinxi/zhengcefabu/200805/t20080522_33653.html",
    "fetched": false,
    "evidence_quote": "NOT READ AT SOURCE. Legacy MOF URL now redirects to http://www.mof.gov.cn/404.htm (observed). Survival inferred from two fetched instruments: 财会〔2014〕7号 ('我部于2006年2月25日发布的…（财会[2006]3号）中的《企业会计准则第30号——财务报表列报》同时废止') and 财会〔2017〕22号 ('不再执行…（财会〔2006〕3号）中的《企业会计准则第14号——收入》和《企业会计准则第15号——建造合同》').",
    "ambiguity": "UNVERIFIED full text. Both fetched repeals are standard-specific, implying CAS 1 survives unamended, but that is inference not read. Note date discrepancy: 财会〔2014〕7号 cites the bundle as issued 2006-02-25 while the document date is 2006-02-15."
  },
  {
    "id": "CN-CAS-14-2017",
    "authority": "财政部",
    "title": "企业会计准则第14号——收入",
    "doc_number": "财会〔2017〕22号",
    "published": "2017-07-05",
    "effective_from": "2018-01-01",
    "effective_to": null,
    "jurisdiction": "CN",
    "url": "http://fgk.mof.gov.cn/ui/src/views/law_html/84629.html",
    "fetched": true,
    "evidence_quote": "一、在境内外同时上市的企业以及在境外上市并采用国际财务报告准则或企业会计准则编制财务报表的企业，自2018年1月1日起施行；其他境内上市企业，自2020年1月1日起施行；执行企业会计准则的非上市企业，自2021年1月1日起施行。同时，允许企业提前执行。",
    "ambiguity": "Three staggered effective dates; a single effective_from is misleading. fgk metadata shows 【实施日期】2017年07月05日 (issue date), which is wrong for every entity class. Blogs claim a 2026 CAS 14 / application-guide revision — no MOF instrument found; UNVERIFIED."
  },
  {
    "id": "CN-CAS-30-2014",
    "authority": "财政部",
    "title": "企业会计准则第30号——财务报表列报（2014修订）",
    "doc_number": "财会〔2014〕7号",
    "published": "2014-01-26",
    "effective_from": "2014-07-01",
    "effective_to": null,
    "jurisdiction": "CN",
    "url": "http://fgk.mof.gov.cn/ui/src/views/law_html/73977.html",
    "fetched": true,
    "evidence_quote": "自2014年7月1日起在所有执行企业会计准则的企业范围内施行，鼓励在境外上市的企业提前执行。我部于2006年2月25日发布的…（财会[2006]3号）中的《企业会计准则第30号——财务报表列报》同时废止。",
    "ambiguity": "Superseded only on adoption of 财会〔2026〕11号; for FY2026 this remains the applicable text."
  },
  {
    "id": "CN-CAS-30-2026",
    "authority": "财政部",
    "title": "企业会计准则第30号——财务报表列报（2026修订）",
    "doc_number": "财会〔2026〕11号",
    "published": "2026-07-24",
    "effective_from": "2027-01-01",
    "effective_to": null,
    "jurisdiction": "CN",
    "url": "https://m.mof.gov.cn/zcfb/202608/t20260805_3994927.htm",
    "fetched": true,
    "evidence_quote": "一、在境内外同时上市的企业以及在境外上市并采用国际财务报告会计准则或企业会计准则编制财务报表的企业，自2027年1月1日起执行；其他境内上市企业，自2029年1月1日起执行；执行企业会计准则的非上市企业，自2030年1月1日起执行。同时，允许企业提前执行。二、执行本准则的企业，不再执行…（财会〔2014〕7号）。",
    "ambiguity": "Document dated 2026-07-24, first posted on the MOF policy-release channel 2026-08-05 (page id t20260805), mirrored by Shenzhen Finance Bureau 2026-08-13. MOF page is GBK; verified text read from UTF-8 mirror https://szfb.sz.gov.cn/ywpd/kjgl/tzgg/content/mpost_12934926.html. Three staggered dates: FY2026 must NOT use this text."
  },
  {
    "id": "CN-CAS-31-2006",
    "authority": "财政部",
    "title": "企业会计准则第31号——现金流量表",
    "doc_number": "财会〔2006〕3号",
    "published": "2006-02-15",
    "effective_from": "2007-01-01",
    "effective_to": null,
    "jurisdiction": "CN",
    "url": "http://kjs.mof.gov.cn/zhengwuxinxi/zhengcefabu/200805/t20080522_33653.html",
    "fetched": false,
    "evidence_quote": "NOT READ AT SOURCE (same dead MOF URL as CAS 1). 财会〔2026〕11号 Art.3 (fetched) still cross-refers to '《企业会计准则第31号——现金流量表》' as a live standard; 财会〔2014〕7号 and 财会〔2017〕22号 repeal other standards from the same 2006 bundle without touching CAS 31.",
    "ambiguity": "UNVERIFIED full text. No revision located; the 2006 text is assumed for FY2026 but must be confirmed before freezing a policy pack."
  },
  {
    "id": "CN-SME-CAS-2011",
    "authority": "财政部",
    "title": "小企业会计准则",
    "doc_number": "财会〔2011〕17号",
    "published": "2011-10-18",
    "effective_from": "2013-01-01",
    "effective_to": null,
    "jurisdiction": "CN",
    "url": "https://www.gov.cn/gongbao/content/2012/content_2121709.htm",
    "fetched": true,
    "evidence_quote": "现予印发，自2013年1月1日起在小企业范围内施行，鼓励小企业提前执行。我部于2004年4月27日发布的《小企业会计制度》（财会〔2004〕2号）同时废止。第二条 …符合《中小企业划型标准规定》所规定的小型企业标准的企业。下列三类小企业除外：（一）股票或债券在市场上公开交易的小企业。（二）金融机构或其他具有金融性质的小企业。（三）企业集团内的母公司和子公司。",
    "ambiguity": "Eligibility depends on industry-specific 《中小企业划型标准规定》 thresholds not reproduced here. Art.3 forbids switching out of full CAS ('不得转为执行本准则'). Commercial '小企业会计准则（2026年版）' titles are compilations, not MOF revisions — no revision verified."
  },
  {
    "id": "CN-VAT-LAW",
    "authority": "全国人民代表大会常务委员会 / 中华人民共和国主席",
    "title": "中华人民共和国增值税法",
    "doc_number": "主席令第四十一号",
    "published": "2024-12-25",
    "effective_from": "2026-01-01",
    "effective_to": null,
    "jurisdiction": "CN",
    "url": "https://www.gov.cn/yaowen/liebiao/202412/content_6994557.htm",
    "fetched": true,
    "evidence_quote": "第三十八条　本法自2026年1月1日起施行。《中华人民共和国增值税暂行条例》同时废止。第十条 增值税税率：（一）…税率为百分之十三。（二）…税率为百分之九…（三）…税率为百分之六。（四）纳税人出口货物，税率为零… 第十一条 适用简易计税方法计算缴纳增值税的征收率为百分之三。第九条 本法所称小规模纳税人，是指年应征增值税销售额未超过五百万元的纳税人。",
    "ambiguity": "Law states only a 3% levy rate (Art.11) yet 5% survives for legacy real-estate items via 财政部 税务总局公告2026年第10号 — reading the Law alone understates the rate set. The gov.cn page carries the law text without the 主席令 header; the order number was verified separately on npc.gov.cn."
  },
  {
    "id": "CN-VAT-LAW-ORDER",
    "authority": "中华人民共和国主席",
    "title": "中华人民共和国主席令（第四十一号）",
    "doc_number": "主席令第四十一号",
    "published": "2024-12-25",
    "effective_from": null,
    "effective_to": null,
    "jurisdiction": "CN",
    "url": "http://www.npc.gov.cn/c2/c30834/202412/t20241225_442015.html",
    "fetched": true,
    "evidence_quote": "中华人民共和国主席令 第四十一号 《中华人民共和国增值税法》已由中华人民共和国第十四届全国人民代表大会常务委员会第十三次会议于2024年12月25日通过，现予公布，自2026年1月1日起施行。中华人民共和国主席 习近平 2024年12月25日",
    "ambiguity": "Promulgation order only; article text is on the gov.cn page CN-VAT-LAW."
  },
  {
    "id": "CN-VAT-REG-826",
    "authority": "国务院",
    "title": "中华人民共和国增值税法实施条例",
    "doc_number": "国务院令第826号",
    "published": "2025-12-25",
    "effective_from": "2026-01-01",
    "effective_to": null,
    "jurisdiction": "CN",
    "url": "https://fgk.chinatax.gov.cn/zcfgk/c100010/c5246349/content.html",
    "fetched": true,
    "evidence_quote": "《中华人民共和国增值税法实施条例》已经2025年12月19日国务院第75次常务会议通过，现予公布，自2026年1月1日起施行。总理 李强 2025年12月25日 … 第五十四条　本条例自2026年1月1日起施行。第二十一条 纳税人购进贷款服务的利息支出，及其向贷款方支付的与该贷款服务直接相关的投融资顾问费、手续费、咨询费等费用支出，对应的进项税额暂不得从销项税额中抵扣。",
    "ambiguity": "Signed 2025-12-25, publicly released 2025-12-30 (Xinhua), effective 2026-01-01. Six chapters, 54 articles. Art.21 keeps loan-service input VAT non-deductible '暂' — explicitly temporary, so a 2026 pack must pin it by date."
  },
  {
    "id": "CN-VAT-2026-10",
    "authority": "财政部 税务总局",
    "title": "关于增值税法施行后增值税优惠政策衔接事项的公告",
    "doc_number": "财政部 税务总局公告2026年第10号",
    "published": "2026-01-30",
    "effective_from": "2026-01-01",
    "effective_to": "2027-12-31",
    "jurisdiction": "CN",
    "url": "https://fgk.chinatax.gov.cn/zcfgk/c102416/c5247434/content.html",
    "fetched": true,
    "evidence_quote": "一、增值税起征点标准 自2026年1月1日至2027年12月31日，小规模纳税人发生应税交易，起征点标准如下：（一）以一个月为一个计税期间的，起征点为月销售额10万元。以一个季度为一个计税期间的，起征点为季度销售额30万元。（二）按次纳税的，起征点为每次（日）销售额1000元。… 三（三）6. 自2026年1月1日至2027年12月31日，小规模纳税人发生除销售、出租不动产或者转让土地使用权之外的增值税应税交易，依照3%征收率减按1%征收率征收增值税… 六、本公告自2026年1月1日起实施。除本公告和增值税法、增值税法实施条例、《财政部 税务总局关于个人销售住房增值税政策的公告》（…2025年第17号）外，在2025年12月31日前制发文件规定的国内环节增值税优惠政策同时停止执行。",
    "ambiguity": "THE 2026 OPERATIVE INSTRUMENT for VAT preferences, yet dated 2026-01-30 — retroactive to 2026-01-01, leaving January 2026 filings uncertain at the time. The 1% scope changed: it now carves out sale/lease of immovable property and transfer of land-use rights. The single effective_to above applies to section 1 and section 3 only; several exemption lists are open-ended from 2026-01-01."
  },
  {
    "id": "CN-VAT-2026-9",
    "authority": "财政部 税务总局",
    "title": "关于增值税征税具体范围有关事项的公告（附件1 适用9%税率货物范围注释；附件2 销售服务、无形资产、不动产注释）",
    "doc_number": "财政部 税务总局公告2026年第9号",
    "published": null,
    "effective_from": null,
    "effective_to": null,
    "jurisdiction": "CN",
    "url": null,
    "fetched": false,
    "evidence_quote": "NOT FETCHED. Referenced verbatim inside the fetched text of 财政部 税务总局公告2026年第10号: '《财政部 税务总局关于增值税征税具体范围有关事项的公告》（财政部 税务总局公告2026年第9号）附件1《适用9%增值税税率货物范围注释》中的农产品' and '…附件2《销售服务、无形资产、不动产注释》'.",
    "ambiguity": "UNVERIFIED. It is the binding scope document deciding 13% vs 9% goods classification and service-category boundaries. Without it, classification of any specific SKU is not source-backed."
  },
  {
    "id": "CN-VAT-2023-19",
    "authority": "财政部 税务总局",
    "title": "关于增值税小规模纳税人减免增值税政策的公告",
    "doc_number": "财政部 税务总局公告2023年第19号",
    "published": "2023-08-01",
    "effective_from": "2023-01-01",
    "effective_to": "2027-12-31",
    "jurisdiction": "CN",
    "url": "https://fgk.chinatax.gov.cn/zcfgk/c102416/c5210457/content.html",
    "fetched": true,
    "evidence_quote": "一、对月销售额10万元以下（含本数）的增值税小规模纳税人，免征增值税。二、增值税小规模纳税人适用3%征收率的应税销售收入，减按1%征收率征收增值税；适用3%预征率的预缴增值税项目，减按1%预征率预缴增值税。三、本公告执行至2027年12月31日。",
    "ambiguity": "STALE-BUT-ONLINE HAZARD. Its face says it runs to 2027-12-31, but 财政部 税务总局公告2026年第10号 section 6 stops all pre-2026-01-01 domestic VAT preference documents except those it lists, and '2023年第19号' appears nowhere in that document (verified by full-text grep). The fgk page still renders '全文有效'. Do not cite this as the 2026 basis."
  },
  {
    "id": "CN-CIT-LAW",
    "authority": "全国人民代表大会（经全国人大常委会两次修正）",
    "title": "中华人民共和国企业所得税法",
    "doc_number": "主席令第63号（2007）；2017-02-24、2018-12-29修正",
    "published": "2007-03-16",
    "effective_from": "2008-01-01",
    "effective_to": null,
    "jurisdiction": "CN",
    "url": "https://fgk.chinatax.gov.cn/zcfgk/c100009/c5193018/content.html",
    "fetched": true,
    "evidence_quote": "第四条　企业所得税的税率为25％。非居民企业取得本法第三条第三款规定的所得，适用税率为20％。第一条 …在中华人民共和国境内，企业和其他取得收入的组织（以下统称企业）为企业所得税的纳税人…个人独资企业、合伙企业不适用本法。",
    "ambiguity": "fgk marks '全文有效' with 成文日期 2018-12-29 (the consolidation date, not the 2007 enactment). The 20% figure is the statutory rate for Art.3(3) non-resident income; treaty/implementation reduction to 10% is a separate question not researched here."
  },
  {
    "id": "CN-CIT-SME-2023-12",
    "authority": "财政部 税务总局",
    "title": "关于进一步支持小微企业和个体工商户发展有关税费政策的公告",
    "doc_number": "财政部 税务总局公告2023年第12号",
    "published": "2023-08-02",
    "effective_from": "2023-01-01",
    "effective_to": "2027-12-31",
    "jurisdiction": "CN",
    "url": "http://fgk.mof.gov.cn/ui/src/views/law_html/1718939930546208769.html",
    "fetched": true,
    "evidence_quote": "三、对小型微利企业减按25%计算应纳税所得额，按20%的税率缴纳企业所得税政策，延续执行至2027年12月31日。五、本公告所称小型微利企业，是指从事国家非限制和禁止行业，且同时符合年度应纳税所得额不超过300万元、从业人数不超过300人、资产总额不超过5000万元等三个条件的企业。… 小型微利企业的判定以企业所得税年度汇算清缴结果为准。",
    "ambiguity": "Retroactive: published 2023-08-02 with effect from 2023-01-01. Effective burden is 5% (25% x 20%) only for entities meeting all three tests, settled at annual reconciliation — so a monthly 2026 income-tax expense cannot be derived by applying 5% or 25% to accounting profit."
  },
  {
    "id": "CN-EVOUCHER-2025-9",
    "authority": "财政部 税务总局 中国人民银行 国务院国资委 国家档案局 国家标准委 国家电子文件管理部际联席会议办公室 中国民航局 中国国家铁路集团有限公司",
    "title": "关于推广应用电子凭证会计数据标准的通知",
    "doc_number": "财会〔2025〕9号",
    "published": "2025-05-19",
    "effective_from": "2025-05-19",
    "effective_to": null,
    "jurisdiction": "CN",
    "url": "https://www.gov.cn/zhengce/zhengceku/202505/content_7024318.htm",
    "fetched": true,
    "evidence_quote": "决定自本通知印发之日起，在全国范围推广应用电子凭证会计数据标准。… 目前电子凭证会计数据标准支持XML格式的数电发票（含增值税专用发票、普通发票、航空运输电子客票行程单、铁路电子客票等）、内嵌XBRL的OFD格式数电发票（含航空运输电子客票行程单、铁路电子客票）、内嵌XML的PDF格式财政电子票据、内嵌XBRL的PDF格式电子非税收入一般缴款书、内嵌XML的PDF或OFD格式国库集中支付电子凭证、内嵌XBRL的OFD格式银行电子回单和银行电子对账单等电子凭证。",
    "ambiguity": "The only verified instrument stating the file-format matrix — and it describes what the accounting data standard supports, not what the tax authority mandates for issuance. Signature block reads 2025年5月9日 while gov.cn 成文日期 is 2025年05月19日 (10-day inconsistency present in the sources)."
  },
  {
    "id": "CN-EVOUCHER-STD-2025",
    "authority": "财政部会计司",
    "title": "电子凭证会计数据标准（推广应用版）— 9 packages",
    "doc_number": "财会〔2025〕9号附件集",
    "published": "2025-05-19",
    "effective_from": "2025-05-19",
    "effective_to": null,
    "jurisdiction": "CN",
    "url": "https://kjs.mof.gov.cn/zt/kuaijixinxihuajianshe/dzpzkjsjbzshsd/sjbz/202505/t20250519_3964020.htm",
    "fetched": true,
    "evidence_quote": "财政部会计司组织专家团队在前期《电子凭证会计数据标准（试行版）》的基础上修订形成了《电子凭证会计数据标准——全面数字化的电子发票（推广应用版）》…现予以公布。每一类…为电子文件包形式，同时还配套三项说明性文件（指南、元素清单和实例文档）。 [Verified by download] einv-20231231/einv/einv_cor-20231231.xsd [13440]; einv-20231231/einv_entry_point_2023-12-31.xsd [3385]; 附件1 指南.docx; 附件2 元素清单.xlsx; 附件3 实例文档/einv_spcl_20231231_22442000000921291350.xml",
    "ambiguity": "Taxonomy is versioned 2023-12-31 although published 2025-05-19 as the promotion/application version replacing an earlier trial version. A 2026 pack must pin taxonomy version einv-20231231 and the entry-point XSD, not just the 2025 standard. The e-invoice package file is P020250617561583232009.zip (dated 2025-06-17) while the page is dated 2025-05-19 — attachments were revised after publication."
  },
  {
    "id": "CN-EINV-2024-11",
    "authority": "国家税务总局",
    "title": "关于推广应用全面数字化电子发票的公告",
    "doc_number": "国家税务总局公告2024年第11号",
    "published": "2024-11-12",
    "effective_from": "2024-12-01",
    "effective_to": null,
    "jurisdiction": "CN",
    "url": "https://www.gov.cn/zhengce/zhengceku/202411/content_6989164.htm",
    "fetched": true,
    "evidence_quote": "一、数电发票是《中华人民共和国发票管理办法》中'电子发票'的一种…数电发票与纸质发票具有同等法律效力。四、数电发票的号码为20位… 十二、本公告自2024年12月1日起施行。",
    "ambiguity": "Widely misquoted as prescribing OFD/XML/PDF; it does not — it prescribes content, 20-digit numbering, quota, red-ink workflow and delivery. No official XSD for the issuance payload was located. Published date also circulates as 2024-11-22 in some databases vs 2024-11-12 on gov.cn 成文日期."
  }
]
```

