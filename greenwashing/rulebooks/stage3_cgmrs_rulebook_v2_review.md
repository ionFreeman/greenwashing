# Stage 3 CG-MRS Rulebook Review Document

- **Generated (UTC):** 2026-11-22T23:28:03.333084+00:00
- **Synthesizing Model:** `gemini-4-neon`
- **Thinking Level:** `high`
- **Temperature:** `None`
- **Seed File:** `C:\Users\ion\git\GreenwashingTriples\greenwashing\seed_set\greenwashing-humanannotated-integrated.json`
- **Diagnostics File:** `C:\Users\ion\git\GreenwashingTriples\greenwashing\round3_convergence_run\eval\qwen_round3_iter_2_prompt_upgrade_diagnostics.json`
- **Total Rules Synthesized:** 7
- **Total Compile Errors:** 0 (patterns + negative patterns)
- **Total ReDoS Warnings:** 0 (patterns + negative patterns)
- **Total Polarity Warnings:** 0 (unmatchable gap polarity)
- **Total Dead Rules (0 Sample Positive Hits):** 3

---

## Regulatory Risk (7 Rules)

### `RR_01_mandatory_climate_disclosure_statutes`
- **Description:** Captures named mandatory climate and sustainability disclosure statutes and regulatory frameworks (SEC climate disclosure rules, California SB 253 and SB 261, EU CSRD/CSDDD/ESRS, and ISSB/IFRS S1-S2) when linked to compliance obligations, reporting burdens, assurance requirements, penalties, or adverse financial impacts.
- **Expansion Mode:** `paragraph`
- **Anchor Lexicon:** `SEC climate disclosure rules, SB 253, SB 261, Climate Corporate Data Accountability Act, Climate-Related Financial Risk Act, CSRD, CSDDD, Corporate Sustainability Reporting Directive, ESRS, ISSB, IFRS S1, IFRS S2`
- **Rationale:** Covers the core mandatory climate disclosure statutes specified in the taxonomy and Positive Seed #19 while requiring explicit compliance, reporting, or financial-impact predicates so bare informational references like Stage 2 FP #9 (Uber CSRD mention) and FP #12 (Goldman Sachs California summary) are not falsely matched, and vetoes tax, privacy, healthcare, and non-climate EHS distractors (FP #3, #10).
- **Pattern Linter Status:** [OK] Valid syntax, safe polarity, no unbounded wildcards
- **Packet Smoke Test:** Positives: 0/25 retained (triggered=0, vetoed=0) | FPs: 0/15 leaked (triggered=0, vetoed=0) | [WARN] DEAD RULE (0 sampled positive hits)

```regex
\b(?:(?:(?:sec|securities\s+and\s+exchange\s+commission)\W+(?:\w+\W+){0,12}climate(?:-related)?\W+(?:\w+\W+){0,5}(?:disclosures?|reporting|rules?|regulations?)|(?:sb\s*253|sb\s*261|senate\s+bill\s+(?:253|261)|climate\s+corporate\s+data\s+accountability|climate-related\s+financial\s+risk\s+act)|(?:csrd|csddd|corporate\s+sustainability\s+(?:reporting|due\s+diligence)\s+directive|european\s+sustainability\s+reporting\s+standards?|esrs)|(?:issb|international\s+sustainability\s+standards\s+board|ifrs\s+s[12]))\W+(?:\w+\W+){0,25}\b(?:requir(?:e|es|ed|ing)|mandat(?:e|es|ed|ing)|disclos(?:e|es|ed|ing|ures?)|report(?:ing|s)?|assurance|attestation|compliance|costs?|burdens?|penalties|fines?|litigation|risks?|scope\s+[123]|emissions?|material(?:ly)?|adversely)\b|(?:compliance\s+(?:costs?|burdens?|obligations?|risks?|challenges?)|reporting\s+(?:obligations?|requirements?|burdens?|costs?)|disclosure\s+(?:obligations?|requirements?|rules?|mandates?)|assurance\s+requirements?|penalties|fines?|adversely\s+(?:affect|impact))\W+(?:\w+\W+){0,20}\b(?:sec\W+(?:\w+\W+){0,6}climate|sb\s*253|sb\s*261|senate\s+bill\s+(?:253|261)|climate\s+corporate\s+data\s+accountability|climate-related\s+financial\s+risk\s+act|csrd|csddd|corporate\s+sustainability\s+(?:reporting|due\s+diligence)\s+directive|esrs|issb|ifrs\s+s[12])\b|new\s+or\s+updated\s+regulated\s+disclosure\s+requirements\W+(?:\w+\W+){0,15}\b(?:esg|climate|sustainability|revisions?)\b) 
```

**Negative Patterns (Vetoes):**
- `\b(?:gdpr|general\s+data\s+protection\s+regulation|ccpa|data\s+privacy)\b`
- `\b(?:pillar\s+two|oecd(?:/g20)?|provision\s+for\s+income\s+taxes|income\s+tax\s+returns?)\b`
- `\b(?:medicare|medicaid|affordable\s+care\s+act|pharmaceutical\s+product\s+pricing|fda)\b`
- `\b(?:pfas|cercla|superfund|hazardous\s+waste|rohs|osha|conflict\s+minerals)\b`

### `RR_02_epa_and_federal_ghg_standards`
- **Description:** Identifies concrete greenhouse gas emissions rules, standards, and formal rulemaking actions by environmental and sectoral regulators (EPA, Clean Air Act, CARB, FAA, ICAO, NHTSA) governing power sector, aircraft, tailpipe, and industrial GHG emissions.
- **Expansion Mode:** `paragraph`
- **Anchor Lexicon:** `EPA, Environmental Protection Agency, Clean Air Act, CARB, California Air Resources Board, FAA, ICAO, NHTSA, GHG emissions standards, power sector GHG rules`
- **Rationale:** Directly motivated by Positive Seeds #11 (Berkshire Hathaway EPA power-sector GHG rules) and #21 (FedEx EPA/FAA/ICAO aircraft GHG standards). Excludes generic hypothetical GHG statements lacking agency rulemaking anchors (Stage 2 FP #2, #6) and actively vetoes speculative EPA phrasing and aviation SAF/CORSIA cost-pass-through passages (FP #8) as well as non-GHG environmental statutes.
- **Pattern Linter Status:** [OK] Valid syntax, safe polarity, no unbounded wildcards
- **Packet Smoke Test:** Positives: 2/25 retained (triggered=2, vetoed=0) | FPs: 0/15 leaked (triggered=0, vetoed=0)

```regex
\b(?:(?:epa|environmental\s+protection\s+agency|clean\s+air\s+act|carb|california\s+air\s+resources\s+board|faa|icao|nhtsa)\W+(?:\w+\W+){0,15}\b(?:finaliz(?:e|es|ed|ing)|adopt(?:s|ed|ing)?|promulgat(?:e|es|ed|ing)|issu(?:e|es|ed|ing)|propos(?:e|es|ed|ing)|enforc(?:e|es|ed|ing)|implement(?:s|ed|ing)?|address(?:es|ed|ing)?|establish(?:es|ed|ing)?|rule(?:s|making)?|standards?|regulations?|limits?)\W+(?:\w+\W+){0,15}\b(?:greenhouse\s+gas(?:es)?|ghg|carbon\s+dioxide|co2|methane|climate\s+change|tailpipe\s+emissions?|aircraft\s+(?:and\s+aircraft\s+engine\s+)?(?:ghg\s+)?emissions?|power\s+(?:plant|sector)\s+emissions?)\b|(?:greenhouse\s+gas(?:es)?|ghg|carbon\s+dioxide|methane)\W+(?:\w+\W+){0,12}\b(?:standards?|rules?|regulations?|limits?|rulemaking)\W+(?:\w+\W+){0,15}\b(?:epa|environmental\s+protection\s+agency|clean\s+air\s+act|carb|california\s+air\s+resources\s+board|faa|icao|nhtsa)\b) 
```

**Negative Patterns (Vetoes):**
- `\b(?:pfas|cercla|superfund|rcra|clean\s+water\s+act|hazardous\s+waste|wastewater|stormwater|asbestos|rohs|osha)\b`
- `\b(?:refueleu|sustainable\s+aviation\s+fuel|non-carbon\s+dioxide\s+aviation|corsia)\b`
- `\bcould\s+determine\s+to\s+regulate\b`
- `\b(?:non-ghg|lead\s+and\s+copper|drinking\s+water\s+standards?|toxic\s+substances\s+control\s+act)\b`

### `RR_03_carbon_pricing_and_emissions_trading`
- **Description:** Extracts disclosures of government-mandated carbon pricing mechanisms, including carbon taxes, border carbon adjustments (CBAM), emissions trading systems (EU ETS, RGGI, Cap-and-Trade), and low-carbon or clean fuel standards (LCFS) paired with compliance obligations or financial impacts.
- **Expansion Mode:** `paragraph`
- **Anchor Lexicon:** `carbon tax, carbon pricing, CBAM, carbon border adjustment mechanism, EU ETS, emissions trading system, cap-and-trade, RGGI, LCFS, low-carbon fuel standard, clean fuel standard`
- **Rationale:** Targets the core carbon pricing, cap-and-trade, ETS, CBAM, and LCFS compliance obligations required by the Regulatory Risk specification while vetoing voluntary or internal shadow carbon pricing, general corporate income tax legislation (Stage 2 FP #3), non-climate packaging levies/EPR (FP #5), and CORSIA/ReFuelEU aviation fuel passages (FP #8).
- **Pattern Linter Status:** [OK] Valid syntax, safe polarity, no unbounded wildcards
- **Packet Smoke Test:** Positives: 0/25 retained (triggered=0, vetoed=0) | FPs: 0/15 leaked (triggered=0, vetoed=0) | [WARN] DEAD RULE (0 sampled positive hits)

```regex
\b(?:(?:carbon\s+(?:tax(?:es|ation)?|pric(?:e|es|ing)|lev(?:y|ies)|border\s+adjustment(?:\s+mechanism)?|fees?)|cbam|(?:eu|european\s+union|uk|china|national)\s+ets|emissions?\s+trading\s+(?:system|scheme|program)s?|cap-and-trade|cap\s+and\s+trade|rggi|regional\s+greenhouse\s+gas\s+initiative|low-carbon\s+fuel\s+standards?|lcfs|clean\s+fuel\s+(?:standards?|regulations?))\W+(?:\w+\W+){0,25}\b(?:compliance|obligations?|allowances?|credits?|costs?|expenses?|fees?|taxes?|mandat(?:e|es|ed|ing)|requir(?:e|es|ed|ing)|regulat(?:ion|ions|ory)|penalties|caps?|limits?|emissions?|adversely|material(?:ly)?)\b|(?:compliance|obligations?|allowances?|costs?|fees?|mandat(?:e|es|ed|ing)|requir(?:e|es|ed|ing)|regulat(?:ion|ions|ory)|penalties|impos(?:e|es|ed|ing)|enact(?:ed|ing)?|subject\s+to)\W+(?:\w+\W+){0,20}\b(?:carbon\s+(?:tax(?:es|ation)?|pric(?:e|es|ing)|lev(?:y|ies)|border\s+adjustment(?:\s+mechanism)?)|cbam|(?:eu|european\s+union|uk|china|national)\s+ets|emissions?\s+trading\s+(?:system|scheme|program)s?|cap-and-trade|cap\s+and\s+trade|rggi|regional\s+greenhouse\s+gas\s+initiative|low-carbon\s+fuel\s+standards?|lcfs|clean\s+fuel\s+(?:standards?|regulations?))\b) 
```

**Negative Patterns (Vetoes):**
- `\b(?:internal\s+carbon\s+pric(?:e|ing)|shadow\s+carbon\s+pric(?:e|ing)|voluntary\s+carbon\s+(?:credits?|offsets?|markets?))\b`
- `\b(?:refueleu|sustainable\s+aviation\s+fuel|corsia)\b`
- `\b(?:provision\s+for\s+income\s+taxes|income\s+tax\s+returns?|pillar\s+two|oecd(?:/g20)?|trade\s+sanctions?|customs\s+dut(?:y|ies))\b`
- `\b(?:extended\s+producer\s+responsibility|plastic\s+packaging\s+lev(?:y|ies)|caloric\s+sweeteners?)\b`

### `RR_04_fuel_economy_and_energy_policy_mandates`
- **Description:** Captures regulatory fuel economy standards (CAFE), zero-emission vehicle (ZEV) mandates, renewable portfolio or alternative energy policies, and governmental GHG policies that restrict fossil fuel production or increase operational and compliance costs.
- **Expansion Mode:** `paragraph`
- **Anchor Lexicon:** `fuel economy standards, CAFE standards, zero-emission vehicles, ZEV mandates, renewable portfolio standards, alternative energy policy, government policies to reduce GHG emissions`
- **Rationale:** Directly motivated by Positive Seeds #16 (Costco fuel economy and ZEV public policies), #18 (Exxon government policies reducing GHG emissions and restricting production or raising compliance costs), and #23 (Altria alternative energy policy requirements). Avoids matching purely market-driven technology demand shifts (Stage 2 FP #14) and vetoes aviation SAF/CORSIA (FP #8), healthcare (FP #10), and trade tariffs.
- **Pattern Linter Status:** [OK] Valid syntax, safe polarity, no unbounded wildcards
- **Packet Smoke Test:** Positives: 3/25 retained (triggered=3, vetoed=0) | FPs: 0/15 leaked (triggered=0, vetoed=0)

```regex
\b(?:(?:fuel\s+economy\s+standards?|cafe\s+standards?|zero-emission\s+(?:and\s+alternative\s+fuel\s+)?vehicles?|zev\s+(?:mandates?|standards?|regulations?)|clean\s+energy\s+(?:mandates?|standards?)|renewable\s+portfolio\s+standards?|alternative\s+energy\s+polic(?:y|ies))\W+(?:\w+\W+){0,25}\b(?:regulations?|public\s+policies|mandates?|requirements?|laws?|climate\s+change|greenhouse\s+gas|ghg|profitability|compliance|costs?|capital\s+expenditures?|operations?)\b|government(?:al)?\s+policies\W+(?:\w+\W+){0,15}\b(?:reduce|limit|curtail|restrict|regulate)\W+(?:\w+\W+){0,6}\b(?:greenhouse\s+gas(?:es)?|ghg|carbon)\s+emissions?\W+(?:\w+\W+){0,20}\b(?:restrict(?:s|ing)?|limit(?:s|ing)?|increase(?:s|ing)?|compliance|reporting|production|costs?)\b) 
```

**Negative Patterns (Vetoes):**
- `\b(?:refueleu|sustainable\s+aviation\s+fuel|non-carbon\s+dioxide\s+aviation|corsia)\b`
- `\b(?:pfas|cercla|superfund|hazardous\s+waste|clean\s+water\s+act|osha|rohs)\b`
- `\b(?:medicare|medicaid|pharmaceutical|fda|healthcare\s+reform)\b`
- `\b(?:trade\s+sanctions?|customs\s+tariffs?|antidumping|import\s+tariffs?)\b`

### `RR_05_climate_esg_regulatory_compliance_and_reporting_risks`
- **Description:** Identifies risk disclosures describing evolving, conflicting, or prescriptive climate, ESG, and sustainability laws, regulations, and mandatory reporting obligations that create regulatory uncertainty, operational restrictions, scrutiny, or heightened compliance burdens and costs.
- **Expansion Mode:** `paragraph`
- **Anchor Lexicon:** `sustainability laws, ESG regulatory frameworks, prescriptive reporting, climate change legislation, regulatory uncertainty, operational restrictions, compliance burdens, sustainability disclosures scrutiny`
- **Rationale:** Motivated by Positive Seeds #15 (Emerson prescriptive ESG reporting and climate legislation regulatory uncertainty), #20 (Applied Materials regulatory scrutiny of GHG/sustainability disclosures), #23 (Altria climate/sustainability disclosure obligations and compliance costs), and #25 (Medtronic conflicting sustainability laws increasing compliance burdens). Precisely avoids generic boilerplate and cross-references (Stage 2 FP #1, #2, #4, #6, #11, #13, #15) as well as FP #8, #9, and #12.
- **Pattern Linter Status:** [OK] Valid syntax, safe polarity, no unbounded wildcards
- **Packet Smoke Test:** Positives: 3/25 retained (triggered=3, vetoed=0) | FPs: 0/15 leaked (triggered=0, vetoed=0)

```regex
\b(?:(?:(?:sustainability(?:-related)?|esg(?:-related)?|environmental,\s+social,?\s+and\s+governance|non-financial)\W+(?:\w+\W+){0,8}\b(?:laws?|regulations?|regulatory\s+(?:frameworks?|requirements?|obligations?|standards?)|disclosure\s+(?:frameworks?|requirements?|obligations?|rules?|standards?)|reporting\s+(?:frameworks?|requirements?|obligations?|standards?))|(?:laws?|regulations?|legal\s+and\s+regulatory\s+requirements?|regulated\s+disclosure\s+requirements?|disclosure\s+(?:obligations?|frameworks?)|prescriptive\s+reporting)\W+(?:\w+\W+){0,14}\b(?:sustainability(?:-related)?|esg(?:-related)?|environmental,\s+social,?\s+and\s+governance|non-financial))\W+(?:\w+\W+){0,25}\b(?:compliance\s+(?:costs?|burdens?|risks?|requirements?|obligations?)|regulatory\s+(?:uncertainty|risks?|frameworks?|standards?)|operational\s+restrictions?|revisions?|scrutiny|penalties|fines?|litigation|reputation(?:al)?|adversely\s+(?:affect|impact)|increase(?:s|d|ing)?\W+(?:\w+\W+){0,6}(?:costs?|burdens?|expenses?))\b|scrutiny\W+(?:\w+\W+){0,10}\b(?:greenhouse\s+gas(?:es)?|ghg|climate(?:-related)?|sustainability|esg)\W+(?:\w+\W+){0,20}\b(?:laws?|regulations?|regulators?|disclosures?)\b|(?:climate\s+change|greenhouse\s+gas|ghg)\s+(?:legislation|regulations?|laws?)\W+(?:\w+\W+){0,15}\b(?:regulatory\s+uncertainty|operational\s+restrictions?|compliance\s+(?:burdens?|requirements?|risks?))\b) 
```

**Negative Patterns (Vetoes):**
- `\b(?:refueleu|sustainable\s+aviation\s+fuel|non-carbon\s+dioxide\s+aviation|corsia)\b`
- `\b(?:extended\s+producer\s+responsibility|pfas|cercla|superfund|hazardous\s+waste|osha|rohs)\b`
- `\b(?:gdpr|general\s+data\s+protection\s+regulation|data\s+privacy|cybersecurity)\b`
- `\b(?:monitor(?:ing)?\W+(?:\w+\W+){0,6}\bdevelopments\b|refer\s+to\s+item\s+1a)\b`
- `\b(?:medicare|medicaid|pharmaceutical|fda|pillar\s+two|oecd)\b`

### `RR_06_climate_and_esg_litigation_enforcement`
- **Description:** Captures tort and statutory climate change lawsuits, greenwashing claims, ESG-related regulatory investigations, administrative proceedings, enforcement fines and penalties, and anti-ESG legislation or retaliatory governmental actions.
- **Expansion Mode:** `paragraph`
- **Anchor Lexicon:** `climate change litigation, greenwashing, ESG lawsuits, regulatory proceedings, regulatory fines and penalties, administrative proceedings, anti-ESG legislation, retaliatory legislative treatment, state attorneys general`
- **Rationale:** Motivated by Positive Seeds #1 (PepsiCo climate/sustainability litigation, regulatory inquiries, and anti-ESG legislation) and #25 (Medtronic sustainability regulatory fines and penalties) alongside the taxonomy target of tort/statutory climate litigation. Actively vetoes third-party litigation challenging California statutes (Stage 2 FP #12), EPR fines (FP #5), and non-climate litigation such as tax, patent, antitrust, product liability, and contamination (FP #10).
- **Pattern Linter Status:** [OK] Valid syntax, safe polarity, no unbounded wildcards
- **Packet Smoke Test:** Positives: 1/25 retained (triggered=1, vetoed=0) | FPs: 0/15 leaked (triggered=1, vetoed=1)

```regex
\b(?:(?:climate(?:\s+change|-related)?|greenhouse\s+gas(?:es)?|ghg|carbon\s+emissions?|esg(?:-related)?|environmental,\s+social,?\s+and\s+governance|sustainability(?:-related)?|greenwashing)\W+(?:\w+\W+){0,22}\b(?:litigation|lawsuits?|legal\s+(?:proceedings?|actions?|claims?)|class\s+actions?|tort\s+(?:claims?|actions?|liability)|regulatory\s+(?:proceedings?|inquiries|investigations?|enforcement|fines?|penalties|actions?)|enforcement\s+actions?|administrative\s+proceedings?|civil\s+(?:or\s+criminal\s+)?(?:penalties|sanctions))\b|(?:litigation|lawsuits?|legal\s+(?:proceedings?|actions?)|class\s+actions?|regulatory\s+(?:proceedings?|inquiries|investigations?|enforcement|fines?|penalties)|enforcement\s+actions?|administrative\s+proceedings?)\W+(?:\w+\W+){0,18}\b(?:climate(?:\s+change|-related)?|greenhouse\s+gas(?:es)?|ghg|carbon\s+emissions?|esg(?:-related)?|sustainability(?:-related)?|greenwashing)\b|anti-esg\s+(?:legislation|laws?|bills?|regulations?|policies|initiatives?|boycotts?|investigations?)|retaliatory\s+legislative\s+treatment|state\s+attorneys?\s+general\W+(?:\w+\W+){0,12}\b(?:esg|climate|sustainability|emissions?)\b) 
```

**Negative Patterns (Vetoes):**
- `\blitigation\s+challenging\s+(?:such|those|these)\s+(?:laws?|rules?|regulations?)\b`
- `\b(?:patent\s+infringement|antitrust|product\s+liability|tax[- ]related\s+litigation|securities\s+fraud)\b`
- `\b(?:extended\s+producer\s+responsibility|pfas|cercla|superfund|hazardous\s+waste|environmental\s+contamination|asbestos|osha|rohs)\b`
- `\b(?:medicare|medicaid|pharmaceutical|fda|gdpr|data\s+privacy)\b`

### `RR_07_international_climate_accords_and_policy_shifts`
- **Description:** Extracts disclosures of intergovernmental climate treaties and regional legislative packages (Paris Agreement, UNFCCC, Kyoto Protocol, EU Green Deal, Fit for 55) tied to governmental withdrawal, rejoining, domestic legislative enactment, or binding regulatory compliance mandates.
- **Expansion Mode:** `paragraph`
- **Anchor Lexicon:** `Paris Agreement, Paris climate accord, UNFCCC, Kyoto Protocol, EU Green Deal, European Green Deal, Fit for 55`
- **Rationale:** Motivated by Positive Seed #21 (FedEx disclosure of U.S. withdrawal from the Paris climate accord) and international climate regulatory packages like the EU Green Deal and Fit for 55. Vetoes purely voluntary corporate Paris-alignment or SBTi commitments (which belong to Decarbonization) as well as trade sanctions, OECD tax frameworks (FP #3), and CORSIA/ReFuelEU distractors (FP #8).
- **Pattern Linter Status:** [OK] Valid syntax, safe polarity, no unbounded wildcards
- **Packet Smoke Test:** Positives: 0/25 retained (triggered=0, vetoed=0) | FPs: 0/15 leaked (triggered=0, vetoed=0) | [WARN] DEAD RULE (0 sampled positive hits)

```regex
\b(?:(?:paris\s+(?:climate\s+)?(?:agreement|accord)|unfccc|kyoto\s+protocol|(?:eu|european)\s+green\s+deal|fit\s+for\s+55)\W+(?:\w+\W+){0,22}\b(?:countries|governments?|legislation|laws?|regulations?|regulatory|directives?|mandat(?:e|es|ed|ing)|compliance\s+(?:costs?|obligations?|burdens?)|impos(?:e|es|ed|ing)|enact(?:ed|ing)?)\b|(?:withdrew|withdraw(?:al|n|ing)?|rejoin(?:ed|ing)?|implement(?:ation|ed|ing)?|legislation|laws?|regulations?|directives?|under\s+the)\W+(?:\w+\W+){0,12}\b(?:paris\s+(?:climate\s+)?(?:agreement|accord)|unfccc|kyoto\s+protocol|(?:eu|european)\s+green\s+deal|fit\s+for\s+55)\b) 
```

**Negative Patterns (Vetoes):**
- `\b(?:aligned\s+with\s+the\s+paris|science\s+based\s+targets?\s+initiative|sbti|voluntary\s+commitment)\b`
- `\b(?:refueleu|sustainable\s+aviation\s+fuel|corsia)\b`
- `\b(?:trade\s+sanctions?|customs\s+tariffs?|pillar\s+two|oecd)\b`

---
