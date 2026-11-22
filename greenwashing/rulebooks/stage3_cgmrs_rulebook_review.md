# Stage 3 CG-MRS Rulebook Review Document

- **Generated (UTC):** 2026-11-22T21:28:27.055509+00:00
- **Synthesizing Model:** `gemini-4-neon`
- **Thinking Level:** `high`
- **Temperature:** `None`
- **Seed File:** `seed_set\greenwashing-humanannotated-integrated.json`
- **Diagnostics File:** `round3_convergence_run\eval\qwen_round3_iter_2_prompt_upgrade_diagnostics.json`
- **Total Rules Synthesized:** 41
- **Total ReDoS Warnings:** 0 (includes patterns and negative patterns)
- **Total Compile Errors:** 0 (includes patterns and negative patterns)

---

## Decarbonization (7 Rules)

### `DC_01_ghg_scope_reduction_targets`
- **Description:** Captures explicit corporate operational commitments, interim targets, and active management actions to reduce absolute or intensity-based greenhouse gas (GHG), CO2, or Scope 1, 2, and 3 emissions.
- **Expansion Mode:** `sentence`
- **Anchor Lexicon:** `greenhouse gas, GHG, carbon emissions, CO2e, Scope 1, Scope 2, Scope 3, emissions intensity, reduction target`
- **Rationale:** Motivated by verified positive seeds from Lockheed Martin (#5: targets to reduce our GHG emissions), Lowe's (#17: decreasing scope 1 and 2 emissions by 42% and reducing scope 3 emissions by 25%), and Dell (#18: managing greenhouse gas emissions). Actively vetoes mandatory GHG disclosure legislation (Amgen FP #1, Visa FP #8), EPA rulemaking (GM FP #12), generic goal-failure risk disclaimers (Emerson FP #14), and mixed water/governance passages (Linde FP #7).
- **Pattern Linter Status:** ✅ **Linter:** Valid syntax, no unbounded wildcards

```regex
\b(?:(?:reduc(?:e|ed|ing|tion|tions)|decreas(?:e|ed|ing)|cut(?:ting)?|lower(?:ed|ing)?|mitigat(?:e|ed|ing|ion)|abat(?:e|ed|ing|ement)|eliminat(?:e|ed|ing|ion)|curb(?:ing)?|manag(?:e|ed|ing)|decarboniz(?:e|ed|ing|ation))(?:\W+\w+){0,12}\b(?:(?:greenhouse\s+gas(?:es)?|GHG|carbon(?:\s+dioxide)?|CO2e?|scope\s+[123](?:\s*(?:,\s*and|[,&/\-]|and|or|to)\s*(?:scope\s+)?[123]){0,2})\s+(?:emissions?|footprint|intensity))\b|(?:(?:greenhouse\s+gas(?:es)?|GHG|carbon(?:\s+dioxide)?|CO2e?|scope\s+[123](?:\s*(?:,\s*and|[,&/\-]|and|or|to)\s*(?:scope\s+)?[123]){0,2})\s+(?:emissions?|footprint|intensity))(?:\W+\w+){0,12}\b(?:(?:reduc(?:e|ed|ing|tion|tions)|decreas(?:e|ed|ing)|cut(?:ting)?|lower(?:ed|ing)?|abat(?:e|ed|ing|ement)|eliminat(?:e|ed|ing|ion)|intensity\s+(?:target|goal|reduction)s?|reduction\s+(?:target|goal|commitment|plan|roadmap)s?)\b|(?:by|of)\s+\d{1,3}(?:\.\d+)?\s*%))
```

**Negative Patterns (Vetoes):**
- `\b(?:Climate\s+Corporate\s+Data\s+Accountability\s+Act|SB\s*253|SB\s*261|CSRD|CSDDD|EPA|Environmental\s+Protection\s+Agency)(?:\W+\w+){0,15}\b(?:disclosure|reporting|regulations?|rules?|standards?|mandates?|proposed|enacted|remove|repeal)\b`
- `\b(?:legislation|statutes?|regulations?|directives?|laws?|acts?)(?:\W+\w+){0,12}\b(?:requir(?:e|es|ed|ing)|mandat(?:e|es|ed|ing))(?:\W+\w+){0,10}\b(?:disclosure|reporting)\b`
- `\b(?:fail(?:ure)?\s+to\s+achieve|perceived\s+failure|subject\s+to\s+(?:numerous\s+)?risks|adversely\s+affect\s+our\s+reputation|expose\s+us\s+to\s+(?:investigations|enforcement|litigation)|regulatory\s+fines\s+and\s+penalties)\b`
- `\b(?:PFAS|Superfund|CERCLA|hazardous\s+waste|waste\s+(?:management|recovery|segregation)|wastewater\s+treatment|desalination|Board\s+of\s+Directors|Sustainability\s+Committee)\b`

---

### `DC_02_netzero_carbon_neutral_commitments`
- **Description:** Identifies corporate net-zero emissions pledges, carbon neutrality goals, Science Based Targets initiative (SBTi) commitments, and formal operational decarbonization roadmaps or strategies.
- **Expansion Mode:** `sentence`
- **Anchor Lexicon:** `net-zero, net zero, carbon neutral, carbon neutrality, science-based target, SBTi, decarbonization roadmap, decarbonization strategy, drive decarbonization`
- **Rationale:** Motivated by the Decarbonization domain specification and verified positive seeds from Merck (#23: drive decarbonization) and Lowe's (#17: net-zero pathway). Actively vetoes transition-risk target-achievement disclaimers (Emerson FP #14), statutory environmental compliance statements (Coca-Cola FP #10), and non-climate financial accounting uses of net-zero.
- **Pattern Linter Status:** ✅ **Linter:** Valid syntax, no unbounded wildcards

```regex
\b(?:net[-\s]?zero(?:\s+(?:greenhouse\s+gas|GHG|carbon|operational|value\s+chain))?\s+(?:emissions?|targets?|goals?|commitments?|pledges?|roadmaps?|pathways?|strateg(?:y|ies)|ambitions?|by\s+20\d{2})\b|carbon[-\s]?neutral(?:ity)?(?:\W+\w+){0,8}\b(?:targets?|goals?|commitments?|pledges?|operations?|emissions?|by\s+20\d{2}|achiev(?:e|ed|ing))\b|science[-\s]?based\s+(?:emissions?\s+)?targets?(?:\s+initiative)?\b|SBTi(?:\W+\w+){0,10}\b(?:validat(?:ed|ion)|approv(?:ed|al)|targets?|commit(?:ted|ment)|net[-\s]?zero)\b|decarboniz(?:e|ing|ation)\s+(?:roadmaps?|pathways?|strateg(?:y|ies)|plans?|targets?|goals?|initiatives?|efforts?)\b|(?:driv(?:e|ing)|accelerat(?:e|ing)|advanc(?:e|ing)|achiev(?:e|ing)|purs(?:ue|uing))(?:\W+\w+){0,5}\bdecarbonization\b)
```

**Negative Patterns (Vetoes):**
- `\b(?:fail(?:ure)?\s+to\s+achieve|ability\s+to\s+achieve\s+(?:such|these|our)\s+(?:goals|targets|aspirations)|subject\s+to\s+(?:numerous\s+)?risks\s+and\s+uncertainties|outside\s+of\s+our\s+control|negative(?:ly)?\s+affect\s+our\s+reputation|litigation|enforcement\s+actions?)\b`
- `\b(?:Climate\s+Corporate\s+Data\s+Accountability\s+Act|CSRD|CSDDD|statutory\s+disclosure|comply\s+with\s+applicable\s+environmental\s+laws)\b`
- `\b(?:net[-\s]?zero\s+(?:impact|cost|effect|change)\s+on\s+(?:earnings|income|revenue|cash\s+flows|tax)|waste\s+management|PFAS|Superfund|CERCLA)\b`

---

### `DC_03_renewable_energy_procurement`
- **Description:** Extracts corporate disclosures of renewable or clean electricity generation, procurement, contracting instruments (PPAs, VPPAs, RECs, EACs), and renewable energy operational targets.
- **Expansion Mode:** `paragraph`
- **Anchor Lexicon:** `renewable electricity, renewable energy, clean energy, power purchase agreement, VPPA, Energy Attribute Certificate, renewable energy certificate, solar, wind, RE100`
- **Rationale:** Motivated by verified positive seeds from Costco (#3: procure sufficient clean energy), Palo Alto Networks (#10: renewable electricity strategy and Energy Attribute Certificates), FedEx (#16: renewable electricity generation and procurement and renewable energy goals), and Lowe's (#17: investments in renewable energy). Actively vetoes solar tax credits and financing funds (Tesla FP #4), tax equity VIEs (Green Financing boundary), regulatory RFS mandates (Linde FP #7), and M&A Purchase Price Allocation (PPA) homographs.
- **Pattern Linter Status:** ✅ **Linter:** Valid syntax, no unbounded wildcards

```regex
\b(?:(?:procur(?:e|ed|ing|ement)|purchas(?:e|ed|ing)|sourc(?:e|ed|ing)|generat(?:e|ed|ing|ion)|contract(?:ed|ing)?|invest(?:ed|ing|ments?)|deploy(?:ed|ing|ment)|increas(?:e|ed|ing)|expand(?:ed|ing)|transition(?:ed|ing)?|utiliz(?:e|ed|ing)|install(?:ed|ing|ation)|target(?:s|ed|ing)?|goals?)(?:\W+\w+){0,12}\b(?:renewable\s+(?:energy|electricity|power|sources?)|clean\s+(?:energy|electricity|power)|zero[-\s]?carbon\s+(?:energy|electricity|power)|solar\s+(?:panels?|arrays?|installations?|power|energy|electricity|projects?)|wind\s+(?:turbines?|farms?|power|energy|electricity|projects?)|hydroelectric\s+(?:power|energy)|geothermal\s+(?:power|energy))\b|(?:renewable\s+(?:energy|electricity|power)|clean\s+(?:energy|electricity|power)|zero[-\s]?carbon\s+(?:electricity|power))(?:\W+\w+){0,10}\b(?:procur(?:e|ed|ing|ement)|generat(?:e|ed|ing|ion)|purchas(?:e|ed|ing)|sourc(?:e|ed|ing)|strateg(?:y|ies)|goals?|targets?|commitments?|portfolios?|projects?|facilities|operations?)\b|(?:virtual\s+)?power\s+purchas(?:e|ing)\s+agreements?\b|energy\s+attribute\s+certificates?\b|renewable\s+energy\s+(?:certificates?|credits?)\b|RE100\b|(?:V?PPAs?|EACs?|RECs?)(?:\W+\w+){0,10}\b(?:renewable|clean|solar|wind|electricity|power|energy|megawatt|MWh|GWh|green|virtual)\b)
```

**Negative Patterns (Vetoes):**
- `\b(?:tax\s+credits?|governmental\s+rebates?|financial\s+incentives?|solar\s+financing\s+funds?|tax\s+equity|variable\s+interest\s+entit(?:y|ies)|production\s+tax\s+credit|investment\s+tax\s+credit)\b`
- `\b(?:purchase\s+price\s+allocation|ASC\s*805|business\s+combinations?)\b`
- `\b(?:renewable\s+(?:portfolio|fuel)\s+standards?|RPS\s+mandates?|Climate\s+Corporate\s+Data\s+Accountability\s+Act|EPA\s+proposed)\b`
- `\b(?:fail(?:ure)?\s+to\s+achieve|expose\s+us\s+to\s+(?:investigations|enforcement|litigation)|negatively\s+affect\s+our\s+reputation|waste\s+management|PFAS|Superfund)\b`

---

### `DC_04_energy_efficiency_electrification`
- **Description:** Captures operational energy efficiency initiatives, facility and equipment retrofits, energy intensity reductions, and corporate fleet or facility electrification programs.
- **Expansion Mode:** `paragraph`
- **Anchor Lexicon:** `energy efficiency, energy consumption, energy intensity, electrification, fleet electrification, electric vehicles, zero-emission vehicles, building efficiency`
- **Rationale:** Motivated by verified positive seeds from FedEx (#16: long-term electrification) and Lowe's (#17: investments in energy efficiency within our operations). Actively vetoes non-climate telecom 5G/fiber capital efficiency (AT&T FP #5), generic network redesign schedules (FedEx FP #15), waste/recycling (Intel FP #2), and mixed water/governance passages (Linde FP #7).
- **Pattern Linter Status:** ✅ **Linter:** Valid syntax, no unbounded wildcards

```regex
\b(?:(?:invest(?:ed|ing|ments?)|improv(?:e|ed|ing|ements?)|enhanc(?:e|ed|ing|ements?)|increas(?:e|ed|ing)|implement(?:ed|ing|ation)|upgrad(?:e|ed|ing|es)|projects?|initiatives?|programs?|measures?|retrofits?)(?:\W+\w+){0,10}\b(?:energy\s+efficiency|energy[-\s]?efficient|energy\s+conservation|building\s+efficiency|thermal\s+efficiency)\b|(?:energy\s+efficiency|energy\s+intensity|energy\s+consumption|energy\s+usage)(?:\W+\w+){0,10}\b(?:improv(?:e|ed|ing|ements?)|reduc(?:e|ed|ing|tion)|decreas(?:e|ed|ing)|optimiz(?:e|ed|ing|ation)|upgrad(?:e|ed|ing|es)|initiatives?|projects?|investments?|retrofits?|facilities|operations?|data\s+centers?|buildings?|stores?|warehouses?|manufacturing)\b|fleet\s+electrification\b|electrify(?:ing)?(?:\W+\w+){0,4}\b(?:fleet|vehicles?|operations?|facilities|delivery|equipment)\b|long[-\s]?term\s+electrification\b|transition(?:ed|ing)?(?:\W+\w+){0,5}\b(?:fleet|vehicles?)(?:\W+\w+){0,4}\b(?:electric|zero[-\s]?emission)\b|deploy(?:ed|ing|ment)(?:\W+\w+){0,5}\b(?:electric\s+(?:delivery\s+)?vehicles?|zero[-\s]?emission\s+(?:vehicles?|trucks?|buses?|aircraft))\b)
```

**Negative Patterns (Vetoes):**
- `\b(?:spectrum\s+auctions?|5G\s+and\s+fiber|fiber\s+networks?|wireless\s+spectrum|handset\s+component)\b`
- `\b(?:waste\s+(?:management|recovery|segregation)|recycling|circular\s+economy|wastewater\s+treatment|desalination|PFAS|Superfund|CERCLA|Board\s+of\s+Directors|Sustainability\s+Committee)\b`
- `\b(?:EPA\s+proposed|fuel\s+economy\s+standards?|CAFE\s+standards?|Renewable\s+fuel\s+standards?|Climate\s+Corporate\s+Data\s+Accountability\s+Act)\b`
- `\b(?:tax\s+credits?|governmental\s+rebates?|financial\s+incentives?|solar\s+financing\s+funds?)\b`

---

### `DC_05_carbon_capture_ccus_methane_abatement`
- **Description:** Targets technical operational decarbonization deployments for carbon capture, utilization, and storage (CCS/CCUS), direct air capture (DAC), carbon sequestration, and methane flaring, venting, or fugitive leak abatement (LDAR).
- **Expansion Mode:** `paragraph`
- **Anchor Lexicon:** `carbon capture, CCS, CCUS, direct air capture, carbon sequestration, CO2 emissions, methane abatement, routine flaring, LDAR`
- **Rationale:** Motivated by the Decarbonization domain specification and verified positive seed from Linde plc (#22: avoid, capture and utilize carbon dioxide emissions). Actively vetoes Section 45Q tax-credit financing (Green Financing), EPA methane regulatory mandates (Regulatory Risk), and multi-topic wastewater/desalination/board-committee passages (Linde FP #7).
- **Pattern Linter Status:** ✅ **Linter:** Valid syntax, no unbounded wildcards

```regex
\b(?:carbon\s+capture(?:\s*,?\s*(?:utilization|usage))?(?:\s*,?\s*(?:and\s+)?(?:storage|sequestration))?\b|CCUS\b|CCS(?:\W+\w+){0,8}\b(?:carbon|CO2|emissions?|sequestration|storage|capture|projects?|facilities)\b|direct\s+air\s+capture\b|carbon(?:\s+dioxide)?\s+(?:removal|sequestration)\b|(?:captur(?:e|ed|ing)|sequester(?:ed|ing)?|utiliz(?:e|ed|ing))(?:\W+\w+){0,6}\b(?:carbon\s+dioxide|CO2)\s+emissions?\b|methane\s+(?:emissions?\s+)?(?:reduction|abatement|mitigation|intensity|monitoring|detection|capture)\b|(?:reduc(?:e|ed|ing|tion)|eliminat(?:e|ed|ing|ion)|minimiz(?:e|ed|ing)|abat(?:e|ed|ing|ement)|curb(?:ing)?|zero\s+routine)(?:\W+\w+){0,10}\b(?:methane(?:\s+emissions?|\s+leaks?)?|routine\s+flaring|gas\s+flaring|venting\s+and\s+flaring|fugitive\s+(?:methane|emissions?))\b|leak\s+detection\s+and\s+repair\b|LDAR(?:\W+\w+){0,8}\b(?:methane|emissions?|leaks?|fugitive|oil|gas|facilities)\b)
```

**Negative Patterns (Vetoes):**
- `\b(?:Section\s+45Q|45Q\s+tax\s+credits?|tax\s+equity|tax\s+credit\s+monetization|governmental\s+rebates?)\b`
- `\b(?:EPA\s+(?:proposed|finalized|methane\s+rule|regulations?)|methane\s+(?:fee|charge|tax)\s+under|Inflation\s+Reduction\s+Act\s+methane\s+fee|Climate\s+Corporate\s+Data\s+Accountability\s+Act)\b`
- `\b(?:wastewater\s+treatment|desalination|Renewable\s+fuel\s+standards?|PFAS|Superfund|CERCLA|hazardous\s+waste|Board\s+of\s+Directors|Sustainability\s+Committee)\b`

---

### `DC_06_clean_hydrogen_alternative_fuels`
- **Description:** Captures corporate production, procurement, and deployment of alternative, low-carbon, and sustainable fuels including sustainable aviation fuel (SAF), green/blue/clean hydrogen, renewable diesel, and renewable natural gas (RNG).
- **Expansion Mode:** `paragraph`
- **Anchor Lexicon:** `sustainable aviation fuel, SAF, green hydrogen, clean hydrogen, blue hydrogen, renewable diesel, renewable natural gas, RNG, alternative fuels, low-carbon fuels`
- **Rationale:** Motivated by the Decarbonization domain specification and verified positive seed from Linde plc (#22: hydrogen value chain supporting the transition to clean energy). Actively vetoes regulatory RFS/RIN compliance discussions (Linde FP #7), hydrogen/fuel tax-credit financing (45V/45Z), and acronym homographs such as RNG in software contexts.
- **Pattern Linter Status:** ✅ **Linter:** Valid syntax, no unbounded wildcards

```regex
\b(?:sustainable\s+aviation\s+fuels?\b|SAF(?:\W+\w+){0,10}\b(?:fuels?|aviation|emissions?|decarboniz(?:e|ing|ation)|blend(?:ed|ing)?|gallons?|procur(?:e|ed|ing|ement)|purchas(?:e|ed|ing)|supply)\b|(?:green|blue|clean|low[-\s]?carbon|renewable)\s+(?:hydrogen|ammonia|methanol|diesel|jet\s+fuel|natural\s+gas)\b|renewable\s+natural\s+gas\b|RNG(?:\W+\w+){0,8}\b(?:fuels?|biogas|methane|emissions?|gas|pipelines?|procur(?:e|ed|ing|ement))\b|(?:alternative|low[-\s]?carbon|sustainable|bio[-\s]?based)\s+fuels?(?:\W+\w+){0,10}\b(?:reduc(?:e|ed|ing|tion)|decarboniz(?:e|ed|ing|ation)|emissions?|adopt(?:ed|ing|ion)|deploy(?:ed|ing|ment)|blend(?:ed|ing)?|procur(?:e|ed|ing|ement)|purchas(?:e|ed|ing)|produc(?:e|ed|ing|tion)|transition(?:ing)?|invest(?:ed|ing|ments?)|fleet|aircraft|operations?)\b|hydrogen(?:\W+\w+){0,14}\b(?:clean\s+energy|energy\s+transition|decarboniz(?:e|ed|ing|ation)|low[-\s]?carbon|zero[-\s]?emission|reduc(?:e|ed|ing)\s+(?:carbon\s+|GHG\s+|greenhouse\s+gas\s+)?emissions?)\b|(?:clean\s+energy|energy\s+transition|decarboniz(?:e|ed|ing|ation)|electroly(?:zers?|sis))(?:\W+\w+){0,12}\bhydrogen\b)
```

**Negative Patterns (Vetoes):**
- `\b(?:Renewable\s+fuel\s+standards?|RFS\s+(?:mandates?|obligations?|compliance)|RINs?\s+(?:costs?|credits?|obligations?)|EPA\s+proposed)\b`
- `\b(?:Section\s+45V|45V\s+tax\s+credits?|45Z\s+tax\s+credits?|blender'?s\s+tax\s+credit|governmental\s+rebates?|financial\s+incentives?)\b`
- `\b(?:wastewater\s+treatment|desalination|waste\s+management|PFAS|Superfund|CERCLA|Board\s+of\s+Directors|Sustainability\s+Committee)\b`

---

### `DC_07_value_chain_scope3_lifecycle_decarbonization`
- **Description:** Extracts operational value-chain and product-lifecycle decarbonization efforts, including Scope 3 GHG supplier collaboration and inventory calculation improvements, product carbon footprinting, and carbon emissions lifecycle assessments (LCAs).
- **Expansion Mode:** `paragraph`
- **Anchor Lexicon:** `Scope 3, carbon emissions lifecycle assessment, product-related emissions, product carbon footprint, embodied carbon, supply chain emissions, value chain emissions, supplier collaboration`
- **Rationale:** Motivated by verified positive seeds from Palo Alto Networks (#10: carbon emissions lifecycle assessments and product-related emissions), Lowe's (#17: reducing emissions across value chain), Dell (#18: managing GHG emissions across supply chain and product lifecycle), and Merck (#23: Scope 3 GHG data collaboration with suppliers). Actively vetoes mandatory California/EU disclosure laws (Amgen FP #1, Visa FP #8), supplier waste-recovery programs (Intel FP #2), and generic reporting-methodology disclaimers (PepsiCo FP #3).
- **Pattern Linter Status:** ✅ **Linter:** Valid syntax, no unbounded wildcards

```regex
\b(?:(?:carbon|GHG|greenhouse\s+gas)\s+(?:emissions?\s+)?(?:lifecycle|life[-\s]?cycle)\s+assessments?\b|product(?:[-\s]?related\s+emissions?|\s+carbon\s+footprint|\s+lifecycle\s+emissions?)\b|embodied\s+carbon\b|scope\s+3(?:\s+(?:GHG|greenhouse\s+gas|carbon))?\s+(?:emissions?|data|inventory|footprint|calculation|accounting)(?:\W+\w+){0,15}\b(?:suppliers?|supply\s+chain|value\s+chain|collaborat(?:e|ed|ing|ion)|engag(?:e|ed|ing|ement)|calculat(?:e|ed|ing|ion)|reduc(?:e|ed|ing|tion)|accura(?:cy|te)|collect(?:ed|ing|ion))\b|(?:reduc(?:e|ed|ing|tion)|manag(?:e|ed|ing)|lower(?:ed|ing)?|decarboniz(?:e|ed|ing|ation)|abat(?:e|ed|ing|ement))(?:\W+\w+){0,8}\b(?:(?:GHG|greenhouse\s+gas|carbon|scope\s+3)\s+)?emissions?(?:\W+\w+){0,10}\b(?:supply\s+chain|value\s+chain|product\s+lifecycle|upstream|downstream)\b)
```

**Negative Patterns (Vetoes):**
- `\b(?:Climate\s+Corporate\s+Data\s+Accountability\s+Act|SB\s*253|CSRD|CSDDD|legislation\s+requiring\s+(?:broad\s+)?disclosure|mandat(?:ed|ing|ory)\s+(?:Scope\s+3|GHG)\s+disclosure)\b`
- `\b(?:waste\s+(?:management|recovery|segregation|streams)|upcycle\s+waste|recycling|circular\s+economy|PFAS|Superfund|CERCLA)\b`
- `\b(?:fail(?:ure)?\s+to\s+achieve|difficult\s+for\s+us\s+to\s+comply|costly\s+or\s+less\s+efficient|expose\s+us\s+to\s+(?:investigations|enforcement|litigation))\b`
- `\b(?:methodologies\s+for\s+reporting\s+our\s+data\s+may\s+be\s+updated|previously\s+reported\s+data\s+may\s+be\s+adjusted)\b`

---

## Transition Risk (6 Rules)

### `TR_01_goal_failure_reputational_risk`
- **Description:** Captures disclosures warning that a failure or perceived failure to meet climate, sustainability, ESG, net-zero, or emissions goals could cause reputational harm, stakeholder backlash, talent or customer loss, or heightened scrutiny.
- **Expansion Mode:** `paragraph`
- **Anchor Lexicon:** `climate-related, sustainability, ESG, net-zero, carbon neutrality, greenhouse gas, failure to meet, unable to achieve, reputational harm, brand, stakeholder trust, talent`
- **Rationale:** Motivated by verified positive seeds #2 (CVS Health), #6 (Coca-Cola), #9 (GE Vernova), #16 (Costco), and #25 (Sandisk) linking failure to meet climate or ESG goals to reputational, commercial, or talent harm. Explicitly vetoes Stage 2 False Positives #3 (compliance systems), #9 (PFAS/anti-bribery/cyber), #13 (regulatory emissions shortfalls/recalls), and #15 (AI energy use).
- **Pattern Linter Status:** ✅ **Linter:** Valid syntax, no unbounded wildcards

```regex
(?:\b(?:climate(?:[- ]related)?|sustainability|esg|net[- ]zero|carbon[- ]neutral(?:ity)?|greenhouse\s+gas|ghg|emissions?|environmental)\b(?:\W+\w+){0,25}\b(?:fail(?:s|ed|ing|ure)?|unable|inability)\b(?:\W+\w+){0,8}\b(?:meet|achieve|reach|attain|fulfill|demonstrate\s+progress)\b(?:\W+\w+){0,30}\b(?:reputation(?:al)?|brand|public\s+perception|stakeholder\s+trust|customers?|investors?|stockholders?|talent|employee\s+morale|litigation|scrutiny|competitive\s+disadvantages?)\b|\b(?:fail(?:s|ed|ing|ure)?|unable|inability)\b(?:\W+\w+){0,8}\b(?:meet|achieve|reach|attain|fulfill)\b(?:\W+\w+){0,12}\b(?:goals?|targets?|commitments?|objectives?)\b(?:\W+\w+){0,25}\b(?:climate(?:[- ]related)?|sustainability|esg|net[- ]zero|carbon|greenhouse\s+gas|ghg|environmental)\b(?:\W+\w+){0,20}\b(?:reputation(?:al)?|brand|public\s+perception|stakeholders?|customers?|investors?|stockholders?|talent|litigation|scrutiny|sell\s+products)\b)
```

**Negative Patterns (Vetoes):**
- `\b(?:shortfalls?\s+to\s+certain\s+emissions?\s+standards?|recall\s+or\s+decertification)\b`
- `\b(?:pfas|anti[- ]bribery|anti[- ]corruption|cybersecurity\s+laws?)\b`
- `\bai\s+development\s+and\s+deployment\b(?:\W+\w+){0,15}\braise\s+energy\s+use\b`
- `\b(?:internal\s+compliance\s+systems?|under\s+current\s+regulations)\b`

---

### `TR_02_goal_hedging_external_dependency`
- **Description:** Captures explicit hedging and execution-risk caveats stating that achieving climate, net-zero, carbon-neutrality, or sustainability goals is not assured or depends on third parties, suppliers, electric grid integration, emerging technologies, or estimation assumptions.
- **Expansion Mode:** `paragraph`
- **Anchor Lexicon:** `net-zero, carbon neutrality, environmental sustainability goals, depend in part on, relies on, third-party, outside of our control, economically feasible, estimates and assumptions, no assurance, cannot guarantee`
- **Rationale:** Motivated by verified positive seeds #6 (Coca-Cola third-party dependence), #15 (Cisco net-zero assumptions and electric grid integration), #18 (Walt Disney third-party collaboration and economically feasible solutions at scale), and #20 (FedEx no assurance on 2040 carbon neutrality). Actively vetoes Stage 2 False Positives #5 (Citigroup sustainable finance), #9 (general legal/PFAS), #10 (Emerson regulatory statute changes), and #15 (Microsoft AI energy use).
- **Pattern Linter Status:** ✅ **Linter:** Valid syntax, no unbounded wildcards

```regex
(?:\b(?:(?:climate(?:[- ]related)?|environmental\s+sustainability|sustainability|net[- ]zero|carbon[- ]neutral(?:ity)?|decarbonization|greenhouse\s+gas|ghg|emissions?\s+reduction)\b(?:\W+\w+){0,15}\b(?:goals?|targets?|commitments?|initiatives?|strategies?)|(?:goals?|targets?|commitments?|initiatives?)\b(?:\W+\w+){0,10}\b(?:net[- ]zero|carbon[- ]neutral(?:ity)?|climate(?:[- ]related)?|sustainability|decarbonization|greenhouse\s+gas|ghg))\b(?:\W+\w+){0,22}\b(?:depend(?:s|ent|ing)?\s+(?:in\s+part\s+)?on|rel(?:y|ies|ying)\b(?:\W+\w+){0,6}\bon|outside\s+(?:of\s+)?our\s+control|third[- ]part(?:y|ies)|suppliers?|clean\s+energy\s+into\s+electric\s+grids?|economically\s+feasible|emerging\s+technolog(?:y|ies)|estimates\s+and\s+assumptions)\b|\b(?:no\s+(?:assurance|guarantee)|cannot\s+(?:assure|guarantee)|may\s+not\s+(?:be\s+able\s+to|realize\s+all\s+of\s+the\s+benefits))\b(?:\W+\w+){0,25}\b(?:achieve|meet|reach|execute|demonstrate\s+progress)\b(?:\W+\w+){0,15}\b(?:net[- ]zero|carbon[- ]neutral(?:ity)?|climate(?:[- ]related)?|sustainability|decarbonization|emissions?\s+reduction|ghg)\b)
```

**Negative Patterns (Vetoes):**
- `\bai\s+development\s+and\s+deployment\b(?:\W+\w+){0,15}\bharder\s+to\s+meet\b`
- `\b(?:sustainable\s+finance\s+activity|support\s+clients\s+in\s+financing)\b`
- `\benvironmental\s+laws,\s+regulations\s+or\s+standards\s+may\s+be\s+changed\b`
- `\b(?:pfas|anti[- ]bribery|anti[- ]corruption|cybersecurity)\b`

---

### `TR_03_esg_scrutiny_greenwashing_divergent_stakeholders`
- **Description:** Captures risks from greenwashing or misleading ESG statement allegations, conflicting or polarized stakeholder positions on ESG, reputational damage from environmental perceptions, and scrutiny from ESG rating agencies, proxy advisors, or institutional investors affecting investment decisions or capital.
- **Expansion Mode:** `paragraph`
- **Anchor Lexicon:** `greenwashing, misleading ESG statements, divergent stakeholder expectations, disagree with our public positions on ESG, perceptions of our environmental impact, proxy advisory, investor advocacy, institutional investors, ESG ratings, investment decisions, investor sentiment, stock price`
- **Rationale:** Motivated by verified positive seeds #2 (CVS sustainability investment decisions), #6 (Coca-Cola investor advocacy groups), #9 (GE Vernova misleading ESG statements and investor sentiment), #12 (Bristol Myers Squibb proxy advisory scrutiny), #21 (Amazon perceptions of environmental impact), and #24 (Oracle divergent ESG expectations). Actively vetoes generic section headings and boilerplate in Stage 2 False Positives #1, #4, #7, #8, and #9.
- **Pattern Linter Status:** ✅ **Linter:** Valid syntax, no unbounded wildcards

```regex
(?:\b(?:greenwashing|(?:allegations?|claims?|accusations?)\s+of\s+(?:inaccurate|misleading|false|unsubstantiated)\s+(?:esg|climate|sustainability|environmental)|(?:divergent|conflicting|competing|opposing)\s+(?:stakeholder\s+)?(?:expectations?|views?|positions?)\b(?:\W+\w+){0,12}\b(?:esg|sustainability|climate)|disagree\s+with\s+our\s+(?:public\s+)?positions?\s+on\s+(?:esg|climate|sustainability)|reputational\s+(?:damage|harm|risk)\b(?:\W+\w+){0,8}\bperceptions?\s+of\s+(?:our\s+)?(?:environmental|climate|carbon)\s+(?:impact|footprint|practices?))\b|\b(?:esg\s+(?:ratings?|scores?|rankings?|disclosures?|statements?|practices?|commitments?)|sustainability\s+(?:factors?|ratings?|rankings?|disclosures?|commitments?)|climate[- ]related\s+(?:disclosures?|commitments?))\b(?:\W+\w+){0,22}\b(?:proxy\s+advis(?:ory|ers?)|investor\s+advocacy|institutional\s+investors?|investor\s+sentiment|cost\s+of\s+capital|access\s+to\s+capital|stock\s+price|investment\s+decisions?|divest(?:ment|ing)?|activist\s+(?:investors?|shareholders?|stockholders?))\b|\b(?:proxy\s+advis(?:ory|ers?)|investor\s+advocacy|institutional\s+investors?|esg\s+rating\s+agenc(?:y|ies)|activist\s+(?:investors?|shareholders?|stockholders?))\b(?:\W+\w+){0,20}\b(?:esg|sustainability|climate(?:[- ]related)?|decarbonization|carbon\s+footprint)\b)
```

**Negative Patterns (Vetoes):**
- `\bcorporate\s+responsibility\s+matters\b`
- `\b(?:increasing\s+focus\s+on\s+sustainability\s+matters|evolving\s+expectations\s+regarding\s+environmental\s+and\s+social\s+matters)\b`
- `\b(?:sustainable\s+finance\s+activity|support\s+clients\s+in\s+financing)\b`
- `\b(?:pfas|anti[- ]bribery|anti[- ]corruption|cybersecurity\s+laws?)\b`

---

### `TR_04_carbon_credits_offset_pricing_exposure`
- **Description:** Captures financial, cost, availability, verification, or reputational risks associated with purchasing voluntary carbon credits, carbon offsets, carbon allowances, carbon pricing/taxation, or renewable energy certificates.
- **Expansion Mode:** `paragraph`
- **Anchor Lexicon:** `voluntary carbon credits, carbon offsets, carbon allowances, carbon pricing, carbon taxation, renewable energy credits, renewable energy certificates, verifiable, reputational harm, offset purchases`
- **Rationale:** Motivated by verified positive seeds #9 (GE Vernova carbon offset purchases), #20 (FedEx third-party skepticism and reputational harm from voluntary carbon credits), and #23 (Linde carbon taxation exposure). Vetoes Green Financing tax-equity credits and Stage 2 False Positives #3 (reporting obligations) and #13 (regulatory emissions shortfalls).
- **Pattern Linter Status:** ✅ **Linter:** Valid syntax, no unbounded wildcards

```regex
(?:\b(?:voluntary\s+carbon\s+(?:credits?|offsets?)|carbon\s+(?:credits?|offsets?|allowances?|pricing|taxes?|taxation)|renewable\s+energy\s+(?:credits?|certificates?))\b(?:\W+\w+){0,25}\b(?:cost(?:s|ly)?|price(?:s|d|ing)?|expens(?:es?|ive)|purchas(?:e|es|ed|ing)|availab(?:le|ility)|scarc(?:e|ity)|volatil(?:e|ity)|verifiab(?:le|ility)|reputational\s+(?:harm|risk|damage)|scrutiny|third\s+parties|additional\s+ghg|exposure|financial)\b|\b(?:cost|costs|price|pricing|scarcity|availability|purchase|purchasing|validity|credibility|scrutiny)\b(?:\W+\w+){0,10}\b(?:voluntary\s+carbon\s+(?:credits?|offsets?)|carbon\s+(?:credits?|offsets?|allowances?)|renewable\s+energy\s+(?:credits?|certificates?))\b)
```

**Negative Patterns (Vetoes):**
- `\b(?:tax\s+equity|investment\s+tax\s+credits?|production\s+tax\s+credits?|section\s+45[a-z]?|section\s+48[a-z]?)\b`
- `\b(?:shortfalls?\s+to\s+certain\s+emissions?\s+standards?|recall\s+or\s+decertification)\b`
- `\b(?:internal\s+compliance\s+systems?|reporting\s+obligations?)\b`

---

### `TR_05_market_demand_shift_and_stranded_assets`
- **Description:** Captures market demand shifts, changing consumer or customer preferences toward sustainable or low-carbon alternatives, commodity traffic shifts from alternative energy incentives, and stranded or early-retired fossil fuel assets.
- **Expansion Mode:** `paragraph`
- **Anchor Lexicon:** `stranded assets, early retirement, fossil fuel, alternative sources of energy, renewable fuels, sustainability-related preferences, low-carbon products, reduce demand, shift in consumer preferences, market share`
- **Rationale:** Motivated by verified positive seeds #3 (Union Pacific alternative energy incentives altering traffic patterns and demand), #8 (Southern Company fossil fuel plant retirement dates), #11 (Deere renewable fuel demand drivers), and #13 (Boeing sustainability-related preferences). Actively vetoes Stage 2 False Positives #5 (Citigroup sustainable finance), #11 (Coca-Cola routine energy price inflation), #12 (Pfizer goodwill/intangible impairment), and #14 (Adobe physical catastrophic events).
- **Pattern Linter Status:** ✅ **Linter:** Valid syntax, no unbounded wildcards

```regex
(?:\b(?:stranded\s+(?:assets?|reserves?|fossil|coal|oil|gas)|(?:early|accelerated)\s+retirement(?:s)?\b(?:\W+\w+){0,8}\b(?:fossil\s+fuel|coal[- ]fired|coal|oil|natural\s+gas|power\s+plants?|generating\s+units?)|(?:impairment|write[- ]?down|write[- ]?off|devaluation)\b(?:\W+\w+){0,12}\b(?:fossil\s+fuel|coal|oil\s+and\s+gas|hydrocarbon|carbon[- ]intensive)\s+(?:assets?|reserves?|plants?|facilities?))\b|\b(?:sustainability[- ]related\s+preferences?|alternative\s+sources?\s+of\s+energy|renewable\s+fuels?|low[- ]carbon\s+(?:products?|alternatives?|technologies?|fuels?)|decarbonization)\b(?:\W+\w+){0,32}\b(?:reduce(?:d|s|ing)?\s+demand|alter\b(?:\W+\w+){0,5}\b(?:traffic|demand)|increase(?:d|s|ing)?\s+demand|shift(?:s|ing|ed)?\s+(?:in\s+)?(?:customer|consumer|market)\s+(?:demand|preferences?|behavior)|reputational\s+(?:damage|harm|factors?)|less\s+competitive|market\s+share)\b|\b(?:shift(?:s|ing|ed)?|chang(?:e|es|ing))\s+(?:in\s+)?(?:consumer|customer|market|client)\s+(?:preferences?|demand|behavior)\b(?:\W+\w+){0,15}\b(?:sustainability|climate(?:[- ]related)?|low[- ]carbon|fossil\s+fuels?|internal\s+combustion|renewable\s+energy|greenhouse\s+gas|carbon[- ]intensive|environmental\s+impact)\b)
```

**Negative Patterns (Vetoes):**
- `\b(?:intangible\s+assets?|goodwill|equity[- ]method\s+investments?)\b`
- `\b(?:higher\s+energy\s+prices|independent\s+bottlers)\b`
- `\b(?:sustainable\s+finance\s+activity|support\s+clients\s+in\s+financing|energy\s+security\s+priorities)\b`
- `\b(?:catastrophic\s+event|disrupt\s+our\s+data\s+centers)\b`

---

### `TR_06_transition_risk_capital_access_and_tech_costs`
- **Description:** Captures explicit climate transition risk disclosures, restricted access to capital or higher financing costs and fossil fuel divestment, as well as technology transition, product redesign, and sustainability scalability cost risks.
- **Expansion Mode:** `paragraph`
- **Anchor Lexicon:** `transition risks, physical and transition risks, restricted access to capital, cost of capital, fossil fuel divestment, product redesign investments, technology transition costs, supply chain scalability and sustainability challenges, transitioning to low-carbon`
- **Rationale:** Motivated by verified positive seeds #1 (Mondelez explicit physical and transition risks), #9 (GE Vernova cost of capital and product redesign investments), and #14 (Starbucks supply chain scalability and sustainability challenges). Actively vetoes Stage 2 False Positives #3 (compliance capex), #5 (Citigroup client transition financing), #6 (Goldman Sachs broad public policy/regulatory boilerplate), and #14 (catastrophic events).
- **Pattern Linter Status:** ✅ **Linter:** Valid syntax, no unbounded wildcards

```regex
(?:\b(?:climate(?:[- ]related)?|carbon|energy|physical\s+and)\b(?:\W+\w+){0,12}\btransition\s+risks?\b|\b(?:restrict(?:ed|ing|ion)?\s+access\s+to\s+capital|limit(?:ed|ing)?\s+access\s+to\s+(?:capital|financing)|cost\s+of\s+capital|borrowing\s+costs?|divest(?:ment|ing|ed)?\s+from|withdraw(?:al|ing)?\s+(?:financing|funding|capital|insurance)|refus(?:e|al|ing)\s+to\s+(?:finance|insure|invest))\b(?:\W+\w+){0,20}\b(?:climate(?:[- ]related)?|esg|fossil\s+fuels?|carbon[- ]intensive|greenhouse\s+gas|emissions?|sustainability|energy\s+transition)\b|\b(?:fossil\s+fuel\s+divestment|climate(?:[- ]related)?\s+(?:divestment|financing\s+risks?)|(?:esg|climate|sustainability|carbon[- ]intensive)\b(?:\W+\w+){0,15}\b(?:restrict(?:ed|ing)?\s+access\s+to\s+capital|higher\s+cost\s+of\s+capital|increase(?:d|s|ing)?\s+(?:our\s+)?cost\s+of\s+capital|divest(?:ment|ing)?|deny\s+(?:financing|insurance|credit)))\b|\b(?:product\s+redesign\s+investments?|technology\s+transition\s+costs?|supply\s+chain\s+scalability\s+and\s+sustainability\s+challenges?|transition(?:ing)?\s+to\s+(?:low[- ]carbon|lower[- ]carbon|clean\s+energy|alternative\s+energy|electric\s+vehicles?)\b(?:\W+\w+){0,15}\b(?:significant\s+costs?|capital\s+expenditures?|cost\s+overruns?|competitive\s+disadvantages?|unproven\s+technolog(?:y|ies)|delays?|scalability))\b)
```

**Negative Patterns (Vetoes):**
- `\b(?:sustainable\s+finance\s+activity|support\s+clients\s+in\s+financing)\b`
- `\bchanges\s+in\s+public\s+policy,\s+laws\s+and\s+regulations\b`
- `\b(?:internal\s+compliance\s+systems?|reporting\s+obligations?)\b`
- `\b(?:catastrophic\s+event|pfas|anti[- ]bribery|anti[- ]corruption)\b`

---

## Physical Risk (7 Rules)

### `PR_01_acute_weather_disruption`
- **Description:** Captures corporate risk disclosures linking acute meteorological hazards (hurricanes, wildfires, tornadoes, floods, blizzards, freezes, severe storms, and extreme weather events) to operational disruptions, supply-chain interruptions, property damage, facility closures, or business curtailments within a bounded token window.
- **Expansion Mode:** `paragraph`
- **Anchor Lexicon:** `extreme weather, severe weather, hurricane, wildfire, tornado, flood, tropical storm, cyclone, typhoon, blizzard, ice storm, winter storm, convective storm, windstorm, hailstorm, extreme freeze`
- **Rationale:** Motivated by ServiceNow (Pos #9), Palo Alto Networks (Pos #18), and IBM (Pos #7) disclosing acute extreme/severe weather disruptions to critical infrastructure and operations. Requires an operational disruption predicate so unlinked hazard enumerations (ServiceNow FP #7) do not match, and actively vetoes mixed market/policy boilerplate (Intuit FP #6), all-hazards force-majeure war/active-shooter lists (Home Depot FP #3), tariff/carrier lists (Amazon FP #12), and textbook physical-vs-transition definitions (Capital One FP #8).
- **Pattern Linter Status:** ✅ **Linter:** Valid syntax, no unbounded wildcards

```regex
(?:\b(?:(?:extreme|severe|adverse|catastrophic|unseasonable)\s+weather(?:\s+(?:events?|conditions?|incidents?))?|hurricanes?|wildfires?|forest\s+fires?|bushfires?|tornado(?:es|s)?|flood(?:s|ing)?|flash\s+floods?|tropical\s+storms?|cyclones?|typhoons?|blizzards?|ice\s+storms?|winter\s+storms?|severe\s+(?:storms?|convective\s+storms?)|windstorms?|hailstorms?|extreme\s+(?:freezes?|cold|heat|precipitation|rainfall))\b\W+(?:\w+\W+){0,18}\b(?:disrupt(?:s|ed|ing|ion|ions)?|interrupt(?:s|ed|ing|ion|ions)?|damag(?:e|es|ed|ing)|destroy(?:s|ed|ing)?|impair(?:s|ed|ing|ment)?|curtail(?:s|ed|ing|ment)?|suspend(?:s|ed|ing|sion)?|halt(?:s|ed|ing)?|clos(?:e|es|ed|ing|ure|ures)|physical\s+damage|property\s+loss(?:es)?|operational\s+delays?|supply\s+chain\s+(?:disruption|interruption|bottleneck)s?|adversely\s+(?:affect|impact)(?:s|ed|ing)?\W+(?:\w+\W+){0,5}(?:operations?|facilities|infrastructure|supply\s+chains?|properties|assets?|data\s+centers?|manufacturing|stores?|networks?))\b|\b(?:disrupt(?:s|ed|ing|ion|ions)?|interrupt(?:s|ed|ing|ion|ions)?|damag(?:e|es|ed|ing)|destroy(?:s|ed|ing)?|impair(?:s|ed|ing|ment)?|curtail(?:s|ed|ing|ment)?|suspend(?:s|ed|ing|sion)?|halt(?:s|ed|ing)?|clos(?:e|es|ed|ing|ure|ures)|physical\s+damage|property\s+loss(?:es)?|supply\s+chain\s+(?:disruption|interruption|bottleneck)s?)\b\W+(?:\w+\W+){0,18}\b(?:(?:extreme|severe|adverse|catastrophic|unseasonable)\s+weather(?:\s+(?:events?|conditions?|incidents?))?|hurricanes?|wildfires?|forest\s+fires?|bushfires?|tornado(?:es|s)?|flood(?:s|ing)?|flash\s+floods?|tropical\s+storms?|cyclones?|typhoons?|blizzards?|ice\s+storms?|winter\s+storms?|severe\s+(?:storms?|convective\s+storms?)|windstorms?|hailstorms?|extreme\s+(?:freezes?|cold|heat|precipitation|rainfall))\b)
```

**Negative Patterns (Vetoes):**
- `\bchanging\s+market\s+dynamics\W+(?:\w+\W+){0,6}global\s+policy\s+developments\b`
- `\b(?:active\s+shooter|acts?\s+of\s+war|military\s+conflicts?)\b`
- `\b(?:labor\s+or\s+trade\s+disputes?|tariff\s+policy\s+changes?|natural\s+or\s+human[\s-]+caused\s+disasters?)\b`
- `\b(?:physical\s+risks\s+(?:are|refer\s+to)\s+(?:the\s+)?risks|manifest(?:ing)?\s+as\s+physical\s+or\s+transition\s+risks)\b`
- `\b(?:for\s+a\s+discussion\s+of|see\s+(?:the\s+)?item\s+1a|environmental,\s+(?:occupational,\s+)?health\s+and\s+safety)\b`

---

### `PR_02_chronic_climate_shifts`
- **Description:** Extracts disclosures of chronic climatic shifts—including prolonged drought, water scarcity or stress, rising mean or average temperatures, prolonged temperature changes, sea-level rise, coastal erosion, and shifting precipitation patterns—linked within the same sentence to operational disruption, facility impact, resource constraints, or higher operating costs.
- **Expansion Mode:** `paragraph`
- **Anchor Lexicon:** `prolonged drought, drought, water scarcity, water stress, rising temperatures, higher average temperatures, prolonged changes in temperature, sea-level rise, coastal erosion, heat waves, chronic climate shifts, precipitation patterns`
- **Rationale:** Motivated by IBM (Pos #7: prolonged changes in temperature affecting hardware products and data centers) and UPS (Pos #19: rising temperatures disrupting business and supply chains). Sentence-bounded gaps and definitional vetoes prevent matching across sentence breaks in Capital One (FP #8), while requiring an operational or cost predicate excludes bare location-level hazard lists (ServiceNow FP #7) and EHS regulatory passages (Applied Materials FP #5, Tesla FP #10, Duke Energy FP #14).
- **Pattern Linter Status:** ✅ **Linter:** Valid syntax, no unbounded wildcards

```regex
(?:\b(?:prolonged\s+droughts?|droughts?|water\s+(?:scarcity|stress|shortages?|availability\s+risks?)|(?:rising|higher|increasing)\s+(?:mean\s+|average\s+|global\s+|ambient\s+)?temperatures?|prolonged\s+changes?\s+in\s+temperature|sea[\s-]+level\s+rise|rising\s+sea\s+levels?|coastal\s+(?:erosion|flooding|inundation)|chronic\s+(?:physical\s+)?(?:climate|weather)\s+(?:shifts?|changes?|risks?)|permafrost\s+thaw|shifts?\s+in\s+(?:precipitation|weather|climate)\s+patterns?|heat\s+waves?)\b[^\w\.?!]+(?:\w+[^\w\.?!]+){0,22}\b(?:disrupt(?:s|ed|ing|ion|ions)?|interrupt(?:s|ed|ing|ion|ions)?|damag(?:e|es|ed|ing)|impair(?:s|ed|ing|ment)?|curtail(?:s|ed|ing|ment)?|shortages?|scarcity\s+of\s+raw\s+materials?|agricultural\s+(?:yields?|output|supply)|crop\s+(?:yields?|failures?)|cooling\s+(?:costs?|requirements?|capacity)|energy\s+(?:costs?|demand|consumption)|operating\s+costs?|costs?\s+to\s+operate|property\s+(?:damage|loss|values?)|facility\s+(?:operations?|closures?)|data\s+centers?|manufacturing\s+(?:operations?|facilities)|supply\s+chains?|adversely\s+(?:affect|impact)(?:s|ed|ing)?[^\w\.?!]+(?:\w+[^\w\.?!]+){0,6}(?:business|operations?|facilities|properties|supply\s+chains?|financial|revenues?|costs?))\b|\b(?:disrupt(?:s|ed|ing|ion|ions)?|interrupt(?:s|ed|ing|ion|ions)?|damag(?:e|es|ed|ing)|impair(?:s|ed|ing|ment)?|curtail(?:s|ed|ing|ment)?|agricultural\s+(?:yields?|output|supply)|crop\s+(?:yields?|failures?)|cooling\s+(?:costs?|requirements?|capacity)|operating\s+costs?|data\s+centers?|manufacturing\s+(?:operations?|facilities)|supply\s+chains?)\b[^\w\.?!]+(?:\w+[^\w\.?!]+){0,22}\b(?:prolonged\s+droughts?|droughts?|water\s+(?:scarcity|stress|shortages?)|(?:rising|higher|increasing)\s+(?:mean\s+|average\s+|global\s+|ambient\s+)?temperatures?|prolonged\s+changes?\s+in\s+temperature|sea[\s-]+level\s+rise|rising\s+sea\s+levels?|coastal\s+(?:erosion|flooding|inundation)|chronic\s+(?:physical\s+)?(?:climate|weather)\s+(?:shifts?|changes?|risks?)|permafrost\s+thaw|shifts?\s+in\s+(?:precipitation|weather|climate)\s+patterns?|heat\s+waves?)\b)
```

**Negative Patterns (Vetoes):**
- `\b(?:physical\s+risks\s+(?:are|refer\s+to)\s+(?:the\s+)?risks|manifest(?:ing)?\s+as\s+physical\s+or\s+transition\s+risks)\b`
- `\b(?:active\s+shooter|acts?\s+of\s+war|military\s+conflicts?)\b`
- `\b(?:environmental,\s+(?:occupational,\s+)?health\s+and\s+safety|hazardous\s+materials?|environmental\s+regulatory\s+approvals?)\b`
- `\b(?:for\s+a\s+discussion\s+of|see\s+(?:the\s+)?item\s+1a)\b`

---

### `PR_03_climate_resiliency_adaptation_costs`
- **Description:** Identifies disclosures of capital expenditures, operating costs, or investments incurred to improve physical climate resiliency, harden infrastructure or supply chains, or prepare for, respond to, remedy, or restore operations following natural disasters and physical climate effects.
- **Expansion Mode:** `paragraph`
- **Anchor Lexicon:** `climate resiliency, climate resilience, infrastructure hardening, grid hardening, mitigate the effects of climate change, remedy the effects, natural disasters, restore operations, weatherize, adaptation costs`
- **Rationale:** Directly motivated by Lockheed Martin (Pos #2: significant costs to improve climate resiliency of infrastructure and supply chain and mitigate climate change effects) and Gilead Sciences (Pos #22: significant costs to remedy the effects of natural disasters and restore operations). Excludes generic capex, EHS compliance permitting (Duke Energy FP #14, Applied Materials FP #5, Tesla FP #10), tax/IRA legislation (GM FP #13), and mixed policy boilerplate (Intuit FP #6).
- **Pattern Linter Status:** ✅ **Linter:** Valid syntax, no unbounded wildcards

```regex
(?:\b(?:(?:significant|substantial|additional|increased|capital|operating)\s+(?:costs?|expenses?|expenditures?|investments?)|incur\W+(?:\w+\W+){0,4}costs?|invest(?:ing|ments?)?)\W+(?:\w+\W+){0,10}(?:(?:improve|enhance|strengthen|increase|build|upgrade)\W+(?:\w+\W+){0,4}(?:climate|weather|storm|grid|physical)\s+resilien(?:cy|ce)|(?:harden|fortify|weatherize|relocate|flood[\s-]?proof)\W+(?:\w+\W+){0,5}(?:infrastructure|facilities|grid|assets?|supply\s+chains?|properties|operations?)|(?:prepare\s+for|respond\s+to|adapt\s+to|remedy|mitigate)\W+(?:\w+\W+){0,6}(?:(?:physical\s+)?effects?\s+of\s+climate\s+change|physical\s+climate\s+risks?|natural\s+disasters?|extreme\s+weather|severe\s+weather)|(?:resume|restore|rebuild|repair)\W+(?:\w+\W+){0,6}(?:operations?|facilities|infrastructure)\W+(?:\w+\W+){0,6}(?:natural\s+disasters?|extreme\s+weather|severe\s+weather|hurricanes?|wildfires?|floods?))\b|\bclimate\s+resilien(?:cy|ce)\W+(?:\w+\W+){0,10}(?:costs?|expenses?|expenditures?|investments?|infrastructure|supply\s+chains?|facilities|operations?)\b)
```

**Negative Patterns (Vetoes):**
- `\bchanging\s+market\s+dynamics\W+(?:\w+\W+){0,6}global\s+policy\s+developments\b`
- `\b(?:environmental,\s+(?:occupational,\s+)?health\s+and\s+safety|hazardous\s+materials?|environmental\s+regulatory\s+approvals?)\b`
- `\b(?:tax\s+cuts\s+and\s+jobs\s+act|cafe\s+standards|ira\s+incentives|clean\s+energy\s+credits?)\b`
- `\b(?:for\s+a\s+discussion\s+of|see\s+(?:the\s+)?item\s+1a)\b`

---

### `PR_04_weather_power_utility_outages`
- **Description:** Captures disclosures of power outages, utility disruptions, grid failures, or public safety power shutoffs explicitly linked to climate change, wildfires, extreme weather, or storms within an operational, infrastructure, service-delivery, or business-risk context.
- **Expansion Mode:** `paragraph`
- **Anchor Lexicon:** `power outage, power disruption, power shutoff, utility outage, grid failure, blackout, brownout, public safety power shutoff, electricity disruption, water outage`
- **Rationale:** Directly motivated by Palo Alto Networks (Pos #18: infrastructure used to deliver products subject to risks from extreme weather events and power disruptions associated with climate change) and the Physical Risk domain specification for utility outages. Requiring a co-occurring operational or infrastructure risk context cleanly excludes bare historical location enumerations (ServiceNow FP #7) and non-climate utility or cyber outages.
- **Pattern Linter Status:** ✅ **Linter:** Valid syntax, no unbounded wildcards

```regex
(?:\b(?:infrastructure|data\s+centers?|facilities|operations?|manufacturing|supply\s+chains?|business\s+(?:continuity|operations?)|deliver(?:ing)?[^\w\.?!]+(?:\w+[^\w\.?!]+){0,3}(?:products?|services?)|financial\s+(?:results?|condition|losses?)|increased[^\w\.?!]+(?:\w+[^\w\.?!]+){0,2}costs?|subject\s+to\s+risks?\s+from|adversely\s+(?:affect|impact)(?:s|ed|ing)?)\b[^\w\.?!]+(?:\w+[^\w\.?!]+){0,15}(?:\b(?:climate\s+change|extreme\s+weather|severe\s+weather|wildfires?|hurricanes?|storms?|freezes?|blizzards?|floods?|flooding|heat\s+waves?|droughts?|natural\s+disasters?)\b[^\w\.?!]+(?:\w+[^\w\.?!]+){0,8}\b(?:(?:power|electricity|electrical|utility|utilities|grid|energy|water)\s+(?:outages?|disruptions?|interruptions?|failures?|shutoffs?|blackouts?|shortages?)|blackouts?|brownouts?|public\s+safety\s+power\s+shutoffs?|psps)\b|\b(?:(?:power|electricity|electrical|utility|utilities|grid|energy|water)\s+(?:outages?|disruptions?|interruptions?|failures?|shutoffs?|blackouts?|shortages?)|blackouts?|brownouts?|public\s+safety\s+power\s+shutoffs?|psps)\b[^\w\.?!]+(?:\w+[^\w\.?!]+){0,8}\b(?:climate\s+change|extreme\s+weather|severe\s+weather|wildfires?|hurricanes?|storms?|freezes?|blizzards?|floods?|flooding|heat\s+waves?|droughts?|natural\s+disasters?)\b)|(?:\b(?:(?:power|electricity|electrical|utility|utilities|grid|energy|water)\s+(?:outages?|disruptions?|interruptions?|failures?|shutoffs?|blackouts?|shortages?)|blackouts?|brownouts?|public\s+safety\s+power\s+shutoffs?|psps)\b[^\w\.?!]+(?:\w+[^\w\.?!]+){0,8}\b(?:climate\s+change|extreme\s+weather|severe\s+weather|wildfires?|hurricanes?|storms?|freezes?|blizzards?|floods?|flooding|heat\s+waves?|droughts?|natural\s+disasters?)\b|\b(?:climate\s+change|extreme\s+weather|severe\s+weather|wildfires?|hurricanes?|storms?|freezes?|blizzards?|floods?|flooding|heat\s+waves?|droughts?|natural\s+disasters?)\b[^\w\.?!]+(?:\w+[^\w\.?!]+){0,8}\b(?:(?:power|electricity|electrical|utility|utilities|grid|energy|water)\s+(?:outages?|disruptions?|interruptions?|failures?|shutoffs?|blackouts?|shortages?)|blackouts?|brownouts?|public\s+safety\s+power\s+shutoffs?|psps)\b)[^\w\.?!]+(?:\w+[^\w\.?!]+){0,15}\b(?:infrastructure|data\s+centers?|facilities|operations?|manufacturing|supply\s+chains?|business\s+(?:continuity|operations?)|deliver(?:ing)?[^\w\.?!]+(?:\w+[^\w\.?!]+){0,3}(?:products?|services?)|financial\s+(?:results?|condition|losses?)|increased[^\w\.?!]+(?:\w+[^\w\.?!]+){0,2}costs?|adversely\s+(?:affect|impact)(?:s|ed|ing)?)\b)
```

**Negative Patterns (Vetoes):**
- `\b(?:cyberattack|ransomware|malware|denial\s+of\s+service)\b`
- `\b(?:for\s+a\s+discussion\s+of|see\s+(?:the\s+)?item\s+1a)\b`
- `\b(?:environmental,\s+(?:occupational,\s+)?health\s+and\s+safety|hazardous\s+materials?)\b`

---

### `PR_05_physical_hazard_insurance_costs`
- **Description:** Identifies disclosures of rising insurance premiums, higher deductibles, underwriting constraints, reduced property/catastrophe coverage availability, or uninsurable losses explicitly linked to natural disasters, severe weather events, or physical climate risks.
- **Expansion Mode:** `paragraph`
- **Anchor Lexicon:** `insurance premiums, insurance coverage, property insurance, catastrophe insurance, flood insurance, wildfire insurance, deductibles, uninsurable, self-insure, underwriting`
- **Rationale:** Motivated by Lockheed Martin (Pos #2) and the Physical Risk specification targeting increased insurance premiums and underwriting constraints from weather extremes. Requiring an explicit meteorological or natural disaster anchor prevents false matches on generic insurance inadequacy disclosures (Broadcom FP #15) and non-climate D&O, cyber, or health insurance discussions.
- **Pattern Linter Status:** ✅ **Linter:** Valid syntax, no unbounded wildcards

```regex
(?:\b(?:natural\s+disasters?|extreme\s+weather|severe\s+weather|catastrophic\s+weather|hurricanes?|wildfires?|floods?|flooding|tornado(?:es|s)?|windstorms?|hailstorms?|storms?|physical\s+climate\s+risks?|climate[\s-]+related\s+(?:events?|risks?|hazards?|disasters?)|effects?\s+of\s+climate\s+change)\b\W+(?:\w+\W+){0,22}\b(?:insurance\s+(?:premiums?|costs?|rates?|coverage|availability|capacity|policies|underwriting)|property\s+insurance|catastrophe\s+insurance|flood\s+insurance|wildfire\s+insurance|insurers?\s+(?:may\s+)?(?:increase|raise|limit|restrict|withdraw|exit|refuse)|(?:higher|increased|rising)\s+(?:insurance\s+)?(?:premiums?|deductibles?)|uninsurable|self[\s-]+insur(?:e|ed|ing|ance)|unable\s+to\s+(?:obtain|maintain|secure)\s+(?:adequate\s+)?insurance)\b|\b(?:insurance\s+(?:premiums?|costs?|rates?|coverage|availability|capacity|policies|underwriting)|property\s+insurance|catastrophe\s+insurance|flood\s+insurance|wildfire\s+insurance|insurers?\s+(?:may\s+)?(?:increase|raise|limit|restrict|withdraw|exit|refuse)|(?:higher|increased|rising)\s+(?:insurance\s+)?(?:premiums?|deductibles?)|uninsurable|self[\s-]+insur(?:e|ed|ing|ance)|unable\s+to\s+(?:obtain|maintain|secure)\s+(?:adequate\s+)?insurance)\b\W+(?:\w+\W+){0,22}\b(?:natural\s+disasters?|extreme\s+weather|severe\s+weather|catastrophic\s+weather|hurricanes?|wildfires?|floods?|flooding|tornado(?:es|s)?|windstorms?|hailstorms?|storms?|physical\s+climate\s+risks?|climate[\s-]+related\s+(?:events?|risks?|hazards?|disasters?)|effects?\s+of\s+climate\s+change)\b)
```

**Negative Patterns (Vetoes):**
- `\b(?:cyber(?:security)?\s+insurance|directors?\s+and\s+officers?\s+insurance|d&o\s+insurance|product\s+liability\s+insurance|medical\s+malpractice|health\s+insurance\s+premiums?)\b`
- `\b(?:for\s+a\s+discussion\s+of|see\s+(?:the\s+)?item\s+1a)\b`
- `\b(?:environmental\s+regulations,\s+including\s+in\s+relation\s+to\s+climate\s+change)\b`

---

### `PR_06_physical_climate_asset_exposure`
- **Description:** Captures disclosures of physical property, facility, or business exposure to escalating climate-related events, historical or prospective property damage from natural disasters, and prolonged operational recovery times following physical disaster events.
- **Expansion Mode:** `paragraph`
- **Anchor Lexicon:** `exposure to climate-related events, properties have suffered damage, natural disasters, weather conditions, prolonged interruption, significant recovery time, damage to infrastructure, increase in intensity, physical climate risks`
- **Rationale:** Motivated by Adobe (Pos #1: exposure to climate-related events that may harm our business may continue to increase in intensity), Lockheed Martin (Pos #2: properties have suffered damage from natural disasters), RTX (Pos #17: impact from natural disasters and weather conditions), and Gilead (Pos #22: natural disaster causing significant recovery time and prolonged interruption). Excludes bare risk headings (Salesforce FP #2, Adobe FP #9), demand-only statements (Mondelez FP #1), and unlinked local hazard lists (ServiceNow FP #7).
- **Pattern Linter Status:** ✅ **Linter:** Valid syntax, no unbounded wildcards

```regex
(?:\b(?:properties|facilities|buildings?|stores?|plants?|warehouses?|data\s+centers?|infrastructure|assets?|equipment|operations?)\b[^\w\.?!]+(?:\w+[^\w\.?!]+){0,8}\b(?:suffered|experienced|sustained|incurred|subject\s+to|vulnerable\s+to|exposed\s+to)\b[^\w\.?!]+(?:\w+[^\w\.?!]+){0,6}\b(?:damage|losses?|destruction|prolonged\s+interruption)\b[^\w\.?!]+(?:\w+[^\w\.?!]+){0,6}\b(?:natural\s+disasters?|extreme\s+weather|severe\s+weather|weather\s+(?:events?|conditions?)|climate[\s-]+related\s+events?)\b|\b(?:natural\s+disasters?|climate[\s-]+related\s+events?)\b[^\w\.?!]+(?:\w+[^\w\.?!]+){0,12}\b(?:damage\s+to[^\w\.?!]+(?:\w+[^\w\.?!]+){0,4}(?:properties|facilities|infrastructure|assets?)|prolonged\s+interruption|significant\s+recovery\s+time|harm\s+our\s+business|increase\s+in\s+(?:frequency|intensity|severity)[^\w\.?!]+(?:\w+[^\w\.?!]+){0,6}(?:harm|disrupt|damage|adversely\s+affect))\b|\bexposure\s+to[^\w\.?!]+(?:\w+[^\w\.?!]+){0,4}(?:climate[\s-]+related\s+(?:events?|physical\s+risks?)|physical\s+climate\s+risks?|extreme\s+weather|severe\s+weather)\b[^\w\.?!]+(?:\w+[^\w\.?!]+){0,12}\b(?:harm|disrupt|damage|adversely\s+affect|increase\s+in\s+(?:intensity|frequency|severity)|business|operations?|facilities|assets?)\b|\b(?:impact|risks?)\s+from\s+natural\s+disasters?\s+and\s+(?:adverse\s+|extreme\s+|severe\s+)?weather\s+(?:conditions?|events?)\b[^\w\.?!]+(?:\w+[^\w\.?!]+){0,10}\b(?:impact|affect|disrupt|damage|uncertainties)\b[^\w\.?!]+(?:\w+[^\w\.?!]+){0,5}\b(?:business(?:es)?|operations?|facilities|financial)\b)
```

**Negative Patterns (Vetoes):**
- `\b(?:physical\s+risks\s+(?:are|refer\s+to)\s+(?:the\s+)?risks|manifest(?:ing)?\s+as\s+physical\s+or\s+transition\s+risks)\b`
- `\b(?:active\s+shooter|acts?\s+of\s+war|military\s+conflicts?)\b`
- `\b(?:labor\s+or\s+trade\s+disputes?|tariff\s+policy\s+changes?|natural\s+or\s+human[\s-]+caused\s+disasters?)\b`
- `\bchanging\s+market\s+dynamics\W+(?:\w+\W+){0,6}global\s+policy\s+developments\b`
- `\b(?:for\s+a\s+discussion\s+of|see\s+(?:the\s+)?item\s+1a|environmental\s+regulations,\s+including\s+in\s+relation\s+to\s+climate\s+change)\b`

---

### `PR_07_quantified_weather_catastrophe_losses`
- **Description:** Extracts discrete sentence-level quantitative financial disclosures reporting dollar-denominated property damage, catastrophe losses, storm restoration expenses, or weather-related financial claims explicitly attributed to acute meteorological hazards.
- **Expansion Mode:** `sentence`
- **Anchor Lexicon:** `catastrophe losses, storm restoration, weather-related losses, hurricane damage, wildfire losses, flood damage, severe convective storms, winter storm, freeze, million, billion`
- **Rationale:** Targets discrete quantitative physical-risk financial impacts in MD&A and footnote disclosures (dollar-denominated catastrophe losses, storm restoration costs, and wildfire/hurricane/flood damages) using sentence expansion mode. Actively vetoes non-weather M&A/capex tables, goodwill tables, tax-credit legislation (GM FP #13), and non-climate earthquake or cyber loss figures.
- **Pattern Linter Status:** ✅ **Linter:** Valid syntax, no unbounded wildcards

```regex
(?:\$\s?\d+(?:[,\.]\d+)*(?:\s*(?:million|billion|thousand)\b)?[^\w\.?!]+(?:\w+[^\w\.?!]+){0,15}\b(?:catastrophe\s+loss(?:es)?|storm\s+(?:restoration|damage|recovery|costs?)|weather[\s-]+related\s+(?:loss(?:es)?|damage|costs?|expenses?|claims?)|(?:hurricane|wildfire|tornado|flood|freeze|blizzard|hail|windstorm|winter\s+storm|tropical\s+storm|severe\s+(?:weather|storm|convective\s+storm))[\s-]+(?:related\s+)?(?:damage|loss(?:es)?|costs?|expenses?|claims?|impacts?|restoration))\b|\b(?:catastrophe\s+loss(?:es)?|storm\s+(?:restoration|damage|recovery)\s+costs?|weather[\s-]+related\s+(?:loss(?:es)?|damage|costs?|expenses?|claims?)|(?:hurricane|wildfire|tornado|flood|freeze|blizzard|hail|windstorm|winter\s+storm|tropical\s+storm|severe\s+(?:weather|storm|convective\s+storm))[\s-]+(?:related\s+)?(?:damage|loss(?:es)?|costs?|expenses?|claims?|restoration))\b[^\w\.?!]+(?:\w+[^\w\.?!]+){0,12}\$\s?\d+(?:[,\.]\d+)*(?:\s*(?:million|billion|thousand)\b)?)
```

**Negative Patterns (Vetoes):**
- `\b(?:acquisitions?\s+of|net\s+cash\s+used\s+in\s+investing|goodwill\s+(?:impairment|by\s+reporting\s+unit))\b`
- `\b(?:tax\s+cuts\s+and\s+jobs\s+act|cafe\s+standards|ira\s+incentives|clean\s+energy\s+credits?)\b`
- `\b(?:earthquake|cyber(?:attack|security)|ransomware)\s+(?:loss(?:es)?|damage|claims?)\b`

---

## Green Financing (7 Rules)

### `GF_01_green_sustainability_bonds`
- **Description:** Extracts corporate disclosures of dedicated green bond, green note, sustainability bond, sustainability-linked bond, or green commercial paper issuances, principal amounts, maturities, or net proceeds allocations to eligible green projects.
- **Expansion Mode:** `paragraph`
- **Anchor Lexicon:** `green bond, green notes, green senior notes, sustainability bond, sustainability-linked bond, sustainability-linked notes, climate bond, green commercial paper, green financing framework`
- **Rationale:** Targets dedicated green and sustainability bond debt disclosures (distinguished from routine Senior Notes or debt exchange offers in seeds #13 and #25) while explicitly vetoing vague boilerplate sustainability debt statements (Stage 2 FP #15), generic financing risk factors (FP #2), and routine environmental capex (FP #3).
- **Pattern Linter Status:** ✅ **Linter:** Valid syntax, no unbounded wildcards

```regex
(?:\b(?:green\s+(?:senior\s+)?(?:bonds?|notes?|debentures?|commercial\s+paper|sukuk)|sustainability(?:[-\s]linked)?\s+(?:senior\s+)?(?:bonds?|notes?)|climate\s+bonds?)\b(?:\W+\w+){0,25}\b(?:issued?|issuance|aggregate|principal|million|billion|due\s+20\d{2}|net\s+proceeds|allocat(?:ed?|ing|ion)|eligible\s+(?:green|sustainable|projects?)|maturity|offering|coupon|green\s+(?:bond|financing)\s+framework)\b|\b(?:issued?|issuance|aggregate\s+principal|net\s+proceeds|allocat(?:ed?|ing|ion))\b(?:\W+\w+){0,20}\b(?:green\s+(?:senior\s+)?(?:bonds?|notes?|debentures?|commercial\s+paper)|sustainability(?:[-\s]linked)?\s+(?:senior\s+)?(?:bonds?|notes?)|climate\s+bonds?)\b)
```

**Negative Patterns (Vetoes):**
- `\bon-balance\s+sheet\s+sustainable\s+finance\s+activity\b`
- `\binclusive\s+growth\b`
- `\bability\s+to\s+obtain\s+financing\s+on\s+favorable\s+terms\b`
- `\benvironmental\s+capital\s+expenditures\b`
- `\bremediate\s+previously\s+contaminated\b`

---

### `GF_02_sustainability_linked_credit_facilities`
- **Description:** Extracts sustainability-linked loans (SLLs), green credit facilities, and revolving credit agreements incorporating GHG emissions or ESG key performance indicator (KPI) pricing or margin adjustments.
- **Expansion Mode:** `paragraph`
- **Anchor Lexicon:** `sustainability-linked loan, sustainability-linked credit facility, sustainability-linked revolving credit, green credit facility, KPI pricing adjustment, margin adjustment, basis points`
- **Rationale:** Captures explicit sustainability-linked loan and credit facility structures with emissions-linked pricing mechanisms while filtering out generic utility debt covenant and interest rate risk disclosures (Stage 2 FP #2) and evolving ESG standard narratives (FP #9, FP #14).
- **Pattern Linter Status:** ✅ **Linter:** Valid syntax, no unbounded wildcards

```regex
(?:\b(?:sustainability[-\s]linked|green)\s+(?:revolving\s+)?(?:credit\s+(?:facilit(?:y|ies)|agreements?)|loans?|term\s+loans?|revolver)\b(?:\W+\w+){0,25}\b(?:million|billion|margin|interest\s+rate|applicable\s+rate|commitment\s+fee|pricing|basis\s+points?|bps|KPIs?|key\s+performance\s+indicators?|emissions?|GHG|greenhouse\s+gas|targets?|entered\s+into|amended)\b|\b(?:revolving\s+credit\s+(?:facilit(?:y|ies)|agreements?)|credit\s+(?:facilit(?:y|ies)|agreements?)|term\s+loan)\b(?:\W+\w+){0,25}\b(?:sustainability[-\s]linked|ESG[-\s]linked|(?:emissions?|GHG|greenhouse\s+gas|sustainability)\s+(?:KPIs?|key\s+performance\s+indicators?|targets?|metrics?))\b(?:\W+\w+){0,20}\b(?:margin|interest\s+rate|applicable\s+rate|commitment\s+fee|pricing\s+adjustment|basis\s+points?|bps)\b)
```

**Negative Patterns (Vetoes):**
- `\bability\s+to\s+obtain\s+financing\s+on\s+favorable\s+terms\b`
- `\bcompliance\s+with\s+debt\s+covenants\b`
- `\bstandards\s+and\s+expectations\s+for\s+ESG\s+matters\b`
- `\breputational\s+harm\b`

---

### `GF_03_tax_equity_renewable_investments`
- **Description:** Extracts disclosures of tax-equity investments, tax-equity financing partnerships, noncontrolling tax-equity interests, and HLBV accounting structures backing wind, solar, storage, or renewable energy projects.
- **Expansion Mode:** `paragraph`
- **Anchor Lexicon:** `tax equity, tax-equity investment, tax equity financing, tax equity investor, tax equity partnership, HLBV, hypothetical liquidation at book value, renewable sources`
- **Rationale:** Directly motivated by verified positive seed #23 (GE Aerospace tax equity investments generating renewable energy tax credits) and domain requirements for renewable tax-equity structures, while vetoing standalone statutory IRA summaries (Stage 2 FP #6, FP #12) and general government incentive risk factors (FP #11).
- **Pattern Linter Status:** ✅ **Linter:** Valid syntax, no unbounded wildcards

```regex
(?:\btax[-\s]equity\s+(?:investments?|investors?|financing|partnerships?|structures?|arrangements?|funds?|interests?|transactions?|projects?)\b(?:\W+\w+){0,25}\b(?:renewable|wind|solar|clean\s+energy|energy\s+storage|geothermal|photovoltaic|battery|production\s+tax\s+credits?|investment\s+tax\s+credits?|PTCs?|ITCs?|HLBV|hypothetical\s+liquidation|tax\s+credits?|VIEs?|variable\s+interest|power\s+projects?|generation\s+facilit(?:y|ies))\b|\b(?:renewable\s+(?:energy|sources?|power|projects?)|wind\s+(?:farm|energy|power|projects?)|solar\s+(?:energy|power|projects?|facilit(?:y|ies))|HLBV|hypothetical\s+liquidation\s+at\s+book\s+value)\b(?:\W+\w+){0,25}\btax[-\s]equity\s+(?:investments?|investors?|financing|partnerships?|structures?|arrangements?|funds?|interests?)\b)
```

**Negative Patterns (Vetoes):**
- `\bIRA\b(?:\W+\w+){0,15}\b(?:extends|expands|increases|signed\s+into\s+law)\b`
- `\bprovides\s+a\s+tax\s+credit\s+between\b`
- `\bbenefit\s+from\s+government\s+incentives\s+and\s+policies\b`
- `\benvironmental\s+capital\s+expenditures\b`

---

### `GF_04_clean_energy_tax_credit_monetization`
- **Description:** Extracts company-specific recognition, generation, monetization, sale, transfer, direct-pay election, or financial-statement accounting of clean-energy tax credits (PTC, ITC, IRC Sections 45, 45X, 45Y, 45Q, 45V, 48, 48E).
- **Expansion Mode:** `sentence`
- **Anchor Lexicon:** `production tax credit, investment tax credit, PTC, ITC, Section 45X, Section 45Q, Section 45Y, Section 48E, tax credit transfer, direct pay`
- **Rationale:** Motivated by company-specific tax credit accounting and monetization (such as credit generation/receivables in seed #21 and renewable tax credits in seed #23) while strictly requiring entity-specific recognition or transaction predicates and vetoing standalone statutory IRA/IRC summaries (Stage 2 FP #6, FP #12), generic incentive dependence (FP #11), and EPA regulatory changes (FP #5).
- **Pattern Linter Status:** ✅ **Linter:** Valid syntax, no unbounded wildcards

```regex
(?:\b(?:production\s+tax\s+credits?|investment\s+tax\s+credits?|clean\s+energy\s+tax\s+credits?|renewable\s+(?:energy|electricity)\s+(?:production\s+)?tax\s+credits?|advanced\s+manufacturing\s+production\s+(?:tax\s+)?credits?|carbon\s+oxide\s+sequestration\s+(?:tax\s+)?credits?|clean\s+hydrogen\s+(?:production\s+)?tax\s+credits?|PTCs?|ITCs?|Sections?\s+(?:45[A-Z]?|48[A-Z]?)(?:\s*(?:,|and|or)\s*(?:45[A-Z]?|48[A-Z]?)){0,4}(?:\W+\w+){0,8}(?:tax\s+)?credits?)\b(?:\W+\w+){0,20}\b(?:recognized|recorded|generated|earned|sold|transferred|monetized|purchased|received|realized|deferred|utilized|elected\s+direct\s+pay|transfer\s+agreements?|sale\s+agreements?)\b(?:\W+\w+){0,15}(?:\$\s*\d|\b(?:million|billion|income\s+tax\s+benefit|effective\s+tax\s+rate|cost\s+of\s+(?:sales|goods|revenues?)|receivable|proceeds|cash\s+flows?)\b)|\b(?:recognized|recorded|generated|earned|sold|transferred|monetized|purchased|received|realized|proceeds\s+from\s+the\s+sale\s+of|sale\s+of|transfer\s+of)\b(?:\W+\w+){0,15}(?:\$\s*\d|\b(?:million|billion)\b)?(?:\W+\w+){0,12}\b(?:production\s+tax\s+credits?|investment\s+tax\s+credits?|clean\s+energy\s+tax\s+credits?|renewable\s+(?:energy|electricity)\s+(?:production\s+)?tax\s+credits?|advanced\s+manufacturing\s+production\s+(?:tax\s+)?credits?|carbon\s+oxide\s+sequestration\s+(?:tax\s+)?credits?|PTCs?|ITCs?|Sections?\s+(?:45[A-Z]?|48[A-Z]?)\s+(?:tax\s+)?credits?)\b)
```

**Negative Patterns (Vetoes):**
- `\b(?:IRA|Inflation\s+Reduction\s+Act)\b(?:\W+\w+){0,15}\b(?:extends|expands|increases|signed\s+into\s+law|allows\s+for\s+the\s+transferability)\b`
- `\bprovides\s+a\s+tax\s+credit\s+between\b`
- `\b(?:may|can|could)\s+be\s+claimed\s+by\s+(?:our\s+)?customers\b`
- `\bbenefit\s+from\s+government\s+incentives\s+and\s+policies\b`
- `\bEPA\s+proposed\s+to\s+remove\s+GHG\s+regulations\b`

---

### `GF_05_clean_energy_vie_project_finance`
- **Description:** Extracts disclosures of consolidated or unconsolidated clean-power and renewable-energy Variable Interest Entities (VIEs) as well as non-recourse renewable project financing arrangements.
- **Expansion Mode:** `paragraph`
- **Anchor Lexicon:** `variable interest entity, VIE, primary beneficiary, non-recourse project debt, project financing, wind, solar, renewable generation, battery storage`
- **Rationale:** Motivated by clean-power VIE consolidation disclosures (seed #16 NextEra Energy) while requiring explicit co-occurrence with renewable generation or storage assets to exclude non-climate data center VIE backstops (seed #5), mortgage securitizations (seed #24), and generic utility financing risks (Stage 2 FP #2).
- **Pattern Linter Status:** ✅ **Linter:** Valid syntax, no unbounded wildcards

```regex
(?:\b(?:variable\s+interest\s+entit(?:y|ies)|VIEs?|non[-\s]?recourse\s+(?:project\s+)?(?:debt|financing|loans?)|project[-\s]level\s+(?:debt|financing))\b(?:\W+\w+){0,25}\b(?:renewable\s+(?:energy|power|generation|projects?|assets?)|wind\s+(?:farm|energy|power|projects?|generation|assets?)|solar\s+(?:energy|power|projects?|facilit(?:y|ies)|generation|assets?)|clean\s+(?:energy|power)|battery\s+storage|energy\s+storage|geothermal|hydroelectric)\b|\b(?:renewable\s+(?:energy|power|generation|projects?|assets?)|wind\s+(?:farm|energy|power|projects?|generation)|solar\s+(?:energy|power|projects?|facilit(?:y|ies)|generation)|clean\s+(?:energy|power)|battery\s+storage|energy\s+storage)\b(?:\W+\w+){0,25}\b(?:variable\s+interest\s+entit(?:y|ies)|VIEs?|non[-\s]?recourse\s+(?:project\s+)?(?:debt|financing|loans?)|project[-\s]level\s+(?:debt|financing))\b)
```

**Negative Patterns (Vetoes):**
- `\b(?:residential|commercial)\s+mortgages\b`
- `\bcredit\s+backstops\b(?:\W+\w+){0,10}\bdata\s+center\b`
- `\bability\s+to\s+obtain\s+financing\s+on\s+favorable\s+terms\b`
- `\benvironmental\s+capital\s+expenditures\b`

---

### `GF_06_bank_sustainable_finance_commitments`
- **Description:** Extracts quantitative financial institution sustainable-finance, green lending, climate transition financing, and underwriting or capital mobilization targets and volume disclosures.
- **Expansion Mode:** `paragraph`
- **Anchor Lexicon:** `sustainable finance, green financing, green lending, climate finance, low-carbon financing, mobilize, facilitate, underwriting, commitment`
- **Rationale:** Captures concrete bank and lender sustainable-finance targets, lending volumes, and underwriting commitments while requiring explicit quantitative or mobilization predicates and actively vetoing high-level boilerplate sustainable finance references (Stage 2 FP #15), ESG reputational risk factors (FP #14), and general ESG standard commentary (FP #9).
- **Pattern Linter Status:** ✅ **Linter:** Valid syntax, no unbounded wildcards

```regex
(?:\b(?:sustainable\s+finance|green\s+(?:finance|financing|lending)|climate\s+(?:finance|financing)|low[-\s]carbon\s+(?:transition\s+)?financing|clean\s+energy\s+financing)\b(?:\W+\w+){0,18}\b(?:targets?|goals?|commitments?|pledges?|mobiliz(?:ed?|ing)|facilitat(?:ed?|ing)|underwr(?:ite|iting|itten|ote)|deploy(?:ed|ing)?|originat(?:ed?|ing)|lend(?:ing)?)\b(?:\W+\w+){0,18}(?:\$\s*\d|\b(?:million|billion|trillion|20\d{2})\b)|(?:\$\s*\d[\d,\.]*\s*(?:million|billion|trillion))\b(?:\W+\w+){0,15}\b(?:sustainable\s+finance|green\s+(?:finance|financing|lending)|climate\s+(?:finance|financing)|clean\s+energy\s+financing|low[-\s]carbon\s+financing)\b(?:\W+\w+){0,15}\b(?:targets?|goals?|commitments?|pledges?|mobiliz(?:ed?|ing)|facilitat(?:ed?|ing)|underwr(?:ite|iting|itten|ote)|lend(?:ing)?|activit(?:y|ies))\b)
```

**Negative Patterns (Vetoes):**
- `\bon-balance\s+sheet\s+sustainable\s+finance\s+activity\b`
- `\binclusive\s+growth\b`
- `\breputational\s+harm\b`
- `\bnegative\s+public\s+sentiment\b`
- `\bstandards\s+and\s+expectations\s+for\s+ESG\s+matters\b`

---

### `GF_07_climate_investment_funds_and_vc`
- **Description:** Extracts corporate or institutional launches, capital commitments, and equity deployments through dedicated climate innovation funds, decarbonization investment funds, energy transition funds, or green venture funds.
- **Expansion Mode:** `paragraph`
- **Anchor Lexicon:** `climate innovation fund, climate investment fund, climate transition fund, energy transition fund, decarbonization fund, green infrastructure fund, clean tech fund, climate venture fund`
- **Rationale:** Covers dedicated corporate and institutional climate investment and venture funds specified in the Green Financing taxonomy while avoiding matches on general environmental compliance capex (Stage 2 FP #3), industry coalition SAF policy advocacy (FP #7), and climate reputational risk disclosures (FP #14).
- **Pattern Linter Status:** ✅ **Linter:** Valid syntax, no unbounded wildcards

```regex
(?:\b(?:climate\s+(?:innovation|investment|transition|impact|venture|tech(?:nology)?)\s+funds?|green\s+(?:investment|infrastructure|venture)\s+funds?|clean\s+(?:energy|tech(?:nology)?)\s+(?:investment|venture)\s+funds?|decarbonization\s+(?:investment\s+)?funds?|energy\s+transition\s+(?:investment\s+)?funds?)\b(?:\W+\w+){0,20}\b(?:invest(?:ed|ing|ments?)?|commit(?:ted|ments?)?|capital|funding|million|billion|launched|established|portfolio|deploy(?:ed|ing)?)\b|\b(?:launched|established|committed|invested)\b(?:\W+\w+){0,15}(?:\$\s*\d|\b(?:million|billion)\b)?(?:\W+\w+){0,12}\b(?:climate\s+(?:innovation|investment|transition|impact|venture|tech(?:nology)?)\s+funds?|green\s+(?:investment|infrastructure|venture)\s+funds?|clean\s+(?:energy|tech(?:nology)?)\s+(?:investment|venture)\s+funds?|decarbonization\s+(?:investment\s+)?funds?|energy\s+transition\s+(?:investment\s+)?funds?)\b)
```

**Negative Patterns (Vetoes):**
- `\benvironmental\s+capital\s+expenditures\b`
- `\bremediate\s+previously\s+contaminated\b`
- `\bscale\s+SAF\s+supply\b`
- `\bglobal\s+policy\s+frameworks\b`
- `\breputational\s+harm\b`

---

## Governance (7 Rules)

### `GV_01_board_committee_climate_oversight`
- **Description:** Captures disclosures of Board of Directors or dedicated Board committees (e.g., Sustainability, Corporate Responsibility, Nominating & Governance, Audit, Risk) holding formal oversight, charter authority, or review responsibilities for climate, GHG emissions, or ESG matters.
- **Expansion Mode:** `paragraph`
- **Anchor Lexicon:** `Sustainability Committee, Corporate Responsibility Committee, Board of Directors, Nominating and Corporate Governance Committee, climate oversight, ESG issues, committee charter`
- **Rationale:** Motivated by Positive Seed #11 (Gilead Sciences Corporate Responsibility Committee reviewing and integrating ESG issues) and Positive Seed #2 (PepsiCo Board and Committee risk communication). Actively vetoes cybersecurity oversight (FP #2), generic board independence (FP #9), unspecific firmwide governance statements (FP #11), generic strategic plan Board review (FP #15), and ESG reputational risk factors (FP #5, #8, #13, #14).
- **Pattern Linter Status:** ✅ **Linter:** Valid syntax, no unbounded wildcards

```regex
(?:(?:sustainability|corporate\s+responsibility|environmental(?:\s*,\s*health\s+and\s+safety|\s+and\s+social)?|esg|climate(?:\s+change|\s+risk)?|public\s+(?:responsibility|policy))\s+(?:and\s+(?:governance|social|responsibility|safety|sustainability)\s+)?committee\W+(?:\w+\W+){0,25}(?:board(?:\s+of\s+directors)?|oversee\w*|oversight|charter|responsible\s+for|review\w*|supervis\w*|monitor\w*|esg|climate|sustainab\w*|emissions?|decarboniz\w*)\b|\b(?:board\s+of\s+directors|(?:nominating|governance|audit|risk|public\s+policy|compensation)\s+(?:and\s+(?:corporate\s+)?(?:governance|sustainability|risk|public\s+policy|nominating)\s+)?committee)\W+(?:\w+\W+){0,18}(?:oversee\w*|oversight|charter|responsible\s+for|reviews?|monitors?|evaluates?|receives?\s+(?:regular\s+)?(?:updates?|reports?))\W+(?:\w+\W+){0,18}(?:climate(?:\s*-?\s*related)?|greenhouse\s+gas|ghg|carbon\s+emissions?|decarboniz\w*|net\s*-?\s*zero|sustainab\w*|esg\s+(?:matters?|risks?|issues?|strategy|goals?|initiatives?|program))\b)
```

**Negative Patterns (Vetoes):**
- `\b(?:cybersecurity|information\s+security|data\s+privacy|ransomware|incident\s+response\s+plan)\b`
- `\b(?:majority\s+of\s+independent\s+directors|highest\s+quality\s+corporate\s+governance|director\s+independence\s+standards?)\b`
- `\b(?:firmwide\s+and\s+legal\s+entity\s+levels?|risk\s+management\s+governance\s+structure)\b`
- `\b(?:strategic\s+plan\s+is\s+presented\s+to\s+the\s+board|oversight\s+of\s+strategic\s+risk|consent\s+orders?)\b`
- `\b(?:reputational\s+(?:or\s+financial\s+)?harm|negative\s+public\s+sentiment|differing\s+views\s+on\s+matters)\b`

---

### `GV_02_executive_climate_governance_roles`
- **Description:** Identifies dedicated executive leadership roles (e.g., Chief Sustainability Officer, Head of Sustainability) and cross-functional management councils or steering committees tasked with governing climate and sustainability risks.
- **Expansion Mode:** `paragraph`
- **Anchor Lexicon:** `Chief Sustainability Officer, Chief Climate Officer, Sustainability Steering Committee, Climate Council, ESG Working Group, heads of Enterprise Risk, executive management climate oversight`
- **Rationale:** Motivated by Positive Seed #2 (PepsiCo executive risk leadership including heads of Enterprise Risk and Sustainability) and governance domain criteria for executive climate structures. Excludes generic officer rosters and vetoes cybersecurity roles (FP #2), generic strategic management committees (FP #15), and broad firmwide risk governance distractors (FP #11).
- **Pattern Linter Status:** ✅ **Linter:** Valid syntax, no unbounded wildcards

```regex
(?:\b(?:chief\s+(?:sustainability|climate|esg)\s+officer|(?:vp|vice\s+president|head|director|officer)\s+of\s+(?:global\s+)?(?:sustainability|climate|esg|environmental\s+(?:sustainability|affairs))|(?:sustainability|climate(?:\s+change|\s+risk)?|esg|decarbonization|net\s*-?\s*zero)\s+(?:steering\s+committee|council|task\s+force|working\s+group|executive\s+committee|governance\s+committee|office))\b|\bheads?\s+of\s+enterprise\s+risk\W+(?:\w+\W+){0,20}sustainability\b|\b(?:executive\s+(?:management|leadership|committee)|senior\s+(?:management|leadership|executives?))\W+(?:\w+\W+){0,15}(?:oversee\w*|manag\w*|direct\w*|govern\w*|accountab\w*|responsible\s+for)\W+(?:\w+\W+){0,15}(?:climate(?:\s*-?\s*related)?\s+(?:risks?|strategy|initiatives?|goals?|transition)|(?:esg|sustainability)\s+(?:strategy|program|governance|risks?)|ghg\s+emissions?)\b)
```

**Negative Patterns (Vetoes):**
- `\b(?:cybersecurity|information\s+security|data\s+privacy|chief\s+information\s+security\s+officer)\b`
- `\b(?:firmwide\s+and\s+legal\s+entity\s+levels?|risk\s+management\s+governance\s+structure)\b`
- `\b(?:strategic\s+plan|oversight\s+of\s+strategic\s+risk|capital\s+allocation|consent\s+orders?)\b`
- `\b(?:reputational\s+(?:or\s+financial\s+)?harm|negative\s+public\s+sentiment|stakeholder\s+expectations\s+may\s+vary)\b`

---

### `GV_03_executive_compensation_climate_metrics`
- **Description:** Extracts disclosures linking executive compensation, annual bonuses, or short- and long-term incentive plans (STIP/LTIP) to GHG emissions reductions, decarbonization, or climate/sustainability performance metrics.
- **Expansion Mode:** `sentence`
- **Anchor Lexicon:** `executive compensation, annual incentive, long-term incentive, short-term incentive, Compensation Committee, emissions reduction targets, climate metrics`
- **Rationale:** Targets core Governance requirement of climate-linked executive pay while strictly requiring both an incentive-compensation anchor and a climate/emissions metric predicate. Actively vetoes routine ASC 718 stock-based compensation footnotes (such as the noisy equity-plan table in Seed #1), cybersecurity (FP #2), and ESG reputational risk factors (FP #8, #12, #13).
- **Pattern Linter Status:** ✅ **Linter:** Valid syntax, no unbounded wildcards

```regex
(?:\b(?:executive\s+compensation|incentive\s+(?:plan|compensation|program|awards?|pay)|annual\s+(?:bonus|incentive)|short\s*-?\s*term\s+incentive|long\s*-?\s*term\s+incentive|performance\s+(?:shares?|units?|metrics?|scorecard)|variable\s+(?:pay|compensation)|compensation\s+committee)\W+(?:\w+\W+){0,22}(?:tied|link\w*|align\w*|incorporat\w*|includ\w*|weight\w*|based\s+on|evaluat\w*|measur\w*|contingent\s+upon)\W+(?:\w+\W+){0,18}(?:climate(?:\s*-?\s*related)?|greenhouse\s+gas|ghg|carbon(?:\s+intensity|\s+reduction|\s+footprint)?|emissions?\s+reduction|decarboniz\w*|net\s*-?\s*zero|renewable\s+energy|sustainab\w*\s+(?:goals?|targets?|metrics?|kpis?)|esg\s+(?:goals?|targets?|metrics?|scorecard|performance))\b|\b(?:climate(?:\s*-?\s*related)?|greenhouse\s+gas|ghg|carbon|emissions?\s+reduction|decarboniz\w*|sustainab\w*|esg)\s+(?:goals?|targets?|metrics?|kpis?|objectives?|performance)\W+(?:\w+\W+){0,18}(?:tied|link\w*|incorporat\w*|factor\w*|weighted|embedded|included)\W+(?:\w+\W+){0,15}(?:executive\s+compensation|annual\s+(?:bonus|incentive)|incentive\s+(?:plan|compensation|pay)|long\s*-?\s*term\s+incentive|short\s*-?\s*term\s+incentive|management\s+compensation)\b)
```

**Negative Patterns (Vetoes):**
- `\b(?:stock\s*-?\s*based\s+compensation\s+expense|black\s*-?\s*scholes|asc\s+718|stock\s+option\s+exercises?|reserves?\s+\d+\s+million\s+shares)\b`
- `\b(?:reputational\s+(?:or\s+financial\s+)?harm|negative\s+public\s+sentiment|regulatory\s+fines?\s+and\s+penalties)\b`
- `\b(?:cybersecurity|information\s+security)\b`

---

### `GV_04_climate_erm_and_scenario_analysis`
- **Description:** Captures integration of climate-related risks into Enterprise Risk Management (ERM) processes as well as formal climate scenario analysis (1.5C/2C, IEA, NGFS, RCP/SSP pathways), climate stress testing, and internal carbon pricing governance.
- **Expansion Mode:** `paragraph`
- **Anchor Lexicon:** `Enterprise Risk Management, ERM, climate scenario analysis, climate stress testing, 1.5C, 2C, IEA NZE, NGFS, internal carbon price`
- **Rationale:** Motivated by Governance ERM/scenario analysis specifications and climate risk strategy contexts (Positive Seeds #2, #4, #16). Vetoes cybersecurity risk management programs (FP #2), generic strategic risk frameworks (FP #15), broad risk governance structure boilerplate (FP #11), and climate reputational risk factors (FP #13).
- **Pattern Linter Status:** ✅ **Linter:** Valid syntax, no unbounded wildcards

```regex
(?:\b(?:enterprise\s+risk\s+management|erm)\W+(?:\w+\W+){0,20}(?:climate(?:\s*-?\s*related)?|greenhouse\s+gas|ghg|carbon|transition\s+risks?|physical\s+risks?|sustainab\w*|esg)\W+(?:\w+\W+){0,15}(?:risks?|assessment|framework|process|program|integrat\w*|incorporat\w*|identif\w*|evaluat\w*|mitigat\w*|manage\w*)\b|\b(?:climate(?:\s*-?\s*related)?\s+risks?|physical\s+and\s+transition\s+risks?)\W+(?:\w+\W+){0,18}(?:integrat\w*|incorporat\w*|embedd\w*|evaluat\w*|assess\w*|manag\w*)\W+(?:\w+\W+){0,15}(?:enterprise\s+risk\s+management|erm|risk\s+management\s+(?:framework|program|process|system))\b|\b(?:climate(?:\s*-?\s*related)?\s+(?:scenario\s+analysis|stress\s+test\w*|risk\s+modeling|sensitivity\s+analysis)|(?:scenario\s+analysis|stress\s+test\w*|resilience\s+assessment)\W+(?:\w+\W+){0,20}(?:1\.5\s*°?\s*c|2\.?0?\s*°?\s*c|well\s*-?\s*below\s+2|iea\s+(?:nze|sds|aps|steps)|ngfs|rcp\s*[2468]|ssp\s*[1-5]|net\s*-?\s*zero\s+pathway|paris\s+agreement)|internal\s+(?:carbon\s+pric\w*|shadow\s+pric\w*\s+(?:on|of)\s+carbon))\b)
```

**Negative Patterns (Vetoes):**
- `\b(?:cybersecurity|information\s+security|incident\s+response\s+plan)\b`
- `\b(?:firmwide\s+and\s+legal\s+entity\s+levels?|risk\s+management\s+governance\s+structure)\b`
- `\b(?:oversight\s+of\s+strategic\s+risk|capital\s+allocation|consent\s+orders?)\b`
- `\b(?:reputational\s+(?:or\s+financial\s+)?harm|negative\s+public\s+sentiment|regulatory\s+scrutiny,\s+litigation)\b`

---

### `GV_05_climate_reporting_frameworks_alignment`
- **Description:** Identifies substantive corporate reporting alignment with recognized climate disclosure frameworks and standards including TCFD, ISSB (IFRS S1/S2), SASB, CDP, and the GHG Protocol Corporate Standard.
- **Expansion Mode:** `sentence`
- **Anchor Lexicon:** `TCFD, Task Force on Climate-related Financial Disclosures, ISSB, IFRS S2, SASB, CDP, GHG Protocol`
- **Rationale:** Targets substantive climate framework reporting alignment (TCFD, SASB, ISSB/IFRS S2, GHG Protocol) while explicitly vetoing passive materiality-disclaimer boilerplate such as 'informed by standards and guidelines' (FP #10) as well as regulatory-tracking and reputational risk factors (FP #7, #12, #13).
- **Pattern Linter Status:** ✅ **Linter:** Valid syntax, no unbounded wildcards

```regex
(?:\b(?:align\w*|report\w*|disclos\w*|prepar\w*|publish\w*|framework|recommendations?|standards?|metrics?|index|mapped|accordance\s+with|consistent\s+with|adopt\w*|implement\w*)\W+(?:\w+\W+){0,15}(?:tcfd|task\s+force\s+on\s+climate\s*-?\s*related\s+financial\s+disclosures|issb|international\s+sustainability\s+standards\s+board|ifrs\s+s[12]|sasb|sustainability\s+accounting\s+standards\s+board|cdp(?:\s+climate)?|ghg\s+protocol\s+(?:corporate|scope))\b|\b(?:tcfd|task\s+force\s+on\s+climate\s*-?\s*related\s+financial\s+disclosures|issb|ifrs\s+s[12]|sasb|ghg\s+protocol)\W+(?:\w+\W+){0,15}(?:report|disclosure|framework|recommendations?|alignment|aligned|standards?|index|pillars?|methodology|guidance)\b)
```

**Negative Patterns (Vetoes):**
- `\binformed\s+by\s+(?:standards|frameworks|guidelines)\b`
- `\bmateriality\s+thresholds?\s+in\s+(?:those|such)\s+standards\b`
- `\b(?:evolving\s+legal\s+environment|outside\s+(?:of\s+)?our\s+control|regulatory\s+fines?\s+and\s+penalties)\b`
- `\b(?:reputational\s+(?:or\s+financial\s+)?harm|negative\s+public\s+sentiment)\b`

---

### `GV_06_third_party_ghg_emissions_assurance`
- **Description:** Extracts disclosures of independent third-party verification, audit, or limited/reasonable assurance over greenhouse gas (GHG) emissions inventories (Scope 1, 2, or 3) and climate data under attestation standards (ISO 14064-3, ISAE 3000, SSAE).
- **Expansion Mode:** `sentence`
- **Anchor Lexicon:** `third-party assurance, limited assurance, reasonable assurance, independent verification, GHG emissions, Scope 1, Scope 2, ISO 14064, ISAE 3000`
- **Rationale:** Captures explicit third-party GHG emissions verification and assurance disclosures while requiring an explicit emissions/climate data anchor. Actively vetoes generic corporate-responsibility limited-assurance risk-factor disclaimers (FP #8), financial statement audit boilerplate, and IT/cybersecurity certifications (FP #2).
- **Pattern Linter Status:** ✅ **Linter:** Valid syntax, no unbounded wildcards

```regex
(?:\b(?:independent|third\s*-?\s*party|external)\W+(?:\w+\W+){0,12}(?:verif\w*|assur\w*|audit\w*|attest\w*|review\w*|certif\w*)\W+(?:\w+\W+){0,20}(?:greenhouse\s+gas|ghg|carbon|scope\s+[123]|emissions?\s+(?:data|inventory|inventories|disclosures?|metrics?|reporting)|climate\s+(?:data|metrics?|disclosures?))\b|\b(?:greenhouse\s+gas|ghg|carbon|scope\s+[123]|emissions?\s+(?:data|inventory|inventories|disclosures?|metrics?))\W+(?:\w+\W+){0,20}(?:(?:limited|reasonable|independent|third\s*-?\s*party|external)\s+(?:assurance|verification|attestation|audit)|verified\s+by\s+(?:an?\s+)?(?:independent|third\s*-?\s*party|external)|iso\s+14064(?:\s*-?\s*3)?|isae\s+3000|ssae\s+(?:18|21))\b)
```

**Negative Patterns (Vetoes):**
- `\b(?:not\s+reasonable\s+assurance|may\s+not\s+be\s+subject\s+to\s+(?:either\s+)?third\s*-?\s*party)\b`
- `\b(?:failure\s+to\s+achieve\s+(?:such|these)\s+goals|reputational\s+(?:or\s+financial\s+)?harm)\b`
- `\b(?:internal\s+control\s+over\s+financial\s+reporting|icfr|pcaob|generally\s+accepted\s+accounting\s+principles)\b`
- `\b(?:cybersecurity|soc\s+2|iso\s+27001)\b`

---

### `GV_07_internal_climate_audit_controls_and_ems`
- **Description:** Captures internal audit and disclosure controls over climate/GHG data as well as formal Environmental or Energy Management Systems (ISO 14001, ISO 50001) and EHS/energy policies specifying operational controls and management review.
- **Expansion Mode:** `paragraph`
- **Anchor Lexicon:** `internal audit, internal controls, Environmental Management System, Energy Management System, ISO 14001, ISO 50001, energy policy, operational control, management review`
- **Rationale:** Motivated by Positive Seed #22 (Micron Technology global environmental, health, safety, and energy policy with operational controls, compliance obligations, and management review) and internal climate audit control specifications. Actively vetoes cybersecurity controls (FP #2), routine Item 9/9A financial reporting controls (FP #1, #3, #6), banking consent-order control environments (FP #15), and regulatory/reputational risk factors (FP #12, #13).
- **Pattern Linter Status:** ✅ **Linter:** Valid syntax, no unbounded wildcards

```regex
(?:\b(?:internal\s+(?:audit\w*|controls?)|disclosure\s+controls?\s+and\s+procedures?|data\s+governance|control\s+(?:framework|environment|procedures?))\W+(?:\w+\W+){0,20}(?:climate(?:\s*-?\s*related)?|greenhouse\s+gas|ghg|carbon|emissions?\s+(?:data|reporting|inventory)|sustainability\s+(?:data|reporting|disclosures?)|esg\s+(?:data|reporting|disclosures?))\b|\b(?:(?:environmental|energy)\s+management\s+system|iso\s+(?:14001|50001)|(?:(?:environmental(?:\s*,\s*health(?:\s*,\s*safety)?\s*,?)?\s+and\s+)?energy|climate(?:\s+and\s+energy)?)\s+policy)\W+(?:\w+\W+){0,25}(?:certif\w*|audit\w*|operational\s+control\w*|management\s+review|compliance\s+obligations?|governance|controls?|aspect\s+and\s+hazard|framework)\b)
```

**Negative Patterns (Vetoes):**
- `\b(?:cybersecurity|information\s+security|incident\s+response\s+plan|security\s+controls)\b`
- `\b(?:consent\s+orders?|sarbanes\s*-?\s*oxley|internal\s+control\s+over\s+financial\s+reporting|icfr)\b`
- `\b(?:reputational\s+(?:or\s+financial\s+)?harm|negative\s+public\s+sentiment|regulatory\s+fines?\s+and\s+penalties)\b`
- `\b(?:unresolved\s+staff\s+comments|disagreements\s+with\s+accountants)\b`

---

## Regulatory Risk (7 Rules)

### `RR_01_mandatory_climate_disclosure_statutes`
- **Description:** Extracts disclosures addressing named mandatory climate and sustainability reporting statutes or regulatory frameworks (SEC climate disclosure rules, California SB 253/SB 261/AB 1305, EU CSRD/ESRS/CSDDD, ISSB/IFRS S1/S2) paired with compliance obligations, assurance mandates, reporting burdens, costs, or enforcement risks.
- **Expansion Mode:** `paragraph`
- **Anchor Lexicon:** `SEC climate disclosure rules, SB 253, SB 261, AB 1305, Climate Corporate Data Accountability Act, Climate-Related Financial Risk Act, Corporate Sustainability Reporting Directive, CSRD, CSDDD, ESRS, ISSB, IFRS S1, IFRS S2`
- **Rationale:** Targets mandatory climate disclosure statutes specified in the taxonomy while requiring co-occurrence with compliance, reporting, assurance, cost, or penalty predicates. Actively avoids bare declarative applicability sentences (Stage 2 FP #9 Uber CSRD), unnamed California law litigation summaries (FP #12 Goldman Sachs), corporate tax legislation (FP #3 BMS), healthcare rules (FP #10 Pfizer), and cross-references (FP #15 Chevron).
- **Pattern Linter Status:** ✅ **Linter:** Valid syntax, no unbounded wildcards

```regex
(?:\b(?:(?:SEC|Securities\s+and\s+Exchange\s+Commission)(?:\W+\w+){0,6}\bclimate(?:-related)?\s+(?:disclosure|reporting)\s+rules?|SB\s*253|SB\s*261|AB\s*1305|Senate\s+Bills?\s+(?:No\.\s*)?(?:253|261)|Climate\s+Corporate\s+Data\s+Accountability\s+Act|Climate-Related\s+Financial\s+Risk\s+Act|Corporate\s+Sustainability\s+Reporting\s+Directive|CSRD|CSDDD|European\s+Sustainability\s+Reporting\s+Standards|ESRS|ISSB|International\s+Sustainability\s+Standards\s+Board|IFRS\s+S[12])\b(?:\W+\w+){0,20}\b(?:compliance|reporting\s+(?:requirements?|obligations?|standards?|burdens?|processes?)|disclosure\s+(?:requirements?|obligations?|rules?|mandates?|frameworks?)|assurance|attestation|audit\w*|Scope\s+[123]|penalt\w+|fines?|liabilit\w+|costs?|expenses?|burdens?|adversely|materially)\b|\b(?:compliance\s+(?:costs?|burdens?|obligations?|risks?)|reporting\s+(?:requirements?|obligations?|burdens?|processes?)|disclosure\s+(?:requirements?|obligations?|rules?|mandates?|frameworks?))\b(?:\W+\w+){0,20}\b(?:SB\s*253|SB\s*261|AB\s*1305|Climate\s+Corporate\s+Data\s+Accountability\s+Act|Climate-Related\s+Financial\s+Risk\s+Act|Corporate\s+Sustainability\s+Reporting\s+Directive|CSRD|CSDDD|ESRS|ISSB|IFRS\s+S[12])\b)
```

**Negative Patterns (Vetoes):**
- `\b(?:Pillar\s+Two|OECD/G20|provision\s+for\s+income\s+taxes?|income\s+tax\s+returns?)\b`
- `\b(?:Medicare|Medicaid|FDA|pharmaceutical\s+product\s+pricing)\b`
- `\b(?:PFAS|CERCLA|Superfund|RCRA|RoHS|OSHA|hazardous\s+waste)\b`
- `\b(?:Refer\s+to\s+Item\s+1A|Item\s+1A\.?\s+Risk\s+Factors)\b`

---

### `RR_02_epa_agency_ghg_standards`
- **Description:** Captures enacted, finalized, adopted, or active greenhouse gas emissions rules, standards, and production-restricting government climate policies issued by the EPA, Clean Air Act, FAA, ICAO, CARB, or the Paris Agreement.
- **Expansion Mode:** `paragraph`
- **Anchor Lexicon:** `EPA, Environmental Protection Agency, Clean Air Act, FAA, ICAO, CARB, California Air Resources Board, Paris Agreement, Paris climate accord, GHG emissions standards, greenhouse gas rules`
- **Rationale:** Motivated by Positive Seeds #11 (Berkshire Hathaway EPA finalized power-sector GHG rules), #18 (Exxon Mobil government policies reducing GHG emissions and restricting oil and gas production), and #21 (FedEx EPA/FAA/ICAO aircraft GHG standards and Paris climate accord). Requiring concrete agency rulemaking verbs or operational restrictions avoids hypothetical GHG limit boilerplate (FP #6 NextEra), generic headings (FP #2 Berkshire), and speculative unpassed-bill/hypothetical EPA discussions (FP #8 UPS), while vetoing non-GHG EPA water/waste/contamination statutes (FP #10 Pfizer).
- **Pattern Linter Status:** ✅ **Linter:** Valid syntax, no unbounded wildcards

```regex
(?:\b(?:EPA|Environmental\s+Protection\s+Agency|Clean\s+Air\s+Act|FAA|ICAO|CARB|California\s+Air\s+Resources\s+Board)\b(?:\W+\w+){0,15}\b(?:finalized|adopted|promulgated|established|issued|implemented|enforced|enacted|proposed\s+rule\w*|rulemaking|standards?)\b(?:\W+\w+){0,18}\b(?:GHG|greenhouse\s+gas(?:es)?|carbon\s+dioxide|CO2|methane|emissions?\s+standards?|tailpipe|power\s+(?:sector|plant)|aircraft(?:\s+and\s+aircraft\s+engine)?\s+(?:GHG|emissions?))\b|\b(?:government(?:al)?\s+policies|regulatory\s+actions?|Paris\s+(?:climate\s+)?(?:Accord|Agreement))\b(?:\W+\w+){0,14}\b(?:reduce\s+(?:greenhouse\s+gas|GHG)\s+emissions?|GHG\s+emissions?|greenhouse\s+gas\s+emissions?)\b(?:\W+\w+){0,18}\b(?:restrict\w*|limit\w*|curtail\w*|compliance\s+costs?|production\s+costs?|reporting\s+costs?|cutoff|withdrew|withdrawal)\b)
```

**Negative Patterns (Vetoes):**
- `\b(?:PFAS|CERCLA|Superfund|Clean\s+Water\s+Act|RCRA|hazardous\s+waste|wastewater|stormwater|environmental\s+contamination)\b`
- `\b(?:considered\s+but,?\s+to\s+date,?\s+not\s+passed|could\s+determine\s+to\s+regulate)\b`
- `\b(?:Medicare|Medicaid|FDA|pharmaceutical|drug\s+pricing)\b`
- `\b(?:Refer\s+to\s+Item\s+1A|Item\s+1A\.?\s+Risk\s+Factors)\b`

---

### `RR_03_carbon_pricing_ets_lcfs`
- **Description:** Identifies regulatory exposure to carbon pricing instruments, carbon taxes, border carbon adjustments (CBAM), emissions trading systems (EU ETS, UK ETS, RGGI, cap-and-trade), methane waste emissions charges, and low-carbon fuel standards (LCFS).
- **Expansion Mode:** `paragraph`
- **Anchor Lexicon:** `carbon tax, carbon pricing, carbon border adjustment, CBAM, EU ETS, UK ETS, emissions trading system, cap-and-trade, RGGI, low-carbon fuel standard, LCFS, methane fee`
- **Rationale:** Covers mandatory market-based carbon pricing and fuel-carbon compliance regimes specified in the Regulatory Risk taxonomy (carbon taxes, EU ETS, cap-and-trade, CBAM, LCFS). Explicitly vetoes general corporate income tax legislation (FP #3 BMS), voluntary carbon offset markets, aviation offsetting/SAF discussions (FP #8 UPS), and non-climate hazardous waste statutes.
- **Pattern Linter Status:** ✅ **Linter:** Valid syntax, no unbounded wildcards

```regex
(?:\b(?:carbon\s+(?:tax(?:es|ation)?|pric(?:e|es|ing)|lev(?:y|ies)|fee(?:s)?|tariff(?:s)?|border\s+adjustment(?:\s+mechanism)?|credit\s+obligations?)|CBAM|(?:EU|European\s+Union|UK|Korea|China)\s+ETS|emissions?[\s-]+trading\s+(?:system|scheme|program|regime)|cap[\s-]+and[\s-]+trade|RGGI|Regional\s+Greenhouse\s+Gas\s+Initiative|low[\s-]+carbon\s+fuel\s+standard(?:s)?|LCFS|methane\s+(?:fee|tax|waste\s+emissions?\s+charge))\b(?:\W+\w+){0,22}\b(?:comply\w*|compliance|obligations?|requirements?|allowances?|credits?|costs?|expenses?|fees?|taxes?|penalt\w+|fines?|prices?|pricing|regulat\w+|mandat\w+|enacted|implemented|adversely|materially|impact\w*|subject\s+to)\b|\b(?:comply\w*|compliance|obligations?|costs?|expenses?|allowances?|penalt\w+|subject\s+to|mandat\w+)\b(?:\W+\w+){0,15}\b(?:carbon\s+(?:tax(?:es|ation)?|pric(?:e|es|ing)|border\s+adjustment)|CBAM|(?:EU|UK)\s+ETS|emissions?[\s-]+trading\s+(?:system|scheme|program)|cap[\s-]+and[\s-]+trade|RGGI|low[\s-]+carbon\s+fuel\s+standard(?:s)?|LCFS)\b)
```

**Negative Patterns (Vetoes):**
- `\b(?:Pillar\s+Two|OECD/G20|provision\s+for\s+income\s+taxes?|income\s+tax\s+returns?|earnings\s+repatriations?)\b`
- `\b(?:voluntary\s+carbon\s+(?:market|offsets?|credits?)|net[\s-]+zero\s+(?:pledge|goal|ambition))\b`
- `\b(?:CORSIA|ReFuelEU\s+Aviation)\b`
- `\b(?:PFAS|CERCLA|Superfund|hazardous\s+waste|OSHA|RoHS)\b`

---

### `RR_04_fuel_economy_zev_energy_mandates`
- **Description:** Extracts regulatory risk disclosures involving stringent fuel economy (CAFE) standards, zero-emission or alternative-fuel vehicle (ZEV) mandates, renewable portfolio or clean energy standards, alternative energy policies, and building electrification codes.
- **Expansion Mode:** `paragraph`
- **Anchor Lexicon:** `fuel economy standards, CAFE standards, zero-emission vehicles, alternative fuel vehicles, ZEV mandates, renewable portfolio standards, clean energy standards, alternative energy policy, energy efficiency mandates, building electrification`
- **Rationale:** Motivated by Positive Seeds #16 (Costco stringent fuel economy standards and public policies for zero-emission and alternative fuel vehicles) and #23 (Altria alternative energy policy and climate regulatory requirements). Actively vetoes demand-side technology transition statements (FP #14 GE Aerospace), consumer taste risks (FP #7 Starbucks), extended producer responsibility laws (FP #5 Costco), and aviation SAF mandates (FP #8 UPS).
- **Pattern Linter Status:** ✅ **Linter:** Valid syntax, no unbounded wildcards

```regex
\b(?:fuel\s+economy\s+standards?|CAFE\s+standards?|zero[\s-]+emission\s+(?:and\s+alternative\s+fuel\s+)?vehicles?|ZEV\s+(?:mandates?|standards?|regulations?|requirements?)|renewable\s+portfolio\s+standards?|clean\s+energy\s+standards?|alternative\s+energy\s+polic(?:y|ies)|energy\s+efficiency\s+(?:mandates?|standards?|regulations?)|building\s+(?:emissions?|electrification)\s+(?:mandates?|standards?|codes?|laws?))\b(?:\W+\w+){0,24}\b(?:regulations?|laws?|policies|mandat\w+|standards?|obligations?|requirements?|compliance|operations?|profitability|capital\s+expenditures?|costs?|expenses?|adversely|materially|impact\w*|affect\w*)\b
```

**Negative Patterns (Vetoes):**
- `\b(?:consumer\s+preferences?|market\s+demand|demand\s+for\s+our\s+older\s+offerings|low[\s-]+emissions\s+technologies)\b`
- `\b(?:extended\s+producer\s+responsibility|PFAS|CERCLA|RoHS|OSHA|hazardous\s+waste)\b`
- `\b(?:ReFuelEU\s+Aviation|CORSIA|sustainable\s+aviation\s+fuel)\b`
- `\b(?:Refer\s+to\s+Item\s+1A|Item\s+1A\.?\s+Risk\s+Factors)\b`

---

### `RR_05_climate_esg_litigation_enforcement`
- **Description:** Targets climate change, greenwashing, and ESG/sustainability-related tort or statutory litigation, class/mass actions, administrative proceedings, government inquiries, regulatory fines/penalties, and anti-ESG or retaliatory legislation.
- **Expansion Mode:** `paragraph`
- **Anchor Lexicon:** `anti-ESG legislation, climate change litigation, greenwashing litigation, administrative proceedings, regulatory proceedings, regulatory fines and penalties, retaliatory legislative, class or mass actions`
- **Rationale:** Motivated by Positive Seeds #1 (PepsiCo anti-ESG legislation, retaliatory legislative treatment, and climate/sustainability litigation and regulatory inquiries), #22 (Walmart administrative proceedings and class/mass actions on social and environmental issues), and #25 (Medtronic regulatory fines and penalties for sustainability concerns). Explicitly vetoes third-party court challenges to climate statutes (FP #12 Goldman Sachs), non-climate IP/antitrust/tax/contamination litigation (FP #10 Pfizer), and non-climate EHS liabilities.
- **Pattern Linter Status:** ✅ **Linter:** Valid syntax, no unbounded wildcards

```regex
(?:\b(?:anti[\s-]+ESG\s+(?:legislation|laws?|bills?|regulations?|policies|rules?)|climate(?:[\s-]+change)?\s+(?:litigation|lawsuits?|tort\s+claims?|legal\s+proceedings?|enforcement\s+actions?)|greenwashing\s+(?:litigation|lawsuits?|claims?|enforcement|investigations?|proceedings?))\b|\b(?:climate\s+change|greenhouse\s+gas(?:es)?|GHG|ESG|environmental,?\s+social,?\s+and\s+governance|sustainability\s+(?:matters?|practices?|concerns?|goals?|targets?|disclosures?|laws?|regulations?)|social\s+and\s+environmental\s+issues?)\b(?:\W+\w+){0,25}\b(?:litigation|lawsuits?|class\s+(?:or\s+mass\s+)?actions?|administrative\s+proceedings?|regulatory\s+(?:proceedings?|actions?|fines?|penalties|inquiries|investigations?|scrutiny|enforcement)|civil\s+or\s+criminal\s+sanctions?|retaliatory\s+legislative)\b)
```

**Negative Patterns (Vetoes):**
- `\blitigation\s+challenging\s+(?:such|the|these)\s+(?:laws?|rules?|regulations?)\b`
- `\b(?:patent|antitrust|intellectual\s+property|product\s+liability|securities\s+fraud|shareholder\s+derivative|tax[\s-]+related\s+litigation)\b`
- `\b(?:PFAS|CERCLA|Superfund|asbestos|hazardous\s+waste|environmental\s+contamination)\b`
- `\b(?:Medicare|Medicaid|FDA|pharmaceutical|data\s+privacy|GDPR|cybersecurity)\b`

---

### `RR_06_esg_sustainability_reporting_mandates`
- **Description:** Extracts disclosures on evolving, prescriptive, or conflicting ESG, sustainability, and non-financial reporting laws, regulated disclosure requirements, and regulatory frameworks that increase compliance burdens, require disclosure revisions, or create enforcement exposure.
- **Expansion Mode:** `paragraph`
- **Anchor Lexicon:** `ESG disclosure, environmental social and governance metrics, sustainability disclosures, non-financial reporting, regulated disclosure requirements, prescriptive reporting, conflicting sustainability laws, disclosure and regulatory frameworks`
- **Rationale:** Motivated by Positive Seeds #3 (Netflix ESG disclosure and regulatory frameworks), #15 (Emerson Electric prescriptive reporting of ESG metrics), #17 (Procter & Gamble sustainability-related matters and non-financial reporting), #19 (Oracle regulated disclosure requirements and ESG disclosure revisions), #20 (Applied Materials sustainability disclosures under applicable laws and regulations), #23 (Altria additional disclosure obligations on climate change and sustainability), and #25 (Medtronic conflicting sustainability laws increasing compliance burdens). Precisely excludes generic non-climate regulatory uncertainty (FP #11 AMD, FP #13 Lam Research), bare CSRD adoption statements (FP #9 Uber), and aviation/generic GHG passages (FP #1, #2, #4, #6, #8, #12).
- **Pattern Linter Status:** ✅ **Linter:** Valid syntax, no unbounded wildcards

```regex
(?:\b(?:ESG(?:-related)?|environmental,?\s+social,?\s+and\s+governance|sustainability(?:[\s-]+related)?|non[\s-]+financial)\b(?:\W+\w+){0,18}\b(?:disclosure\s+(?:requirements?|obligations?|frameworks?|standards?|rules?|regulations?)|reporting\s+(?:requirements?|obligations?|frameworks?|standards?|processes?|metrics|laws?|regulations?)|regulatory\s+(?:frameworks?|standards?|requirements?|obligations?|scrutiny)|applicable\s+laws\s+and\s+regulations|laws,?\s+regulations\s+and\s+(?:standards?|expectations?))\b|\b(?:regulated\s+disclosure\s+requirements?|prescriptive\s+reporting|mandatory\s+(?:disclosure|reporting)|non[\s-]+financial\s+reporting|additional\s+disclosure\s+obligations?|disclosure\s+and\s+regulatory\s+frameworks?|conflicting\s+sustainability\s+laws)\b(?:\W+\w+){0,18}\b(?:ESG(?:-related)?|environmental,?\s+social,?\s+and\s+governance|sustainability(?:[\s-]+related)?|climate\s+change|compliance\s+burdens?|compliance\s+costs?|revisions?|diligence)\b)
```

**Negative Patterns (Vetoes):**
- `\b(?:Pillar\s+Two|OECD/G20|income\s+taxes?|tax\s+returns?)\b`
- `\b(?:Medicare|Medicaid|FDA|pharmaceutical\s+product\s+pricing)\b`
- `\b(?:extended\s+producer\s+responsibility|PFAS|CERCLA|Superfund|OSHA|RoHS|hazardous\s+waste)\b`
- `\b(?:Refer\s+to\s+Item\s+1A|Item\s+1A\.?\s+Risk\s+Factors)\b`

---

### `RR_07_climate_legislation_operational_compliance_risk`
- **Description:** Captures climate change legislation and environmental/sustainability laws or standards that impose concrete operational restrictions, compliance and manufacturing cost increases, capital expenditure burdens, or regulatory uncertainty.
- **Expansion Mode:** `paragraph`
- **Anchor Lexicon:** `climate change legislation, environmental laws regulations or standards, legal and regulatory requirements related to climate change, operational restrictions, economic and regulatory uncertainty, compliance and manufacturing costs, compliance requirements`
- **Rationale:** Motivated by Positive Seeds #15 (Emerson Electric lack of consistent climate change legislation creating regulatory uncertainty and environmental laws imposing operational restrictions and compliance requirements) and #23 (Altria climate regulatory requirements increasing compliance and manufacturing costs). Requiring concrete operational, manufacturing, or regulatory-uncertainty predicates while vetoing generic monitoring boilerplate (FP #1 RTX), unpassed congressional bills and aviation mandates (FP #8 UPS), EPR levies (FP #5 Costco), non-climate EHS statutes (FP #10 Pfizer), and Item 1A cross-references (FP #15 Chevron) maintains high precision.
- **Pattern Linter Status:** ✅ **Linter:** Valid syntax, no unbounded wildcards

```regex
\b(?:climate\s+change\s+(?:legislation|laws?|regulations?|statutes?)|legal\s+and\s+regulatory\s+requirements?\s+(?:related\s+to|regarding|addressing)\s+(?:climate\s+change|greenhouse\s+gas(?:es)?|GHG|environmental\s+(?:and\s+corporate\s+)?sustainability)|environmental\s+laws,?\s+regulations\s+(?:or|and)\s+standards?)\b(?:\W+\w+){0,24}\b(?:operational\s+restrictions?|manufacturing\s+costs?|compliance\s+(?:requirements?|and\s+manufacturing\s+costs?|burdens?)|economic\s+and\s+regulatory\s+uncertainty|regulatory\s+uncertainty|stricter\s+(?:emissions?\s+)?limits?|capital\s+expenditures?|legal\s+and\s+reputational\s+risk)\b
```

**Negative Patterns (Vetoes):**
- `\b(?:Refer\s+to\s+Item\s+1A|Item\s+1A\.?\s+Risk\s+Factors)\b`
- `\b(?:PFAS|CERCLA|Superfund|Clean\s+Water\s+Act|RCRA|RoHS|OSHA|hazardous\s+waste|wastewater|stormwater|environmental\s+contamination)\b`
- `\b(?:extended\s+producer\s+responsibility|plastic\s+packaging\s+lev(?:y|ies))\b`
- `\b(?:monitor\s+developments\s+in\s+environmental|considered\s+but,?\s+to\s+date,?\s+not\s+passed|CORSIA|ReFuelEU)\b`
- `\b(?:Pillar\s+Two|OECD/G20|Medicare|Medicaid|FDA|pharmaceutical)\b`

---
