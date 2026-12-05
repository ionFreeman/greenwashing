# Stage 3 CoGRES Rulebook Review Document

- **Generated (UTC):** 2026-11-23T00:52:07.792630+00:00
- **Synthesizing Model:** `gemini-4-neon`
- **Thinking Level:** `high`
- **Temperature:** `None`
- **Seed File:** `C:\Users\ion\git\GreenwashingTriples\greenwashing\seed_set\greenwashing-humanannotated-integrated.json`
- **Diagnostics File:** `C:\Users\ion\git\GreenwashingTriples\greenwashing\round3_convergence_run\eval\qwen_round3_iter_2_prompt_upgrade_diagnostics.json`
- **Total Rules Synthesized:** 40
- **Total Compile Errors:** 0 (patterns + negative patterns)
- **Total ReDoS Warnings:** 0 (patterns + negative patterns)
- **Total Polarity Warnings:** 0 (unmatchable gap polarity)
- **Total Dead Rules (0 Sample Positive Hits):** 16

---

## Decarbonization (6 Rules)

### `DC_01_ghg_reduction_targets`
- **Description:** Extracts operational corporate greenhouse gas (GHG) and Scope 1, 2, or 3 absolute or intensity emissions reduction targets, commitments, and mitigation actions across operations or value chains.
- **Expansion Mode:** `sentence`
- **Anchor Lexicon:** `greenhouse gas emissions, GHG emissions, carbon emissions, CO2e, Scope 1, Scope 2, Scope 3, reduce, decrease, abate, emissions intensity`
- **Rationale:** Motivated by Lockheed Martin (#5), Lowe's (#17), and Dell (#18) operational GHG and Scope 1/2/3 reduction disclosures. Requiring explicit reduction or management predicates avoids vague goal references (Southern Company FP #6) and bare intensity figures (Chevron FP #9), while negative patterns veto California/EU mandatory disclosure statutes (Amgen FP #1, Visa FP #8), EPA regulatory rollbacks (GM FP #12), waste/compliance capex (Intel FP #2, Coca-Cola FP #10), and customer gas-market sales narratives (Linde FP #7).
- **Pattern Linter Status:** [OK] Valid syntax, safe polarity, no unbounded wildcards
- **Packet Smoke Test:** Positives: 2/25 retained (triggered=2, vetoed=0) | FPs: 0/15 leaked (triggered=1, vetoed=1)

```regex
\b(?:(?:reduc(?:e|ed|es|ing|tion)|decreas(?:e|ed|es|ing)|cut(?:ting)?|lower(?:ed|ing)?|abate(?:ment)?|mitigat(?:e|ed|ing)|eliminat(?:e|ed|ing)|manag(?:e|ed|ing))\W+(?:\w+\W+){0,10}\b(?:(?:scope\s+[123](?:(?:,\s*|\s+(?:and|or)\s+|\s*,\s*(?:and|or)\s+)(?:scope\s+)?[123]){0,2}\W+(?:\w+\W+){0,3})?(?:greenhouse\s+gas|GHG|carbon(?:\s+dioxide)?|CO2e?)\s+emissions?|scope\s+[123](?:(?:,\s*|\s+(?:and|or)\s+|\s*,\s*(?:and|or)\s+)(?:scope\s+)?[123]){0,2}\s+emissions?|emissions?\s+(?:intensity|footprint|across\W+(?:\w+\W+){0,3}\b(?:operations?|value\s+chain|supply\s+chain)))\b|(?:(?:scope\s+[123](?:(?:,\s*|\s+(?:and|or)\s+|\s*,\s*(?:and|or)\s+)(?:scope\s+)?[123]){0,2}\W+(?:\w+\W+){0,3})?(?:greenhouse\s+gas|GHG|carbon(?:\s+dioxide)?|CO2e?)\s+emissions?|scope\s+[123](?:(?:,\s*|\s+(?:and|or)\s+|\s*,\s*(?:and|or)\s+)(?:scope\s+)?[123]){0,2}\s+emissions?)\W+(?:\w+\W+){0,10}\b(?:(?:reduc(?:e|ed|es|ing|tion)s?|decreas(?:e|ed|es|ing)|cut(?:s|ting)?|lower(?:ed|ing)?|abatement|intensity\s+(?:target|goal|reduction)s?)\b|by\s+\d{1,3}(?:\.\d+)?(?:\s*percent\b|\s*%)))
```

**Negative Patterns (Vetoes):**
- `\b(?:Climate\s+Corporate\s+Data\s+Accountability\s+Act|CSRD|CSDDD|SB\s*253|SB\s*261)\b`
- `\b(?:enacted|adopted|proposed|legislation|statute|directive)\W+(?:\w+\W+){0,12}\b(?:requir(?:e|es|ed|ing)|mandat(?:e|es|ed|ing)|remove|repeal)\W+(?:\w+\W+){0,12}\b(?:disclosure|reporting|greenhouse\s+gas|GHG|regulations?)\b`
- `\bEPA\W+(?:\w+\W+){0,8}\b(?:proposed|finalized|issued|remove|repeal|regulations?|standards?)\b`
- `\b(?:waste\s+(?:management|segregation|recovery|streams?)|circular\s+economy|PFAS|Superfund|CERCLA|comply\s+with\s+applicable\s+environmental\s+laws)\b`
- `\b(?:help\s+customers?\s+lower\s+emissions?|growing\s+market\s+for|wastewater\s+treatment|desalination)\b`

### `DC_02_netzero_decarbonization_roadmap`
- **Description:** Captures corporate net-zero, carbon-neutrality, science-based targets (SBTi), and explicit decarbonization strategies, roadmaps, and operational commitments.
- **Expansion Mode:** `sentence`
- **Anchor Lexicon:** `net-zero, carbon-neutral, climate-neutral, decarbonization, decarbonize, science-based targets, SBTi, roadmap`
- **Rationale:** Motivated by Merck (#23) decarbonization initiatives and Lowe's (#17) net-zero commitments. Negative patterns actively veto Transition Risk reputational or goal-failure disclaimers (Emerson FP #14), mandatory climate disclosure laws (Amgen FP #1, Visa FP #8), and non-GHG waste/circular-economy passages (Intel FP #2).
- **Pattern Linter Status:** [OK] Valid syntax, safe polarity, no unbounded wildcards
- **Packet Smoke Test:** Positives: 1/25 retained (triggered=1, vetoed=0) | FPs: 1/15 leaked (triggered=1, vetoed=0)

```regex
\b(?:(?:net[\s-]+zero|carbon[\s-]+neutral(?:ity)?|climate[\s-]+neutral(?:ity)?)\W+(?:\w+\W+){0,12}\b(?:emissions?|greenhouse\s+gas|GHG|carbon|operations?|value\s+chain|supply\s+chain|target(?:s|ed)?|goal(?:s)?|commitment(?:s)?|roadmap|strategy|pathway|by\s+20\d{2})|(?:achieve|reach|pursu(?:e|ing)|commit(?:ted|ment)?|target(?:s|ing)?|pathway|roadmap|strategy|drive|accelerat(?:e|ing)|advanc(?:e|ing)|support(?:ing)?)\W+(?:\w+\W+){0,10}\b(?:net[\s-]+zero|carbon[\s-]+neutral(?:ity)?|decarboniz(?:e|ed|ing|ation)|science[\s-]+based\s+(?:emissions?\s+)?targets?|SBTi)|decarboniz(?:e|ed|ing|ation)\W+(?:\w+\W+){0,10}\b(?:operations?|fleet|facilities?|supply\s+chain|value\s+chain|emissions?|strategy|roadmap|efforts?|goals?|targets?|initiatives?|projects?))\b
```

**Negative Patterns (Vetoes):**
- `\b(?:fail(?:ure|ed)?\s+to\s+achieve|perceived\s+(?:to\s+have\s+failed|failure)|subject\s+to\s+(?:numerous\s+)?risks\s+and\s+uncertainties|negatively\s+affect\s+our\s+reputation)\b`
- `\b(?:Climate\s+Corporate\s+Data\s+Accountability\s+Act|CSRD|CSDDD|SB\s*253|SB\s*261)\b`
- `\b(?:enacted|adopted|legislation|statute)\W+(?:\w+\W+){0,12}\b(?:requir(?:e|es|ed|ing)|mandat(?:e|es|ed|ing))\W+(?:\w+\W+){0,12}\b(?:disclosure|reporting)\b`
- `\b(?:waste\s+(?:management|recovery|streams?)|circular\s+economy|PFAS|Superfund|CERCLA)\b`

### `DC_03_renewable_energy_procurement`
- **Description:** Identifies corporate procurement, generation, and strategic goals for renewable electricity and clean energy, including solar, wind, hydro, Power Purchase Agreements (PPAs/VPPAs), RECs, Energy Attribute Certificates, and RE100 commitments.
- **Expansion Mode:** `sentence`
- **Anchor Lexicon:** `renewable energy, renewable electricity, clean energy, zero-carbon electricity, solar, wind, hydroelectric, Energy Attribute Certificates, Power Purchase Agreement, VPPA, RE100`
- **Rationale:** Motivated by Costco (#3) clean energy procurement, Palo Alto Networks (#10) Energy Attribute Certificates, FedEx (#16) renewable electricity generation and 2033 goals, and Lowe's (#17) renewable energy investments. Avoids ambiguous acronyms (PPA, REC, EAC) and vetoes customer solar rebate/tax-credit financing disclosures (Tesla FP #4), waste recycling (Intel FP #2), and reputational risk disclaimers (Emerson FP #14).
- **Pattern Linter Status:** [OK] Valid syntax, safe polarity, no unbounded wildcards
- **Packet Smoke Test:** Positives: 4/25 retained (triggered=4, vetoed=0) | FPs: 1/15 leaked (triggered=1, vetoed=0)

```regex
\b(?:(?:procur(?:e|ed|es|ing|ement)|purchas(?:e|ed|es|ing)|sourc(?:e|ed|es|ing)|generat(?:e|ed|es|ing|ion)|increas(?:e|ed|es|ing)|invest(?:ed|ing|ment|ments)?|expand(?:ed|ing)?|enhanc(?:e|ed|ing)|contract(?:ed|ing)?|install(?:ed|ing|ation)?|deploy(?:ed|ing|ment)?|utiliz(?:e|ed|ing)|match(?:ed|ing)?|power(?:ed|ing)?)\W+(?:\w+\W+){0,10}\b(?:renewable\s+(?:energy|electricity|power|sources?)|clean\s+(?:energy|electricity|power)|zero[\s-]+carbon\s+(?:electricity|energy|power)|solar\s+(?:energy|power|arrays?|panels?|installations?|facilities?|projects?)|wind\s+(?:energy|power|farms?|turbines?|projects?)|hydroelectric|geothermal|energy\s+attribute\s+certificates?|renewable\s+energy\s+(?:certificates?|credits?)|(?:virtual\s+)?power\s+purchas(?:e|ing)\s+agreements?|VPPAs?)|(?:renewable\s+(?:energy|electricity|power)|clean\s+(?:energy|electricity|power))\W+(?:\w+\W+){0,10}\b(?:strategy|goals?|targets?|commitments?|procurement|generation|portfolio|projects?|sources?|facilities?|operations?|RE100)|(?:virtual\s+)?power\s+purchas(?:e|ing)\s+agreements?\W+(?:\w+\W+){0,10}\b(?:renewable|solar|wind|clean\s+energy|megawatt|MWh|GWh|electricity|facilities?|operations?)|energy\s+attribute\s+certificates?|RE100\W+(?:\w+\W+){0,8}\b(?:pledge|goal|target|commitment|renewable))\b
```

**Negative Patterns (Vetoes):**
- `\b(?:governmental\s+rebates?|tax\s+credits?|financial\s+incentives?)\W+(?:\w+\W+){0,20}\b(?:solar\s+(?:and\s+energy\s+storage\s+)?product|solar\s+financing\s+funds?|customers?\s+to\s+buy)\b`
- `\b(?:waste\s+(?:management|recovery|streams?)|circular\s+economy|PFAS|Superfund|CERCLA)\b`
- `\b(?:fail(?:ure|ed)?\s+to\s+achieve|perceived\s+(?:to\s+have\s+failed|failure)|negatively\s+affect\s+our\s+reputation)\b`
- `\b(?:Climate\s+Corporate\s+Data\s+Accountability\s+Act|CSRD|CSDDD|SB\s*253)\b`

### `DC_04_energy_efficiency_electrification`
- **Description:** Extracts narrative disclosures of operational energy efficiency investments, facility/equipment energy optimization, and corporate fleet or facility electrification initiatives.
- **Expansion Mode:** `paragraph`
- **Anchor Lexicon:** `energy efficiency, energy-efficient, electrification, fleet electrification, grid resilience, electric vehicles, zero-emission vehicles`
- **Rationale:** Motivated by FedEx (#16) facility electrification and grid resilience and Lowe's (#17) operational energy efficiency investments. Actively excludes non-climate telecom network capex (AT&T FP #5), generic network redesign statements (FedEx FP #15), waste management (Intel FP #2), generic environmental compliance spending (Coca-Cola FP #10), and customer industrial gas sales narratives (Linde FP #7).
- **Pattern Linter Status:** [OK] Valid syntax, safe polarity, no unbounded wildcards
- **Packet Smoke Test:** Positives: 2/25 retained (triggered=2, vetoed=0) | FPs: 1/15 leaked (triggered=1, vetoed=0)

```regex
\b(?:(?:invest(?:ed|ing|ment|ments)?|improv(?:e|ed|es|ing|ement)|enhanc(?:e|ed|es|ing)|increas(?:e|ed|es|ing)|implement(?:ed|ing|ation)?|upgrad(?:e|ed|es|ing)|optimiz(?:e|ed|es|ing)|project(?:s)?|initiatives?|programs?|measures?)\W+(?:\w+\W+){0,8}\b(?:energy\s+efficiency|energy[\s-]+efficient\s+(?:equipment|lighting|HVAC|buildings?|facilities?|data\s+centers?|operations?|systems?)|fleet\s+electrification|facility\s+electrification|electrification\s+of\s+(?:our\s+)?(?:fleet|vehicles?|facilities?|operations?))|(?:energy\s+efficiency|electrification)\W+(?:\w+\W+){0,10}\b(?:across\s+(?:our\s+)?(?:operations?|facilities?|stores?|warehouses?|data\s+centers?|fleet|network)|within\s+(?:our\s+)?operations?|projects?|initiatives?|upgrades?|retrofits?|grid\s+resilience|reduc(?:e|ed|ing)\s+(?:energy|electricity|fuel|emissions?|GHG))|(?:electric\s+vehicles?|zero[\s-]+emission\s+vehicles?|EVs?)\W+(?:\w+\W+){0,10}\b(?:(?:delivery|corporate|commercial|our)\s+fleet|fleet\s+(?:electrification|transition|conversion)))\b
```

**Negative Patterns (Vetoes):**
- `\b(?:spectrum\s+auctions?|5G\s+and\s+fiber\s+networks?)\b`
- `\b(?:waste\s+(?:management|segregation|recovery|streams?)|circular\s+economy|PFAS|Superfund|CERCLA)\b`
- `\b(?:help\s+customers?\s+lower\s+emissions?|growing\s+market\s+for|wastewater\s+treatment|desalination)\b`
- `\b(?:comply\s+with\s+applicable\s+environmental\s+laws|EPA\s+proposed\s+to\s+remove)\b`

### `DC_05_ccs_altfuels_methane_abatement`
- **Description:** Captures corporate decarbonization technologies and abatement projects spanning carbon capture, utilization, and storage (CCS/CCUS), direct air capture, sustainable/low-carbon alternative fuels (SAF, clean hydrogen, RNG), and operational methane leak or flaring abatement.
- **Expansion Mode:** `paragraph`
- **Anchor Lexicon:** `carbon capture, CCS, CCUS, direct air capture, sustainable aviation fuel, renewable natural gas, clean hydrogen, green hydrogen, methane flaring, methane emissions, LDAR`
- **Rationale:** Motivated by Linde (#22) carbon dioxide capture/utilization and clean-energy hydrogen value-chain disclosures as well as the domain specification for CCS/CCUS, sustainable fuels, and methane abatement. Negative patterns veto commercial market-opportunity paragraphs referencing wastewater, desalination, and Renewable Fuel Standards (Linde FP #7), EPA regulatory changes (GM FP #12), and waste/PFAS remediation (Intel FP #2).
- **Pattern Linter Status:** [OK] Valid syntax, safe polarity, no unbounded wildcards
- **Packet Smoke Test:** Positives: 1/25 retained (triggered=1, vetoed=0) | FPs: 0/15 leaked (triggered=1, vetoed=1)

```regex
\b(?:carbon\s+capture(?:\W+(?:(?:utilization|usage)\W+)?(?:and\W+)?(?:storage|sequestration))?|direct\s+air\s+capture|(?:capture\s+and\s+(?:utiliz(?:e|ation)|stor(?:e|age)|sequester|sequestration))\W+(?:\w+\W+){0,8}\b(?:carbon(?:\s+dioxide)?|CO2|emissions?)|(?:CCS|CCUS)\W+(?:\w+\W+){0,10}\b(?:carbon|CO2|emissions?|sequestration|storage|capture|projects?|facilities?|hubs?)|(?:sustainable\s+aviation\s+fuel|renewable\s+natural\s+gas|renewable\s+diesel|(?:green|clean|blue|low[\s-]+carbon)\s+hydrogen)\W+(?:\w+\W+){0,12}\b(?:produc(?:e|ed|ing|tion)|procur(?:e|ed|ing|ement)|blending|use|using|utiliz(?:e|ing)|supply|deploy(?:ment)?|projects?|facilities?|emissions?|decarboniz(?:e|ing|ation)|clean\s+energy)|hydrogen\W+(?:\w+\W+){0,10}\b(?:transition\s+to\s+clean\s+energy|decarboniz(?:e|ing|ation)|low[\s-]+carbon\s+fuel|zero[\s-]+emission)|(?:reduc(?:e|ed|es|ing|tion)|eliminat(?:e|ed|es|ing|ion)|abate(?:ment)?|detect(?:ion|ing)?|repair(?:ing)?|minimizing|curtail(?:ing|ment)?)\W+(?:\w+\W+){0,10}\b(?:methane\s+(?:emissions?|leaks?|flaring|venting|intensity)|routine\s+flaring|fugitive\s+(?:methane|emissions?))|methane\s+(?:emissions?|leaks?|flaring|venting|intensity)\W+(?:\w+\W+){0,10}\b(?:reduc(?:e|ed|ing|tion)|abate(?:ment)?|eliminat(?:e|ed|ing)|target(?:s)?|goal(?:s)?|detection\s+and\s+repair|LDAR))\b
```

**Negative Patterns (Vetoes):**
- `\b(?:wastewater\s+treatment|desalination|growing\s+market\s+for|create\s+(?:a|additional)\s+markets?\s+for)\b`
- `\bRenewable\s+Fuel\s+Standards?\b`
- `\b(?:EPA\W+(?:\w+\W+){0,8}\b(?:proposed|remove|repeal|regulations?|standards?)|Climate\s+Corporate\s+Data\s+Accountability\s+Act)\b`
- `\b(?:waste\s+(?:management|recovery|streams?)|circular\s+economy|PFAS|Superfund|CERCLA)\b`

### `DC_06_scope3_valuechain_lifecycle`
- **Description:** Extracts disclosures on Scope 3 GHG inventory calculation, supplier collaboration for value-chain decarbonization, and product carbon lifecycle assessments (LCAs).
- **Expansion Mode:** `paragraph`
- **Anchor Lexicon:** `Scope 3, lifecycle assessment, carbon emissions lifecycle, value chain, supply chain, supplier decarbonization, GHG data`
- **Rationale:** Motivated by Palo Alto Networks (#10) product carbon emissions lifecycle assessments and Merck (#23) supplier collaboration on Scope 3 GHG calculation and reporting. Excludes generic data-methodology disclaimers (PepsiCo FP #3) and vetoes mandatory Scope 3 disclosure statutes (Amgen FP #1, Visa FP #8), waste recycling (Intel FP #2), and goal-achievement risk disclaimers (Emerson FP #14).
- **Pattern Linter Status:** [OK] Valid syntax, safe polarity, no unbounded wildcards
- **Packet Smoke Test:** Positives: 3/25 retained (triggered=3, vetoed=0) | FPs: 0/15 leaked (triggered=0, vetoed=0)

```regex
\b(?:(?:carbon(?:\s+emissions?)?|GHG|greenhouse\s+gas)\W+(?:\w+\W+){0,5}\blife[\s-]?cycle\s+assessments?|life[\s-]?cycle\s+assessments?\W+(?:\w+\W+){0,8}\b(?:carbon|GHG|greenhouse\s+gas|emissions?)|scope\s+3\W+(?:\w+\W+){0,10}\b(?:GHG|greenhouse\s+gas|emissions?|carbon|data\s+(?:calculation|collection|reporting|accuracy)|supplier(?:s)?|value\s+chain|supply\s+chain|reduc(?:e|ed|ing|tion)|target(?:s)?|goal(?:s)?)|(?:supplier(?:s)?|supply\s+chain|value\s+chain)\W+(?:\w+\W+){0,10}\b(?:decarboniz(?:e|ed|ing|ation)|scope\s+3\s+(?:GHG|emissions?|data)|(?:greenhouse\s+gas|GHG|carbon)\s+emissions?\s+(?:reduc(?:e|ed|ing|tion)|manag(?:e|ing|ement)|inventory|footprint)))\b
```

**Negative Patterns (Vetoes):**
- `\b(?:Climate\s+Corporate\s+Data\s+Accountability\s+Act|CSRD|CSDDD|SB\s*253|SB\s*261)\b`
- `\b(?:enacted|adopted|proposed|legislation|statute|directive)\W+(?:\w+\W+){0,12}\b(?:requir(?:e|es|ed|ing)|mandat(?:e|es|ed|ing))\W+(?:\w+\W+){0,12}\b(?:disclosure|reporting)\W+(?:\w+\W+){0,8}\b(?:greenhouse\s+gas|GHG|scope\s+[123]|emissions?)\b`
- `\b(?:waste\s+(?:management|segregation|recovery|streams?)|circular\s+economy|PFAS|Superfund|CERCLA)\b`
- `\b(?:fail(?:ure|ed)?\s+to\s+achieve|perceived\s+(?:to\s+have\s+failed|failure)|subject\s+to\s+(?:numerous\s+)?risks\s+and\s+uncertainties)\b`

---

## Transition Risk (8 Rules)

### `TR_01_goal_failure_reputation`
- **Description:** Captures corporate risk disclosures warning that a failure, perceived failure, or inability to achieve or demonstrate progress on climate, carbon, net-zero, ESG, or sustainability goals could damage brand reputation, stakeholder support, talent retention, or trigger litigation and scrutiny.
- **Expansion Mode:** `paragraph`
- **Anchor Lexicon:** `failure to meet, perceived failure, unable to achieve, climate goals, carbon neutrality, net-zero, sustainability goals, ESG, reputational harm, talent retention, stakeholder expectations`
- **Rationale:** Motivated by verified positives #2 (CVS), #6 (Coca-Cola), #9 (GE Vernova), #16 (Costco), #20 (FedEx), and #25 (Sandisk) linking failure or perceived failure to meet climate/ESG goals with reputational and stakeholder fallout. Actively vetoes Stage 2 FPs #3 (compliance capex), #9 (PFAS/cyber), #13 (regulatory emissions standard shortfalls), and #15 (AI energy usage raising emissions) while avoiding short risk headings (#4, #7, #8).
- **Pattern Linter Status:** [OK] Valid syntax, safe polarity, no unbounded wildcards
- **Packet Smoke Test:** Positives: 5/25 retained (triggered=5, vetoed=0) | FPs: 0/15 leaked (triggered=0, vetoed=0)

```regex
(?:\b(?:fail(?:ure|s|ing)?(?:\s+or\s+perceived\s+failure)?|unable|inability)\W+(?:\w+\W+){0,8}\b(?:achieve|meet|attain|reach|demonstrate\s+progress\s+on)\W+(?:\w+\W+){0,12}\b(?:climate|carbon|net[\s-]+zero|GHG|greenhouse\s+gas|emissions?|sustainab(?:ility|le)|ESG|environmental|20[3-5]0)\W+(?:\w+\W+){0,8}\b(?:goals?|targets?|commitments?|pledges?|aspirations?)\b|\b(?:climate|carbon|net[\s-]+zero|GHG|greenhouse\s+gas|sustainab(?:ility|le)|ESG|environmental|20[3-5]0)\W+(?:\w+\W+){0,25}\b(?:fail(?:ure|s|ing)?(?:\s+or\s+perceived\s+failure)?|unable|inability)\W+(?:\w+\W+){0,8}\b(?:achieve|meet|attain|reach|demonstrate\s+progress\s+on)\W+(?:\w+\W+){0,8}\b(?:goals?|targets?|commitments?|objectives?|pledges?)\W+(?:\w+\W+){0,30}\b(?:reputat\w*|brand\w*|public\s+perception|stakeholder\w*|scrutiny|litigation|talent|retain\w*|attract\w*|adversely\s+affect|negatively\s+impact|harm|damage)\b|\b(?:fail(?:ure|s|ing)?(?:\s+or\s+perceived\s+failure)?|unable|inability)\W+(?:\w+\W+){0,8}\b(?:achieve|meet|attain|reach|demonstrate\s+progress\s+on)\W+(?:\w+\W+){0,8}\b(?:goals?|targets?|commitments?|pledges?)\W+(?:\w+\W+){0,15}\b(?:evolving\W+(?:\w+\W+){0,4}\bstakeholder\s+expectations|carbon\s+offset|sustainab\w*|ESG|climate|20[3-5]0)\W+(?:\w+\W+){0,28}\b(?:reputat\w*|brand\w*|harm|damage|adversely\s+affect|negatively\s+impact|scrutiny|litigation)\b)
```

**Negative Patterns (Vetoes):**
- `\bAI\s+development\s+and\s+deployment\W+(?:\w+\W+){0,12}\braise\s+energy\s+use\b`
- `\bshortfalls?\s+to\W+(?:\w+\W+){0,4}\bemissions?\s+standards?\b`
- `\b(?:recall\s+or\s+decertification|internal\s+compliance\s+systems?)\b`
- `\b(?:PFAS|anti[\s-]+bribery|anti[\s-]+corruption|data\s+protection\s+and\s+cybersecurity)\b`

### `TR_02_goal_dependency_feasibility_hedging`
- **Description:** Extracts explicit hedging and dependency qualifiers stating that achieving climate, net-zero, carbon, or sustainability targets relies on third parties, suppliers, assumptions, emerging technologies, electric grid clean energy integration, or economically feasible solutions at scale, or carries no assurance of achievement.
- **Expansion Mode:** `paragraph`
- **Anchor Lexicon:** `relies on, depend on, third-party collaboration, suppliers, outside of our control, estimates and assumptions, mitigation innovations, economically feasible, at scale, no assurance, prioritize other`
- **Rationale:** Motivated by verified positives #6 (Coca-Cola third-party dependency), #15 (Cisco net-zero assumptions and grid reliance), #18 (Disney supplier and economically feasible solutions at scale), and #20 (FedEx no assurance and deprioritization of 2040 carbon neutrality). Actively vetoes Stage 2 FPs #3, #5 (sustainable finance narrative), #9, #10 (voluntary goals juxtaposed with regulatory restrictions), #14, and #15.
- **Pattern Linter Status:** [OK] Valid syntax, safe polarity, no unbounded wildcards
- **Packet Smoke Test:** Positives: 3/25 retained (triggered=3, vetoed=0) | FPs: 0/15 leaked (triggered=0, vetoed=0)

```regex
(?:(?:\b(?:goals?|targets?|commitments?|initiatives?|pledges?)\W+(?:\w+\W+){0,10}\b(?:climate|carbon|net[\s-]+zero|GHG|greenhouse\s+gas|sustainab\w*|ESG|environmental|decarboniz\w*|20[3-5]0)|\b(?:climate|carbon|net[\s-]+zero|GHG|greenhouse\s+gas|sustainab\w*|ESG|environmental|decarboniz\w*|20[3-5]0)\W+(?:\w+\W+){0,10}\b(?:goals?|targets?|commitments?|initiatives?|pledges?|neutrality))\W+(?:\w+\W+){0,22}\b(?:(?:rel(?:y|ies|ying)|depend(?:s|ing|ent)?|contingent)\W+(?:\w+\W+){0,12}\b(?:third[\s-]+part(?:y|ies)|external\s+factors?|suppliers?|partners?|customers?|assumptions?|estimates?|emerging\s+technolog\w*|innovations?|economically\s+feasible|at\s+scale|outside\W+(?:\w+\W+){0,3}\bcontrol|availability\s+of|electric\s+grids?)|outside\W+(?:\w+\W+){0,3}\bcontrol|economically\s+feasible\s+solutions?\s+at\s+scale|may\s+not\s+(?:realize|deliver|achieve)|no\s+assurance|cannot\s+(?:assure|guarantee))\b|\b(?:no\s+assurance|cannot\s+(?:assure|guarantee)|prioritize\s+other\W+(?:\w+\W+){0,12}\bover(?:\s+the)?\s+achievement)\W+(?:\w+\W+){0,22}\b(?:(?:climate|carbon|net[\s-]+zero|GHG|greenhouse\s+gas|sustainab\w*|ESG|20[3-5]0)\W+(?:\w+\W+){0,8}\b(?:goals?|targets?|commitments?|neutrality)|(?:goals?|targets?|commitments?)\W+(?:\w+\W+){0,8}\b(?:climate|carbon|net[\s-]+zero|GHG|greenhouse\s+gas|sustainab\w*|ESG|20[3-5]0))\b)
```

**Negative Patterns (Vetoes):**
- `\bAI\s+development\s+and\s+deployment\W+(?:\w+\W+){0,12}\braise\s+energy\s+use\b`
- `\b(?:sustainable\s+finance\s+activity|financing\s+their\s+transition\s+to\s+low[\s-]+carbon)\b`
- `\b(?:environmental\s+laws,?\s+regulations\s+or\s+standards\W+(?:\w+\W+){0,10}\bimpose\s+significant\s+operational\s+restrictions|internal\s+compliance\s+systems?)\b`
- `\b(?:PFAS|catastrophic\s+event\W+(?:\w+\W+){0,10}\bdata\s+centers?)\b`

### `TR_03_esg_backlash_greenwashing_scrutiny`
- **Description:** Identifies reputational, legal, and stakeholder risks stemming from greenwashing allegations, misleading ESG statements, anti-ESG backlash, polarized or divergent stakeholder expectations, and scrutiny of sustainability commitments and disclosures.
- **Expansion Mode:** `paragraph`
- **Anchor Lexicon:** `greenwashing, anti-ESG, misleading ESG statements, divergent stakeholder expectations, conflicting expectations, targeted by those who disagree, over- or under-pursuit, reputational scrutiny, sustainability disclosures`
- **Rationale:** Motivated by verified positives #2 (CVS reputational scrutiny of sustainability commitments), #9 (GE Vernova allegations of inaccurate or misleading ESG statements), #17 (Eli Lilly over- or under-pursuit scrutiny), and #24 (Oracle divergent stakeholder expectations and disagreement on ESG). Actively vetoes Stage 2 FPs #1 (legislative/administrative scrutiny), #7 and #8 (generic evolving expectations headings), and #9 (multi-regime regulatory list).
- **Pattern Linter Status:** [OK] Valid syntax, safe polarity, no unbounded wildcards
- **Packet Smoke Test:** Positives: 3/25 retained (triggered=3, vetoed=0) | FPs: 0/15 leaked (triggered=0, vetoed=0)

```regex
(?:\b(?:greenwashing|anti[\s-]+ESG)\b|\ballegations?\W+(?:\w+\W+){0,8}\b(?:inaccurate|misleading|false|unsubstantiated|overstated)\W+(?:\w+\W+){0,6}\b(?:ESG|climate|sustainab\w*|carbon|net[\s-]+zero|environmental)\W+(?:\w+\W+){0,5}\b(?:statements?|disclosures?|claims?|targets?|commitments?|reporting)\b|\b(?:divergent|conflicting|competing|opposing|polarized|contrary|backlash|targeted\W+(?:\w+\W+){0,5}\bdisagree|over[\s-]+or\s+under[\s-]+pursuit)\W+(?:\w+\W+){0,15}\b(?:ESG|climate|sustainab\w*|stakeholder\s+expectations)\W+(?:\w+\W+){0,18}\b(?:ESG|climate|sustainab\w*|reputat\w*|trust|litigation|scrutiny|boycott\w*|divest\w*|adversely|harm|strain|challenges?)\b|\b(?:reputational\W+(?:\w+\W+){0,4}\bscrutiny|scrutiny\W+(?:\w+\W+){0,6}\breputational)\W+(?:\w+\W+){0,15}\b(?:ESG|sustainab\w*|climate|carbon|net[\s-]+zero)\W+(?:\w+\W+){0,6}\b(?:commitments?|disclosures?|statements?|practices?|reporting|initiatives?)\b)
```

**Negative Patterns (Vetoes):**
- `\blegislative,?\s+regulatory\s+or\s+administrative\s+developments\b`
- `\bevolving\s+expectations\s+regarding\s+environmental\s+and\s+social\s+matters\b`
- `\bregarding\s+corporate\s+responsibility\s+matters\b`
- `\b(?:PFAS|anti[\s-]+bribery|anti[\s-]+corruption|data\s+protection\s+and\s+cybersecurity)\b`

### `TR_04_capital_access_investor_esg_ratings`
- **Description:** Captures capital-access, valuation, and financing transition risks driven by ESG ratings and scores, proxy advisory services, institutional or activist investor scrutiny, fossil divestment, or climate-driven impacts on stock price and cost of capital.
- **Expansion Mode:** `paragraph`
- **Anchor Lexicon:** `ESG ratings, ESG scores, proxy advisory, investor advocacy, institutional investors, investor sentiment, cost of capital, access to capital, stock price, divestment, investment decisions`
- **Rationale:** Motivated by verified positives #2 (CVS sustainability factors in investment decisions), #6 (Coca-Cola investor advocacy and institutional investors), #9 (GE Vernova investor sentiment, stock price, and cost of capital), #12 (BMS proxy advisory), and #25 (Sandisk investment community scrutiny). Actively vetoes Stage 2 FPs #5 (Citigroup sustainable finance offering), #6, #8, #12 (goodwill impairment), and green debt issuance proceeds.
- **Pattern Linter Status:** [OK] Valid syntax, safe polarity, no unbounded wildcards
- **Packet Smoke Test:** Positives: 2/25 retained (triggered=2, vetoed=0) | FPs: 0/15 leaked (triggered=0, vetoed=0)

```regex
(?:\b(?:ESG|climate[\s-]+related|climate\s+change|sustainab(?:ility|le)|carbon|net[\s-]+zero|fossil\s+fuel|greenhouse\s+gas|GHG|TCFD)\W+(?:\w+\W+){0,20}\b(?:proxy\s+advisory|investor\s+(?:sentiment|advocacy|scrutiny|decisions?)|institutional\s+investors?|investment\s+decisions?|lending\s+decisions?|cost\s+of\s+capital|access\s+to\s+capital|stock\s+price|share\s+price|divest(?:ment|ing|ed)?|activist\s+(?:investors?|shareholders?)|investment\s+community)\b|\b(?:ESG|climate|sustainab(?:ility|le))\W+(?:\w+\W+){0,3}\b(?:ratings?|scores?|rankings?)\W+(?:\w+\W+){0,18}\b(?:scrutiny|unfavorab\w*|low(?:er)?|downgrad\w*|adversely|negatively|affect|impact|influence|investment\s+decisions?|access\s+to\s+capital|cost\s+of\s+capital|stock\s+price|divest\w*|reputat\w*|inconsistent|methodolog\w*)\b|\b(?:proxy\s+advisory|investor\s+advocacy|institutional\s+investors?|activist\s+(?:investors?|shareholders?)|cost\s+of\s+capital|(?:restrict(?:ed|ing)?|limit(?:ed|ing)?)\W+(?:\w+\W+){0,3}\baccess\s+to\s+capital|divest(?:ment|ing)?)\W+(?:\w+\W+){0,20}\b(?:ESG|climate[\s-]+related|climate\s+change|sustainab(?:ility|le)|carbon|net[\s-]+zero|fossil\s+fuel|greenhouse\s+gas|GHG)\b)
```

**Negative Patterns (Vetoes):**
- `\b(?:sustainable\s+finance\s+activity|financing\s+their\s+transition\s+to\s+low[\s-]+carbon)\b`
- `\b(?:green\s+bond\s+(?:issuance|proceeds)|sustainability[\s-]+linked\s+(?:loan|credit\s+facility|bond)\s+proceeds)\b`
- `\b(?:goodwill\s+or\s+equity[\s-]+method\s+investments|intangible\s+assets,?\s+goodwill)\b`
- `\b(?:less\s+carbon[\s-]+dependent\s+economy|regarding\s+corporate\s+responsibility\s+matters)\b`

### `TR_05_carbon_credits_offsets_risk`
- **Description:** Targets financial, supply, price volatility, and reputational or verifiability risks associated with purchasing or relying on voluntary carbon credits, carbon offsets, emission allowances, or renewable energy certificates.
- **Expansion Mode:** `paragraph`
- **Anchor Lexicon:** `voluntary carbon credits, carbon offsets, carbon credits, GHG offsets, emission allowances, renewable energy certificates, verifiable, additionality, reputational harm, offset purchases`
- **Rationale:** Motivated by verified positives #9 (GE Vernova carbon offset purchases and competitive disadvantages) and #20 (FedEx voluntary carbon credit verifiability and reputational harm). Actively vetoes Green Financing tax credit disclosures (Section 45/45Q/ITC) and Stage 2 FPs #5 and #13.
- **Pattern Linter Status:** [OK] Valid syntax, safe polarity, no unbounded wildcards
- **Packet Smoke Test:** Positives: 1/25 retained (triggered=1, vetoed=0) | FPs: 0/15 leaked (triggered=0, vetoed=0)

```regex
(?:\b(?:voluntary\s+)?(?:carbon\s+(?:credits?|offsets?)|GHG\s+offsets?|emission(?:s)?\s+(?:credits?|offsets?|allowances?)|renewable\s+energy\s+(?:credits?|certificates?))\W+(?:\w+\W+){0,25}\b(?:cost(?:s|ly)?|expens(?:e|es|ive)|pric(?:e|es|ing)|availab(?:le|ility)|unavailab(?:le|ility)|scarc(?:e|ity)|limited\s+supply|volatil\w*|reputat\w*|scrutiny|critic\w*|skeptic\w*|greenwash\w*|verifiab\w*|additionality|additional\s+GHG|invalidat\w*|disqualif\w*|insufficient\w*|not\s+sufficiently|risk(?:s)?|competitive\s+disadvantag\w*|harm|adversely)\b|\b(?:cost(?:s)?\s+of|price(?:s)?\s+of|availability\s+of|reliance\s+on|purchas(?:e|es|ing)\s+of|scrutiny\s+(?:of|over)|risk(?:s)?\W+(?:\w+\W+){0,8}\b(?:associated\s+with|that\s+any|relating\s+to))\W+(?:\w+\W+){0,8}\b(?:voluntary\s+)?(?:carbon\s+(?:credits?|offsets?)|GHG\s+offsets?|emission(?:s)?\s+(?:credits?|offsets?|allowances?))\b)
```

**Negative Patterns (Vetoes):**
- `\b(?:Section\s+45[A-Z]?|Internal\s+Revenue\s+Code|tax\s+equity\s+(?:financing|investments?)|investment\s+tax\s+credits?)\b`
- `\b(?:shortfalls?\s+to\W+(?:\w+\W+){0,4}\bemissions?\s+standards?|recall\s+or\s+decertification)\b`
- `\b(?:sustainable\s+finance\s+activity|financing\s+their\s+transition\s+to\s+low[\s-]+carbon)\b`

### `TR_06_stranded_assets_energy_demand_shift`
- **Description:** Extracts market-shift and asset-valuation transition risks including stranded fossil fuel assets, early retirement or write-downs of fossil fuel plants, climate-driven shifts in commodity or renewable fuel demand, sustainability-related preferences, and explicit transition risk exposure.
- **Expansion Mode:** `paragraph`
- **Anchor Lexicon:** `stranded assets, early retirement, fossil fuel plants, write-downs, physical and transition risks, transition risks, sustainability-related preferences, alternative sources of energy, renewable fuels, reduce demand`
- **Rationale:** Motivated by verified positives #1 (Mondelez physical and transition risks), #3 (Union Pacific alternative energy altering traffic patterns and reducing demand), #8 (Southern Company fossil fuel plant retirement dates), #11 (Deere renewable fuel demand), and #13 (Boeing sustainability-related preferences). Actively vetoes Stage 2 FPs #5, #6 (Goldman Sachs boilerplate), #11 (routine energy prices), #12 (goodwill impairment), and #14 (catastrophic physical event).
- **Pattern Linter Status:** [OK] Valid syntax, safe polarity, no unbounded wildcards
- **Packet Smoke Test:** Positives: 4/25 retained (triggered=4, vetoed=0) | FPs: 0/15 leaked (triggered=0, vetoed=0)

```regex
(?:\b(?:stranded\W+(?:\w+\W+){0,4}\b(?:assets?|fossil\w*|reserves?|facilities|plants?)|(?:early|accelerated)\s+retirement\W+(?:\w+\W+){0,8}\b(?:fossil\s+fuel|coal|oil|natural\s+gas|carbon[\s-]+intensive)\W+(?:\w+\W+){0,5}\b(?:plants?|facilities|assets?|units?|generation)|retirement\s+dates?\W+(?:\w+\W+){0,5}\b(?:fossil\s+fuel|coal[\s-]+fired)\W+(?:\w+\W+){0,4}\b(?:plants?|units?|facilities))\b|\b(?:impairment|write[\s-]+downs?|devaluation|obsolescence)\W+(?:\w+\W+){0,12}\b(?:fossil\s+fuel|coal|oil\s+and\s+gas|hydrocarbon|carbon[\s-]+intensive|internal\s+combustion)\W+(?:\w+\W+){0,6}\b(?:assets?|reserves?|plants?|facilities|inventory)\b|\b(?:physical\s+and\s+transition\s+risks?|climate[\s-]+related\s+transition\s+risks?|transition\s+risks?\W+(?:\w+\W+){0,8}\b(?:climate|low[\s-]+carbon|decarboniz\w*|energy\s+transition))\b|\bsustainab(?:ility|le)[\s-]+related\s+(?:preferences?|demands?)\b|\b(?:alternative\s+(?:sources?\s+of\s+)?energy|renewable\s+(?:energy|fuels?)|low[\s-]+carbon\s+(?:products?|alternatives?|fuels?)|fossil\s+fuels?|electric\s+vehicles?)\W+(?:\w+\W+){0,36}\b(?:reduce\s+demand|declin\w*\W+(?:\w+\W+){0,3}\bdemand|shift\w*\W+(?:\w+\W+){0,4}\b(?:(?:customer|consumer|market)\W+)?(?:demand|preferences?)|alter\W+(?:\w+\W+){0,4}\btraffic\s+patterns?|increase\s+demand\s+for\s+renewable\s+fuels?)\b)
```

**Negative Patterns (Vetoes):**
- `\b(?:less\s+carbon[\s-]+dependent\s+economy|changes\s+in\s+public\s+policy,?\s+laws\s+and\s+regulations)\b`
- `\b(?:intangible\s+assets,?\s+goodwill|goodwill\s+or\s+equity[\s-]+method\s+investments)\b`
- `\b(?:catastrophic\s+event\W+(?:\w+\W+){0,10}\bdata\s+centers?|higher\s+energy\s+prices\W+(?:\w+\W+){0,8}\bbottlers)\b`
- `\b(?:sustainable\s+finance\s+activity|financing\s+their\s+transition\s+to\s+low[\s-]+carbon)\b`

### `TR_07_environmental_perception_brand_harm`
- **Description:** Identifies discrete risk disclosures stating that public or customer perceptions of a company's environmental impact, carbon footprint, or response to sustainability issues could cause brand or reputational damage or reduce product demand.
- **Expansion Mode:** `sentence`
- **Anchor Lexicon:** `reputational damage, perceptions, environmental impact, carbon footprint, growing concern for sustainability, brand damage, ability to sell, reduced demand`
- **Rationale:** Motivated by verified positives #6 (Coca-Cola perceived failure to respond to growing concern for sustainability issues harming reputation and ability to sell) and #21 (Amazon reputational damage from perceptions of environmental impact). Actively vetoes Stage 2 FPs #1, #6, #7, and #8.
- **Pattern Linter Status:** [OK] Valid syntax, safe polarity, no unbounded wildcards
- **Packet Smoke Test:** Positives: 1/25 retained (triggered=1, vetoed=0) | FPs: 0/15 leaked (triggered=0, vetoed=0)

```regex
(?:\b(?:reputat\w*\W+(?:\w+\W+){0,3}\b(?:damage|harm|risks?|impact\w*)|damage\W+(?:\w+\W+){0,4}\b(?:brand|reputation)|negatively\s+impact\W+(?:\w+\W+){0,5}\b(?:brand|reputation)|reduced\s+demand\s+for\s+our\s+products)\W+(?:\w+\W+){0,12}\b(?:perceptions?\W+(?:\w+\W+){0,5}\b(?:environmental|climate|carbon|sustainab\w*|ESG)|environmental\s+impact|carbon\s+footprint|climate\s+(?:practices?|impact|change)|sustainab\w*\s+(?:issues?|practices?|performance))\b|\b(?:perceptions?\W+(?:\w+\W+){0,6}\b(?:environmental\s+impact|carbon\s+footprint|climate|sustainab\w*|ESG)|perceived\W+(?:\w+\W+){0,12}\b(?:growing\s+concern\s+for\s+sustainab\w*|environmental\s+impact|climate\s+change|ESG\s+(?:practices?|issues?)))\W+(?:\w+\W+){0,18}\b(?:reputat\w*|brand|ability\s+to\s+sell|demand\s+for\s+our\s+products|customer\s+loyalty|boycott\w*|adversely\s+affect|negatively\s+impact)\b)
```

**Negative Patterns (Vetoes):**
- `\b(?:less\s+carbon[\s-]+dependent\s+economy|changes\s+in\s+public\s+policy,?\s+laws\s+and\s+regulations)\b`
- `\bevolving\s+expectations\s+regarding\s+environmental\s+and\s+social\s+matters\b`
- `\bregarding\s+corporate\s+responsibility\s+matters\b`
- `\blegislative,?\s+regulatory\s+or\s+administrative\s+developments\b`

### `TR_08_low_carbon_tech_product_transition_cost`
- **Description:** Captures strategic technology transition costs, product redesign investments, supply chain scalability challenges, and competitive disadvantages incurred while transitioning to low-carbon or sustainable products and business models.
- **Expansion Mode:** `paragraph`
- **Anchor Lexicon:** `transition costs, technology transition risks, product redesign investments, supply chain scalability, sustainability challenges, delays in product innovation, competitive disadvantages, low-carbon`
- **Rationale:** Motivated by verified positives #9 (GE Vernova product redesign investments and competitive disadvantages) and #14 (Starbucks sustainability efforts, supply chain scalability and sustainability challenges, and product innovation delays). Actively vetoes Stage 2 FPs #2 and #3 (regulatory compliance capex), #5 (sustainable finance), #9 (PFAS product design regulations), #10 (statutory compliance requirements), and #15 (AI energy usage).
- **Pattern Linter Status:** [OK] Valid syntax, safe polarity, no unbounded wildcards
- **Packet Smoke Test:** Positives: 2/25 retained (triggered=2, vetoed=0) | FPs: 0/15 leaked (triggered=0, vetoed=0)

```regex
(?:\b(?:transition\s+costs?|costs?\s+of\s+transitioning|technology\s+transition\s+risks?)\W+(?:\w+\W+){0,12}\b(?:low[\s-]+carbon|net[\s-]+zero|clean\s+energy|decarboniz\w*|climate|sustainab\w*|renewable)\b|\b(?:product\s+redesign\s+investments?|supply\s+chain\s+scalability\s+and\s+sustainability\s+challenges?)\b|\b(?:fail(?:ure)?\s+to\s+(?:develop|commercialize|adopt|transition\s+to)|delays?\s+in\W+(?:\w+\W+){0,4}\b(?:product\s+innovation|developing|ramping|commercializing)|competitive\s+disadvantag\w*)\W+(?:\w+\W+){0,15}\b(?:low[\s-]+carbon|clean\s+energy|zero[\s-]+emission|battery\s+cell|electrification|decarboniz\w*|sustainab\w*\s+(?:efforts?|products?|initiatives?|technologies?)|climate[\s-]+related\s+risks?)\b|\b(?:climate[\s-]+related\s+risks?|sustainab\w*\s+(?:efforts?|initiatives?))\W+(?:\w+\W+){0,25}\b(?:supply\s+chain\s+scalability|delays?\s+in\s+product\s+innovation|product\s+redesign\s+investments?|fail\s+to\s+deliver\s+expected\s+results)\b)
```

**Negative Patterns (Vetoes):**
- `\b(?:new\s+or\s+additional\s+requirements\s+relating\s+to\s+climate|internal\s+compliance\s+systems?)\b`
- `\benvironmental\s+laws,?\s+regulations\s+or\s+standards\W+(?:\w+\W+){0,10}\bcompliance\s+requirements\b`
- `\b(?:PFAS|anti[\s-]+bribery|data\s+protection\s+and\s+cybersecurity)\b`
- `\b(?:sustainable\s+finance\s+activity|financing\s+their\s+transition\s+to\s+low[\s-]+carbon)\b`
- `\bAI\s+development\s+and\s+deployment\W+(?:\w+\W+){0,12}\braise\s+energy\s+use\b`

---

## Physical Risk (7 Rules)

### `PR_01_acute_meteorological_disruption`
- **Description:** Captures disclosures of acute meteorological hazards (such as hurricanes, wildfires, tornadoes, floods, cyclones, blizzards, severe storms, extreme freezes, and heat waves) causing operational disruptions, property damage, facility shutdowns, or financial losses.
- **Expansion Mode:** `paragraph`
- **Anchor Lexicon:** `hurricane, wildfire, tornado, flood, cyclone, typhoon, blizzard, tropical storm, ice storm, winter storm, severe storm, extreme freeze, heat wave`
- **Rationale:** Targets the core acute meteorological physical-risk disclosures specified in the taxonomy while requiring a bounded operational or financial impact predicate to veto hazard enumerations without business impact (Stage 2 FP #7), catch-all force majeure lists (FP #3), TCFD textbook definitions (FP #8), EHS regulations (FP #5, #10), and Item 1A cross-references (FP #4).
- **Pattern Linter Status:** [OK] Valid syntax, safe polarity, no unbounded wildcards
- **Packet Smoke Test:** Positives: 0/25 retained (triggered=0, vetoed=0) | FPs: 0/15 leaked (triggered=0, vetoed=0) | [WARN] DEAD RULE (0 sampled positive hits)

```regex
\b(?:hurricanes?|wildfires?|tornado(?:es)?|flood(?:s|ing)?|cyclones?|typhoons?|blizzards?|tropical\s+storms?|ice\s+storms?|winter\s+storms?|hail\s*storms?|wind\s*storms?|severe\s+(?:convective\s+)?storms?|extreme\s+freezes?|heat\s*waves?)\W+(?:\w+\W+){0,20}\b(?:disrupt(?:s|ed|ing|ion|ions)?|interrupt(?:s|ed|ing|ion|ions)?|damag(?:e|ed|es|ing)|destroy(?:s|ed|ing)?|impair(?:s|ed|ing|ment)?|halt(?:s|ed|ing)?|suspend(?:s|ed|ing)?|curtail(?:s|ed|ing|ment)?|delay(?:s|ed|ing)?|shutdowns?|outages?|financial\s+losses?|property\s+losses?|adversely\s+(?:affect|impact)(?:s|ed|ing)?)\b
```

**Negative Patterns (Vetoes):**
- `\b(?:active\s+shooter|acts?\s+of\s+war|military\s+conflicts?|quarantines?)\b`
- `\bphysical\s+risks?\s+(?:are|refer\s+to)\s+the\s+risks?\b|\bmanifest(?:ing)?\s+as\s+physical\s+or\s+transition\s+risks?\b`
- `\benvironmental,\s+(?:occupational,\s+)?health\s+and\s+safety\b`
- `\bsee\W+(?:\w+\W+){0,5}item\s+1a\b`

### `PR_02_chronic_climate_shifts`
- **Description:** Identifies chronic climatic shifts (including prolonged droughts, water scarcity or stress, rising mean temperatures, prolonged changes in temperature, sea-level rise, and shifting precipitation patterns) that disrupt operations, affect facilities or data centers, or raise operating costs.
- **Expansion Mode:** `paragraph`
- **Anchor Lexicon:** `drought, water scarcity, water stress, rising temperatures, temperature rise, prolonged changes in temperature, sea-level rise, sea level rise, coastal erosion, precipitation patterns`
- **Rationale:** Motivated by Positive Seed Examples #7 (IBM prolonged changes in temperature affecting hardware products and data centers) and #19 (UPS rising temperatures disrupting business), while requiring an operational, asset, or cost predicate so it avoids non-operational hazard lists (FP #7), force majeure lists (FP #3), and definitional boilerplate (FP #8).
- **Pattern Linter Status:** [OK] Valid syntax, safe polarity, no unbounded wildcards
- **Packet Smoke Test:** Positives: 0/25 retained (triggered=0, vetoed=0) | FPs: 0/15 leaked (triggered=1, vetoed=1) | [WARN] DEAD RULE (0 sampled positive hits)

```regex
\b(?:(?:prolonged\s+)?droughts?|water\s+(?:scarcity|shortages?|stress)|(?:rising|higher|increasing|prolonged\s+changes?\s+in)\s+(?:average\s+|mean\s+|global\s+|ambient\s+)?temperatures?|temperature\s+(?:rise|increases?|extremes?)|sea[\s-]+level\s+rise|rising\s+sea\s+levels?|coastal\s+(?:erosion|inundation)|(?:shifting|changing)\s+precipitation\s+patterns?)\W+(?:\w+\W+){0,22}\b(?:disrupt(?:s|ed|ing|ion|ions)?|damag(?:e|ed|es|ing)|impair(?:s|ed|ing)?|interrupt(?:s|ed|ing|ion|ions)?|curtail(?:s|ed|ing|ment)?|adversely\s+(?:affect|impact)(?:s|ed|ing)?|(?:affect|impact)(?:s|ed|ing)\W+(?:\w+\W+){0,5}(?:hardware|products?|data\s+centers?|facilities|operations?|business|supply\s+chains?|properties|assets?)|increas(?:e|ed|es|ing)\W+(?:\w+\W+){0,5}(?:operating\s+costs?|energy\s+costs?|cooling\s+costs?|expenses?))\b
```

**Negative Patterns (Vetoes):**
- `\b(?:active\s+shooter|acts?\s+of\s+war|military\s+conflicts?|quarantines?)\b`
- `\bphysical\s+risks?\s+(?:are|refer\s+to)\s+the\s+risks?\b|\bmanifest(?:ing)?\s+as\s+physical\s+or\s+transition\s+risks?\b`
- `\benvironmental,\s+(?:occupational,\s+)?health\s+and\s+safety\b`
- `\bsee\W+(?:\w+\W+){0,5}item\s+1a\b`

### `PR_03_weather_power_utility_outages`
- **Description:** Detects acute weather events, natural disasters, or climate-related hazards linked to power outages, utility disruptions, electrical grid failures, blackouts, or brownouts affecting infrastructure and service continuity.
- **Expansion Mode:** `paragraph`
- **Anchor Lexicon:** `power disruption, power outage, utility outage, grid failure, blackout, brownout, extreme weather, severe weather, climate change, natural disaster`
- **Rationale:** Motivated by Positive Seed Example #18 (Palo Alto Networks extreme weather events and power disruptions associated with climate change) and excludes non-climate utility failures, software/maintenance outages, and unrelated EHS or force majeure distractors (FP #3, #5, #10).
- **Pattern Linter Status:** [OK] Valid syntax, safe polarity, no unbounded wildcards
- **Packet Smoke Test:** Positives: 1/25 retained (triggered=1, vetoed=0) | FPs: 0/15 leaked (triggered=0, vetoed=0)

```regex
(?:\b(?:(?:extreme|severe|adverse)\s+weather(?:\s+(?:events?|conditions?))?|climate[\s-]+(?:change|related\s+(?:events?|hazards?))|natural\s+disasters?|wildfires?|hurricanes?|storms?|heat\s*waves?|extreme\s+freezes?|winter\s+storms?)\W+(?:\w+\W+){0,15}\b(?:power\s+(?:outages?|disruptions?|failures?|interruptions?)|utility\s+(?:outages?|disruptions?|failures?|interruptions?)|grid\s+(?:outages?|failures?|instability|disruptions?)|blackouts?|brownouts?)\b|\b(?:power\s+(?:outages?|disruptions?|failures?|interruptions?)|utility\s+(?:outages?|disruptions?|failures?|interruptions?)|grid\s+(?:outages?|failures?|instability|disruptions?)|blackouts?|brownouts?)\W+(?:\w+\W+){0,12}\b(?:(?:extreme|severe|adverse)\s+weather(?:\s+(?:events?|conditions?))?|climate[\s-]+(?:change|related\s+(?:events?|hazards?))|natural\s+disasters?|wildfires?|hurricanes?|storms?|heat\s*waves?|extreme\s+freezes?|winter\s+storms?)\b)
```

**Negative Patterns (Vetoes):**
- `\b(?:ransomware|malware|software\s+bugs?|scheduled\s+maintenance|routine\s+maintenance)\b`
- `\b(?:active\s+shooter|acts?\s+of\s+war|military\s+conflicts?|quarantines?)\b`
- `\benvironmental,\s+(?:occupational,\s+)?health\s+and\s+safety\b`
- `\bsee\W+(?:\w+\W+){0,5}item\s+1a\b`

### `PR_04_property_damage_climate_resiliency`
- **Description:** Captures disclosures of physical damage to properties, facilities, or infrastructure from natural disasters or weather extremes, prolonged operational recovery times, remediation costs, and expenditures to enhance climate resiliency.
- **Expansion Mode:** `paragraph`
- **Anchor Lexicon:** `natural disaster, damage, climate resiliency, climate resilience, prolonged interruption, recovery time, remedy, restore operations, property damage, extreme weather`
- **Rationale:** Directly motivated by Positive Seed Examples #2 (Lockheed Martin properties suffering damage from natural disasters and costs to improve climate resiliency) and #22 (Gilead Sciences prolonged interruption, recovery time, and remediation costs from natural disasters), while vetoing generic definitions (FP #8), non-anchored disruption prose (FP #15), and hazardous-waste compliance (FP #5, #10).
- **Pattern Linter Status:** [OK] Valid syntax, safe polarity, no unbounded wildcards
- **Packet Smoke Test:** Positives: 2/25 retained (triggered=2, vetoed=0) | FPs: 0/15 leaked (triggered=0, vetoed=0)

```regex
(?:\b(?:(?:suffer(?:s|ed|ing)?|incur(?:s|red|ring)?|physical|property|facility|asset)\W+(?:\w+\W+){0,4}(?:damag(?:e|es|ed)|losses?|remediation\s+costs?|recovery\s+costs?)|(?:costs?|expenses?)\W+(?:\w+\W+){0,8}(?:remedy|repair|rebuild|restore|resume)\W+(?:\w+\W+){0,6}(?:effects?\s+of|operations?))\W+(?:\w+\W+){0,10}\b(?:natural\s+disasters?|(?:extreme|severe)\s+weather(?:\s+(?:events?|conditions?))?|hurricanes?|wildfires?|flood(?:s|ing)?|tornado(?:es)?|storms?|climate[\s-]+related\s+(?:events?|disasters?))\b|\b(?:natural\s+disasters?|(?:extreme|severe)\s+weather(?:\s+(?:events?|conditions?))?|climate[\s-]+related\s+(?:events?|hazards?))\W+(?:\w+\W+){0,15}\b(?:(?:physical|property|facility|infrastructure|asset)\s+damag(?:e|es)|damag(?:e|ed|ing)\s+to\W+(?:\w+\W+){0,4}(?:properties|facilities|infrastructure|assets?|equipment)|prolonged\s+interruption|significant\s+recovery\s+time|(?:remedy|repair|rebuild|restore)\W+(?:\w+\W+){0,5}(?:operations?|facilities|properties))\b|\b(?:costs?|expenses?|investments?|capital|expenditures?|improve|enhance|strengthen)\W+(?:\w+\W+){0,8}\bclimate\s+resilien(?:ce|cy)\b)
```

**Negative Patterns (Vetoes):**
- `\bphysical\s+risks?\s+(?:are|refer\s+to)\s+the\s+risks?\b|\bmanifest(?:ing)?\s+as\s+physical\s+or\s+transition\s+risks?\b`
- `\b(?:active\s+shooter|acts?\s+of\s+war|military\s+conflicts?|quarantines?)\b`
- `\benvironmental,\s+(?:occupational,\s+)?health\s+and\s+safety\b|\bhazardous\s+(?:materials?|waste)\b`
- `\bsee\W+(?:\w+\W+){0,5}item\s+1a\b`

### `PR_05_climate_insurance_premiums_coverage`
- **Description:** Extracts disclosures of rising property or catastrophe insurance premiums, higher deductibles, insurer withdrawals, or inability to obtain adequate commercial insurance coverage attributed to climate change, severe weather, or natural disasters.
- **Expansion Mode:** `paragraph`
- **Anchor Lexicon:** `insurance premiums, insurance coverage, property insurance, catastrophe insurance, deductibles, insurers, climate change, natural disasters, wildfires, hurricanes, floods`
- **Rationale:** Targets the insurance-cost and insurability dimension of Physical Risk highlighted in the domain specification and Positive Seed Example #2, while requiring explicit weather or climate hazard attribution so it avoids non-anchored insurance insufficiency clauses (FP #15) and non-property insurance discussions.
- **Pattern Linter Status:** [OK] Valid syntax, safe polarity, no unbounded wildcards
- **Packet Smoke Test:** Positives: 0/25 retained (triggered=0, vetoed=0) | FPs: 0/15 leaked (triggered=0, vetoed=0) | [WARN] DEAD RULE (0 sampled positive hits)

```regex
(?:\b(?:climate\s+change|climate[\s-]+related\s+(?:events?|risks?|hazards?)|(?:extreme|severe)\s+weather(?:\s+(?:events?|conditions?))?|natural\s+disasters?|wildfires?|hurricanes?|flood(?:s|ing)?|storms?|catastrophic\s+weather)\W+(?:\w+\W+){0,22}\b(?:(?:higher|increased|increasing|rising)\W+(?:\w+\W+){0,4}(?:insurance\s+(?:premiums?|costs?|rates?)|deductibles?)|(?:unable|inability)\s+to\s+obtain\W+(?:\w+\W+){0,5}insurance|insurance\s+(?:coverage|policies)\W+(?:\w+\W+){0,6}(?:unavailable|inadequate|insufficient|limited|reduced|unaffordable|more\s+expensive)|insurers?\W+(?:\w+\W+){0,6}(?:withdraw|exit|restrict|refuse|declin(?:e|ing)))\b|\b(?:(?:property|casualty|catastrophe|commercial)\s+)?insurance\s+(?:premiums?|costs?|rates?|coverage|policies)\W+(?:\w+\W+){0,12}\b(?:increas(?:e|ed|es|ing)|higher|rising|unavailable|inadequate|insufficient|unaffordable|limited|reduced|restrict(?:ed|ing)?)\W+(?:\w+\W+){0,15}\b(?:climate\s+change|climate[\s-]+related|(?:extreme|severe)\s+weather|natural\s+disasters?|wildfires?|hurricanes?|flood(?:s|ing)?|storms?|physical\s+(?:climate\s+)?risks?)\b)
```

**Negative Patterns (Vetoes):**
- `\b(?:directors?\s+and\s+officers?|d&o|cyber\s+insurance|health\s+insurance|medical\s+insurance|malpractice|life\s+insurance)\b`
- `\bphysical\s+risks?\s+(?:are|refer\s+to)\s+the\s+risks?\b|\bmanifest(?:ing)?\s+as\s+physical\s+or\s+transition\s+risks?\b`
- `\benvironmental,\s+(?:occupational,\s+)?health\s+and\s+safety\b`
- `\bsee\W+(?:\w+\W+){0,5}item\s+1a\b`

### `PR_06_weather_supply_chain_manufacturing`
- **Description:** Identifies physical weather extremes, natural disasters, or climate-change hazards disrupting manufacturing facilities, production sites, agricultural yields, raw material sourcing, or supply chains.
- **Expansion Mode:** `paragraph`
- **Anchor Lexicon:** `manufacturing facilities, production facilities, supply chain, raw materials, agricultural yields, crop failures, natural disasters, extreme weather, severe weather, climate change, drought, flood`
- **Rationale:** Motivated by Positive Seed Example #13 (Qualcomm manufacturing facilities exposed to climate-change impacts and natural disasters) and the supply-chain interruption criterion, while explicitly vetoing generic shipping/tariff logistics risks (FP #12), demand-only statements (FP #1), force majeure boilerplate (FP #3), and tax/regulatory legislation (FP #13).
- **Pattern Linter Status:** [OK] Valid syntax, safe polarity, no unbounded wildcards
- **Packet Smoke Test:** Positives: 1/25 retained (triggered=1, vetoed=0) | FPs: 0/15 leaked (triggered=0, vetoed=0)

```regex
(?:\b(?:manufacturing\s+facilities|production\s+(?:facilities|sites|plants|operations)|supply\s+chains?|raw\s+materials?|agricultural\s+(?:commodities|inputs|yields?|crops?))\W+(?:\w+\W+){0,18}\b(?:natural\s+disasters?|(?:extreme|severe|adverse|inclement)\s+weather(?:\s+(?:events?|conditions?))?|hurricanes?|wildfires?|flood(?:s|ing)?|droughts?|tornado(?:es)?|storms?|freezes?|impacts?\s+related\s+to\s+climate\s+change)\b|\b(?:(?:extreme|severe|adverse|inclement)\s+weather(?:\s+(?:events?|conditions?))?|hurricanes?|wildfires?|flood(?:s|ing)?|droughts?|tornado(?:es)?|freezes?|natural\s+disasters?)\W+(?:\w+\W+){0,18}\b(?:supply\s+chain\s+(?:disruptions?|interruptions?|delays?)|disrupt(?:s|ed|ing|ion|ions)?\W+(?:\w+\W+){0,4}(?:supply\s+chains?|manufacturing|production|sourcing)|manufacturing\s+(?:facilities|operations?|disruptions?)|crop\s+(?:failures?|yields?|losses?)|raw\s+material\s+(?:shortages?|availability|costs?))\b)
```

**Negative Patterns (Vetoes):**
- `\b(?:tariff\s+policy|labor\s+or\s+trade\s+disputes?|shipping\s+companies)\b`
- `\b(?:active\s+shooter|acts?\s+of\s+war|military\s+conflicts?|quarantines?)\b`
- `\bphysical\s+risks?\s+(?:are|refer\s+to)\s+the\s+risks?\b|\bmanifest(?:ing)?\s+as\s+physical\s+or\s+transition\s+risks?\b`
- `\benvironmental,\s+(?:occupational,\s+)?health\s+and\s+safety\b|\bhazardous\s+(?:materials?|waste)\b`
- `\b(?:tax\s+cuts\s+and\s+jobs\s+act|cafe\s+standards?|clean\s+energy\s+credits?)\b`

### `PR_07_climate_event_intensity_business_continuity`
- **Description:** Captures disclosures where intensifying climate-related physical events or natural disasters and adverse weather conditions threaten business continuity, data centers, critical activities, or create material operational uncertainties.
- **Expansion Mode:** `paragraph`
- **Anchor Lexicon:** `climate-related events, increase in intensity, natural disasters, weather conditions, data centers, critical infrastructure, business operations, uncertainties`
- **Rationale:** Motivated by Positive Seed Examples #1 (Adobe intensifying climate-related events harming business and disrupting data centers) and #17 (RTX natural disasters and weather conditions creating business uncertainties), while avoiding generic boilerplate headings (FP #2, #9), environmental permitting/regulation risks (FP #11, #14), and non-impact hazard enumerations (FP #7).
- **Pattern Linter Status:** [OK] Valid syntax, safe polarity, no unbounded wildcards
- **Packet Smoke Test:** Positives: 2/25 retained (triggered=2, vetoed=0) | FPs: 0/15 leaked (triggered=0, vetoed=0)

```regex
(?:\bclimate[\s-]+related\s+(?:events?|hazards?)\W+(?:\w+\W+){0,12}\b(?:harm(?:s|ed|ing)?|disrupt(?:s|ed|ing|ion)?|damag(?:e|ed|ing)|adversely\s+(?:affect|impact)(?:s|ed|ing)?)\W+(?:\w+\W+){0,10}\b(?:increas(?:e|ed|es|ing)\s+in\s+(?:intensity|frequency|severity)|(?:data\s+centers?|critical\s+(?:infrastructure|activities|operations?)|business\s+operations?))\b|\bnatural\s+disasters?\s+and\s+(?:adverse\s+|extreme\s+|severe\s+)?weather\s+conditions?\W+(?:\w+\W+){0,12}\b(?:uncertainties|disrupt(?:s|ed|ing|ion|ions)?|impact(?:s|ed|ing)?\W+(?:\w+\W+){0,4}(?:our\s+)?business(?:es)?|adversely\s+affect(?:s|ed|ing)?)\b)
```

**Negative Patterns (Vetoes):**
- `\b(?:active\s+shooter|acts?\s+of\s+war|military\s+conflicts?|quarantines?)\b`
- `\bphysical\s+risks?\s+(?:are|refer\s+to)\s+the\s+risks?\b|\bmanifest(?:ing)?\s+as\s+physical\s+or\s+transition\s+risks?\b`
- `\benvironmental\s+(?:regulatory\s+approvals?|laws?\s+and\s+regulations?)\b|\benvironmental,\s+(?:occupational,\s+)?health\s+and\s+safety\b`
- `\bsee\W+(?:\w+\W+){0,5}item\s+1a\b`

---

## Green Financing (7 Rules)

### `GF_01_green_sustainability_bonds`
- **Description:** Captures corporate issuance, proceeds allocation, maturity tranches, and outstanding principal disclosures for dedicated green bonds, sustainability bonds, sustainability-linked bonds, climate bonds, transition bonds, and green senior notes.
- **Expansion Mode:** `paragraph`
- **Anchor Lexicon:** `green bond, green notes, green senior notes, sustainability bond, sustainability-linked bond, sustainability-linked notes, climate bond, transition bond, blue bond, eligible green projects, green financing framework`
- **Rationale:** Targets concrete labeled debt capital markets instruments rather than routine senior notes or debt exchanges (excluding generic debt modifications like Seed #13/#25). Actively avoids matching vague unquantified framework commentary such as Stage 2 FP #15 (Goldman Sachs) and vetoes general environmental capital expenditures (FP #3) and reputational risk boilerplate (FP #14).
- **Pattern Linter Status:** [OK] Valid syntax, safe polarity, no unbounded wildcards
- **Packet Smoke Test:** Positives: 0/25 retained (triggered=0, vetoed=0) | FPs: 0/15 leaked (triggered=0, vetoed=0) | [WARN] DEAD RULE (0 sampled positive hits)

```regex
(?:\b(?:green|climate|transition|blue)\s+(?:senior\s+)?(?:unsecured\s+)?(?:bonds?|notes?|debentures?|eurobonds?|medium[- ]term\s+notes?)|\bsustainability(?:[- ]linked)?\s+(?:senior\s+)?(?:bonds?|notes?|debentures?))\W+(?:\w+\W+){0,22}(?:[\$€£]\s*\d+(?:[.,]\d+)*[mbk]?|\b(?:issued|issuance|offering|principal|proceeds|allocated|allocation|eligible\s+green|eligible\s+projects?|green\s+financing\s+framework|sustainability\s+bond\s+framework|maturity|due\s+20\d{2}|aggregate|million|billion|coupon|interest\s+rate|senior\s+notes?)\b)|(?:[\$€£]\s*\d+(?:[.,]\d+)*[mbk]?|\b(?:issued|issuance|offering|net\s+proceeds|gross\s+proceeds|aggregate\s+principal|allocated|allocation|redeemed|outstanding)\b)\W+(?:\w+\W+){0,18}\b(?:(?:green|climate|transition|blue)\s+(?:senior\s+)?(?:unsecured\s+)?(?:bonds?|notes?|debentures?|eurobonds?)|sustainability(?:[- ]linked)?\s+(?:senior\s+)?(?:bonds?|notes?|debentures?))\b
```

**Negative Patterns (Vetoes):**
- `\bon[- ]balance\s+sheet\W+(?:\w+\W+){0,4}\bsustainable\s+finance\s+activity\b`
- `\benvironmental\s+capital\s+expenditures?\b`
- `\b(?:reputational\s+harm|negative\s+public\s+sentiment|greenwashing\s+(?:claims?|allegations?|litigation))\b`
- `\b(?:municipal|treasury|corporate)\s+bond\s+(?:yields?|market\s+fluctuations?|portfolio\s+valuation)\b`

### `GF_02_sustainability_linked_credit_facilities`
- **Description:** Extracts sustainability-linked loans (SLLs), green credit facilities, and revolving credit agreements incorporating GHG emissions or sustainability KPIs, margin ratchets, or commitment fee pricing adjustments.
- **Expansion Mode:** `paragraph`
- **Anchor Lexicon:** `sustainability-linked loan, sustainability-linked credit facility, green credit facility, green revolving credit, green loan, sustainability pricing adjustment, margin adjustment, sustainability KPI, sustainability coordinator`
- **Rationale:** Isolates dedicated green and sustainability-linked bank credit agreements where borrowing margins or commitment fees adjust based on climate/sustainability KPIs, while excluding generic revolving credit facilities and actively vetoing routine corporate financing risk factors such as Stage 2 FP #2 (Duke Energy).
- **Pattern Linter Status:** [OK] Valid syntax, safe polarity, no unbounded wildcards
- **Packet Smoke Test:** Positives: 0/25 retained (triggered=0, vetoed=0) | FPs: 0/15 leaked (triggered=0, vetoed=0) | [WARN] DEAD RULE (0 sampled positive hits)

```regex
(?:\b(?:sustainability[- ]linked|green)\s+(?:revolving\s+)?(?:credit\s+(?:facilit(?:y|ies)|agreements?)|loans?|term\s+loans?|syndicated\s+facilit(?:y|ies)|commercial\s+paper\s+programs?)\b\W+(?:\w+\W+){0,22}(?:[\$€£]\s*\d+(?:[.,]\d+)*[mbk]?|\b(?:borrowings?|commitments?|lenders?|applicable\s+margin|margin\s+adjustments?|pricing\s+adjustments?|ratchets?|kpis?|key\s+performance\s+indicators?|emissions?|ghg|greenhouse\s+gas|targets?|million|billion|entered\s+into|amended|maturity|expires?)\b)|\b(?:revolving\s+credit|credit\s+(?:facilit(?:y|ies)|agreements?)|term\s+loans?|loan\s+agreements?)\b\W+(?:\w+\W+){0,22}\b(?:sustainability[- ]linked|sustainability\s+(?:targets?|metrics?|kpis?|key\s+performance\s+indicators?|pricing\s+adjustments?|margin\s+adjustments?|coordinators?)|(?:ghg|greenhouse\s+gas|carbon|emissions?)\W+(?:\w+\W+){0,8}\b(?:kpis?|key\s+performance\s+indicators?|pricing\s+adjustments?|margin\s+adjustments?|commitment\s+fee\s+adjustments?|ratchets?))\b)
```

**Negative Patterns (Vetoes):**
- `\bability\s+to\s+obtain\s+financing\s+on\s+favorable\s+terms\b`
- `\bcompliance\s+with\s+debt\s+covenants\s+and\s+conditions\b`
- `\benvironmental\s+capital\s+expenditures?\b`
- `\bon[- ]balance\s+sheet\W+(?:\w+\W+){0,4}\bsustainable\s+finance\s+activity\b`

### `GF_03_clean_energy_tax_credits_monetization`
- **Description:** Identifies company-specific recognition, generation, transfer, sale, direct-pay election, or financial statement monetization of clean energy production tax credits (PTCs), investment tax credits (ITCs), and IRC Section 45/48 credits.
- **Expansion Mode:** `sentence`
- **Anchor Lexicon:** `production tax credit, investment tax credit, PTC, ITC, Section 45, Section 45X, Section 45Q, Section 48, Section 48E, clean energy tax credit, advanced manufacturing production credit, tax credit transfer, direct pay`
- **Rationale:** Motivated by company-specific clean-energy production credit accounting disclosures (e.g., Positive Seed #21 General Motors production credits receivable and #23 GE Aerospace renewable energy credits). Strictly requires executed accounting or monetization predicates and actively vetoes standalone statutory IRA/IRC summaries such as Stage 2 FP #6 (Southern Company), FP #11 (GE Vernova), and FP #12 (Tesla), as well as ITC/PTC non-climate homographs.
- **Pattern Linter Status:** [OK] Valid syntax, safe polarity, no unbounded wildcards
- **Packet Smoke Test:** Positives: 0/25 retained (triggered=0, vetoed=0) | FPs: 0/15 leaked (triggered=0, vetoed=0) | [WARN] DEAD RULE (0 sampled positive hits)

```regex
(?:\b(?:production\s+tax\s+credits?|investment\s+tax\s+credits?|clean\s+(?:energy|electricity|fuel|hydrogen)\s+tax\s+credits?|advanced\s+manufacturing\s+production\s+(?:tax\s+)?credits?|renewable\s+(?:energy|electricity)\s+(?:production\s+)?tax\s+credits?|section\s+(?:45[quvxyz]?|48[ce]?)\W+(?:\w+\W+){0,5}\b(?:tax\s+)?credits?|(?:wind|solar|renewable|clean\s+energy|nuclear|storage|ira|transferable)\s+(?:ptcs?|itcs?)|ptcs?\s+and\s+itcs?|itcs?\s+and\s+ptcs?)\b\W+(?:\w+\W+){0,22}(?:[\$€£]\s*\d+(?:[.,]\d+)*[mbk]?|\b(?:recognized|recorded|generated|earned|sold|transferred|monetized|monetization|proceeds|receivables?|carryforwards?|tax\s+benefits?|income\s+tax\s+(?:benefits?|provisions?|expenses?)|effective\s+tax\s+rate|deferred\s+tax|transfer\s+agreements?|direct\s+pay|elective\s+pay)\b)|(?:[\$€£]\s*\d+(?:[.,]\d+)*[mbk]?|\b(?:recognized|recorded|generated|earned|sold|transferred|monetized|monetization|proceeds\s+from|receivables?|carryforwards?|tax\s+benefits?|transfer\s+agreements?|direct\s+pay|elective\s+pay)\b)\W+(?:\w+\W+){0,18}\b(?:production\s+tax\s+credits?|investment\s+tax\s+credits?|clean\s+(?:energy|electricity|fuel|hydrogen)\s+tax\s+credits?|advanced\s+manufacturing\s+production\s+(?:tax\s+)?credits?|renewable\s+(?:energy|electricity)\s+(?:production\s+)?tax\s+credits?|section\s+(?:45[quvxyz]?|48[ce]?)\W+(?:\w+\W+){0,5}\b(?:tax\s+)?credits?|(?:wind|solar|renewable|clean\s+energy|nuclear|storage|ira|transferable)\s+(?:ptcs?|itcs?)|ptcs?\s+and\s+itcs?|itcs?\s+and\s+ptcs?)\b)
```

**Negative Patterns (Vetoes):**
- `\b(?:the\s+)?ira\W+(?:\w+\W+){0,6}\b(?:extends|expands|increases|enacted|signed\s+into\s+law|provides\s+a\s+tax\s+credit)\b`
- `\b(?:provides?\s+a\s+tax\s+credit\s+between|may\s+be\s+claimed\s+by\s+(?:our\s+)?customers|statutory\s+requirements)\b`
- `\b(?:government\s+incentives\s+and\s+policies\s+supporting|concerted\s+support\s+must\s+be\s+part\s+of\s+global\s+policy)\b`
- `\b(?:international\s+trade\s+commission|patent\s+infringement|positive\s+train\s+control)\b`

### `GF_04_tax_equity_renewable_investments`
- **Description:** Captures tax-equity investments, tax-equity financing structures, and HLBV accounting disclosures dedicated to wind, solar, battery storage, renewable energy, or clean power projects.
- **Expansion Mode:** `paragraph`
- **Anchor Lexicon:** `tax equity, tax-equity, HLBV, hypothetical liquidation at book value, renewable energy, wind, solar, photovoltaic, energy storage, production tax credit, investment tax credit`
- **Rationale:** Directly motivated by Positive Seed #23 (GE Aerospace: 'credit for energy produced from renewable sources from tax equity investments') and utility/bank renewable tax-equity partnership disclosures. Co-occurrence of tax-equity with clean-energy/renewable qualifiers excludes standalone affordable-housing tax equity while vetoing generic policy or environmental capex distractors (FP #3, #6, #11).
- **Pattern Linter Status:** [OK] Valid syntax, safe polarity, no unbounded wildcards
- **Packet Smoke Test:** Positives: 0/25 retained (triggered=0, vetoed=0) | FPs: 0/15 leaked (triggered=0, vetoed=0) | [WARN] DEAD RULE (0 sampled positive hits)

```regex
(?:\btax[- ]equity\b\W+(?:\w+\W+){0,18}\b(?:renewable\s+(?:energy|power|projects?|generation|sources?)|wind|solar|photovoltaic|clean\s+(?:energy|power|electricity)|energy\s+storage|battery\s+storage|geothermal|biogas|biomass|hydrogen|carbon\s+capture|ptcs?|itcs?|production\s+tax\s+credits?|investment\s+tax\s+credits?|hlbv|hypothetical\s+liquidation)\b|\b(?:renewable\s+(?:energy|power|projects?|generation|sources?)|energy\s+produced\s+from\s+renewable|wind\s+(?:farms?|projects?|energy|power|generation|facilit(?:y|ies))|solar\s+(?:farms?|projects?|energy|power|generation|facilit(?:y|ies))|photovoltaic|clean\s+(?:energy|power)|energy\s+storage|battery\s+storage|ptcs?|itcs?|production\s+tax\s+credits?|investment\s+tax\s+credits?|hlbv|hypothetical\s+liquidation\s+at\s+book\s+value)\b\W+(?:\w+\W+){0,18}\btax[- ]equity\b)
```

**Negative Patterns (Vetoes):**
- `\b(?:the\s+)?ira\W+(?:\w+\W+){0,6}\b(?:extends|expands|increases|enacted|provides\s+a\s+tax\s+credit)\b`
- `\bgovernment\s+incentives\s+and\s+policies\s+supporting\b`
- `\benvironmental\s+capital\s+expenditures?\b`

### `GF_05_clean_power_vie_project_finance`
- **Description:** Extracts disclosures of clean power variable interest entities (VIEs), differential membership interests, and non-recourse project finance debt dedicated to renewable energy, wind, solar, or energy storage assets.
- **Expansion Mode:** `paragraph`
- **Anchor Lexicon:** `VIE, variable interest entity, differential membership interests, non-recourse project debt, project financing, renewable energy, clean power, wind farm, solar project, battery storage`
- **Rationale:** Motivated by utility clean-power VIE consolidation disclosures (such as NextEra Energy Positive Seed #16) while strictly requiring renewable/clean-power project qualifiers to prevent false matches on non-climate mortgage securitization VIEs (Seed #24) or generic data-center credit backstop VIEs (Seed #5), and vetoing generic utility financing risk factors (FP #2).
- **Pattern Linter Status:** [OK] Valid syntax, safe polarity, no unbounded wildcards
- **Packet Smoke Test:** Positives: 0/25 retained (triggered=0, vetoed=0) | FPs: 0/15 leaked (triggered=0, vetoed=0) | [WARN] DEAD RULE (0 sampled positive hits)

```regex
(?:\b(?:vies?|variable\s+interest\s+entit(?:y|ies)|differential\s+membership\s+interests?|non[- ]recourse\s+project\s+(?:debt|financing|borrowings?)|project\s+financ(?:e|ing)\s+(?:debt|facilit(?:y|ies)|arrangements?|loans?|subsidiaries))\b\W+(?:\w+\W+){0,22}\b(?:renewable\s+(?:energy|power|generation|projects?|assets?|facilit(?:y|ies))|clean\s+(?:energy|power)|wind\s+(?:farms?|projects?|generation|facilit(?:y|ies)|energy|power)|solar\s+(?:farms?|projects?|generation|facilit(?:y|ies)|energy|power)|battery\s+storage|energy\s+storage|geothermal\s+(?:projects?|facilit(?:y|ies)|power)|tax[- ]equity|production\s+tax\s+credits?|investment\s+tax\s+credits?)\b|\b(?:renewable\s+(?:energy|power|generation|projects?|assets?|facilit(?:y|ies))|clean\s+(?:energy|power)|wind\s+(?:farms?|projects?|generation|facilit(?:y|ies)|energy|power)|solar\s+(?:farms?|projects?|generation|facilit(?:y|ies)|energy|power)|battery\s+storage|energy\s+storage|geothermal\s+(?:projects?|facilit(?:y|ies)|power))\b\W+(?:\w+\W+){0,22}\b(?:vies?|variable\s+interest\s+entit(?:y|ies)|differential\s+membership\s+interests?|non[- ]recourse\s+project\s+(?:debt|financing|borrowings?)|project\s+financ(?:e|ing)\s+(?:debt|facilit(?:y|ies)|arrangements?|loans?))\b)
```

**Negative Patterns (Vetoes):**
- `\b(?:residential|commercial)\s+mortgages?\W+(?:\w+\W+){0,10}\bsecuritiz`
- `\bdata\s+center\s+vies?\W+(?:\w+\W+){0,8}\bcredit\s+derivatives?\b`
- `\bability\s+to\s+obtain\s+financing\s+on\s+favorable\s+terms\b`
- `\benvironmental\s+capital\s+expenditures?\b`

### `GF_06_climate_investment_funds_capital`
- **Description:** Captures corporate and asset-manager disclosures of dedicated climate investment funds, climate innovation/venture funds, energy transition funds, decarbonization funds, and sustainable aviation fuel investment vehicles with capital commitments or deployments.
- **Expansion Mode:** `paragraph`
- **Anchor Lexicon:** `climate fund, climate innovation fund, climate pledge fund, energy transition fund, decarbonization fund, clean energy fund, green infrastructure fund, sustainable aviation fuel fund, low-carbon investment vehicle`
- **Rationale:** Targets dedicated climate and energy transition capital vehicles with explicit funding, launch, or investment predicates, while excluding general environmental remediation capex (Stage 2 FP #3 Chevron), policy advocacy for SAF incentives (FP #7 FedEx), and ESG stakeholder reputation risks (FP #9 Emerson, FP #14 Bank of America).
- **Pattern Linter Status:** [OK] Valid syntax, safe polarity, no unbounded wildcards
- **Packet Smoke Test:** Positives: 0/25 retained (triggered=0, vetoed=0) | FPs: 0/15 leaked (triggered=0, vetoed=0) | [WARN] DEAD RULE (0 sampled positive hits)

```regex
(?:\b(?:climate(?:\s+(?:innovation|pledge|action|tech|technology|impact|transition|venture|solutions?))?|energy\s+transition|decarbonization|low[- ]carbon(?:\s+(?:energy|technology|transition|solutions?))?|clean\s+(?:energy|tech|technology)|renewable\s+energy|green\s+(?:infrastructure|energy|growth)|sustainable\s+aviation\s+fuel)\s+(?:investment\s+)?(?:funds?|venture\s+funds?|capital\s+funds?|investment\s+vehicles?|catalyst)\b\W+(?:\w+\W+){0,22}(?:[\$€£]\s*\d+(?:[.,]\d+)*[mbk]?|\b(?:commit(?:ted|ment|ments)?|invest(?:ed|ing|ment|ments)?|capital|million|billion|launched|established|managed|portfolio|equity|funding|deploy(?:ed|ing|ment)?|aum|assets\s+under\s+management)\b)|(?:[\$€£]\s*\d+(?:[.,]\d+)*[mbk]?|\b(?:commit(?:ted|ment|ments)?|invest(?:ed|ing|ment|ments)?|launched|established|deployed|allocated|managed)\b)\W+(?:\w+\W+){0,16}\b(?:climate(?:\s+(?:innovation|pledge|action|tech|technology|impact|transition|venture|solutions?))?|energy\s+transition|decarbonization|low[- ]carbon(?:\s+(?:energy|technology|transition))?|clean\s+(?:energy|tech|technology)|renewable\s+energy|green\s+(?:infrastructure|energy)|sustainable\s+aviation\s+fuel)\s+(?:investment\s+)?(?:funds?|venture\s+funds?|capital\s+funds?|investment\s+vehicles?|catalyst)\b)
```

**Negative Patterns (Vetoes):**
- `\benvironmental\s+capital\s+expenditures?\b`
- `\bglobal\s+policy\s+frameworks?\W+(?:\w+\W+){0,8}\bincentives?\b`
- `\b(?:reputational\s+harm|negative\s+public\s+sentiment|divergent\s+stakeholder\s+perspectives)\b`
- `\bremediate\s+previously\s+contaminated\s+sites?\b`

### `GF_07_bank_sustainable_finance_commitments`
- **Description:** Identifies quantified sustainable finance, green finance, and climate transition lending, underwriting, and capital mobilization commitments or deployment figures disclosed by financial institutions.
- **Expansion Mode:** `sentence`
- **Anchor Lexicon:** `sustainable finance, sustainable financing, green finance, green lending, climate transition financing, environmental business, capital mobilization, underwriting commitment`
- **Rationale:** Captures concrete, dollar-quantified bank and financial institution sustainable lending, underwriting, and capital mobilization commitments while explicitly avoiding and vetoing unquantified boilerplate sustainable finance framework mentions (Stage 2 FP #15 Goldman Sachs) and climate reputational risk disclosures (FP #14 Bank of America).
- **Pattern Linter Status:** [OK] Valid syntax, safe polarity, no unbounded wildcards
- **Packet Smoke Test:** Positives: 0/25 retained (triggered=0, vetoed=0) | FPs: 0/15 leaked (triggered=0, vetoed=0) | [WARN] DEAD RULE (0 sampled positive hits)

```regex
(?:\b(?:sustainable|green|climate(?:\s+transition)?|low[- ]carbon|clean\s+energy|environmental\s+business)\s+(?:finance|financing|lending|underwriting|capital\s+mobilization)\b\W+(?:\w+\W+){0,22}(?:[\$€£]\s*\d+(?:[.,]\d+)*[mbk]?\W+(?:\w+\W+){0,4}\b(?:million|billion|trillion)\b|[\$€£]\s*\d+(?:[.,]\d+)*[mbt]\b|\b(?:million|billion|trillion)\b\W+(?:\w+\W+){0,12}\b(?:commit(?:ted|ment|ments)?|target|targets|goal|goals|mobiliz(?:e|ed|ing|ation)|facilitat(?:e|ed|ing|ion)|underwr(?:ote|itten|iting)|lending|deploy(?:ed|ing|ment)?|by\s+20[2-5]\d)\b)|(?:[\$€£]\s*\d+(?:[.,]\d+)*[mbk]?\W+(?:\w+\W+){0,4}\b(?:million|billion|trillion)\b|\b(?:mobiliz(?:e|ed|ing|ation)|facilitat(?:e|ed|ing|ion)|underwr(?:ote|itten|iting)|commit(?:ted|ment|ments)?)\b\W+(?:\w+\W+){0,8}[\$€£]\s*\d+(?:[.,]\d+)*[mbk]?)\W+(?:\w+\W+){0,16}\b(?:sustainable|green|climate(?:\s+transition)?|low[- ]carbon|clean\s+energy|environmental\s+business)\s+(?:finance|financing|lending|underwriting|capital\s+mobilization)\b)
```

**Negative Patterns (Vetoes):**
- `\bon[- ]balance\s+sheet\W+(?:\w+\W+){0,4}\bsustainable\s+finance\s+activity\b`
- `\benvironmental\s+capital\s+expenditures?\b`
- `\b(?:reputational\s+harm|negative\s+public\s+sentiment|divergent\s+stakeholder\s+perspectives)\b`
- `\bability\s+to\s+obtain\s+financing\s+on\s+favorable\s+terms\b`

---

## Governance (6 Rules)

### `GV_01_board_committee_climate_oversight`
- **Description:** Extracts disclosures of Board of Directors or dedicated Board/executive committees exercising formal oversight, review, or charter responsibility over climate change, GHG emissions, decarbonization, sustainability, or ESG strategy and risk.
- **Expansion Mode:** `paragraph`
- **Anchor Lexicon:** `Board of Directors, Sustainability Committee, Corporate Responsibility Committee, Nominating and Corporate Governance Committee, Public Policy Committee, ESG Committee, Climate Committee, oversight, charter`
- **Rationale:** Motivated by Positive Seed #11 (Gilead Sciences Corporate Responsibility Committee reviewing and integrating ESG issues). Requires explicit Board of Directors or named committee structures paired with climate/ESG oversight predicates, actively vetoing cybersecurity oversight (Stage 2 FP #2 Emerson), generic board independence (FP #9 FedEx), vague firmwide structure boilerplate without named committees (FP #11 Goldman Sachs), routine financial audit committee duties, and standalone DEI/HR policies.
- **Pattern Linter Status:** [OK] Valid syntax, safe polarity, no unbounded wildcards
- **Packet Smoke Test:** Positives: 1/25 retained (triggered=1, vetoed=0) | FPs: 0/15 leaked (triggered=0, vetoed=0)

```regex
\b(?:(?:Board\s+of\s+Directors|Sustainability\s+Committee|Corporate\s+Responsibility\s+Committee|Nominating\s+(?:and|&)\s+(?:Corporate\s+)?Governance\s+Committee|Public\s+Policy\s+Committee|Environmental(?:,\s*Health(?:,\s*and|\s*&)?\s*Safety)?\s+Committee|ESG\s+Committee|Climate\s+Committee|Audit\s+Committee|Risk\s+Committee)\W+(?:\w+\W+){0,18}\b(?:oversee(?:s|ing)?|oversight|review(?:s|ing)?|monitor(?:s|ing)?|responsible\s+for|charter|supervis(?:e|es|ing)|evaluat(?:e|es|ing))\W+(?:\w+\W+){0,14}\b(?:climate(?:-related)?|greenhouse\s+gas|GHG|carbon|emissions?|decarbonization|net[- ]zero|sustainability|ESG)|(?:climate(?:-related)?|sustainability|ESG|greenhouse\s+gas|GHG)\W+(?:\w+\W+){0,12}\b(?:oversight|governance|charter)\W+(?:\w+\W+){0,14}\b(?:Board\s+of\s+Directors|(?:Sustainability|Corporate\s+Responsibility|Nominating|Governance|Public\s+Policy|ESG|Risk|Audit)\s+Committee))\b
```

**Negative Patterns (Vetoes):**
- `\b(?:cyber\s*security|information\s+security|data\s+privacy|ransomware)\W+(?:\w+\W+){0,15}\b(?:oversight|risk\s+management|committee|program|controls?)\b`
- `\bmajority\s+of\s+independent\s+directors\b`
- `\baudit\s+committee\W+(?:\w+\W+){0,12}\b(?:financial\s+statements?|independent\s+registered\s+public\s+accounting|internal\s+control\s+over\s+financial\s+reporting)\b`
- `\b(?:diversity,\s*equity(?:,?\s+and|\s*&)\s+inclusion|DEI|pay\s+equity|workplace\s+conduct)\W+(?:\w+\W+){0,12}\b(?:oversight|initiatives?|policies)\b`

### `GV_02_executive_comp_climate_metrics`
- **Description:** Captures executive and management compensation programs, annual or long-term incentive plans, and performance awards explicitly linked to GHG emissions reduction, carbon intensity, climate, sustainability, or ESG metrics and targets.
- **Expansion Mode:** `sentence`
- **Anchor Lexicon:** `executive compensation, annual incentive, short-term incentive, long-term incentive, incentive plan, performance awards, scorecard, climate, GHG, emissions reduction, ESG`
- **Rationale:** Targets the core Governance pillar of tying executive and long-term incentive compensation (related to Positive Seed #1 incentive plan disclosures) specifically to climate, GHG, or ESG performance metrics while vetoing generic ASC 718 equity accounting footnotes, purely financial TSR/EPS compensation plans, and cybersecurity incentive metrics.
- **Pattern Linter Status:** [OK] Valid syntax, safe polarity, no unbounded wildcards
- **Packet Smoke Test:** Positives: 0/25 retained (triggered=0, vetoed=0) | FPs: 0/15 leaked (triggered=0, vetoed=0) | [WARN] DEAD RULE (0 sampled positive hits)

```regex
\b(?:(?:executive\s+compensation|annual\s+incentive|short[- ]term\s+incentive|long[- ]term\s+incentive|incentive\s+(?:plan|program|compensation|awards?)|performance\s+(?:shares?|units?|awards?|bonuses?)|management\s+compensation|compensation\s+(?:committee|program|structure|scorecard))\W+(?:\w+\W+){0,18}\b(?:tied|linked|aligned|incorporat(?:e|es|ed|ing)|includ(?:e|es|ed|ing)|weighted|based\s+on|metric|target|goal|modifier|scorecard)\W+(?:\w+\W+){0,12}\b(?:climate(?:-related)?|greenhouse\s+gas|GHG|carbon(?:\s+intensity)?|emissions?\s+reduction|net[- ]zero|decarbonization|sustainability|ESG)|(?:climate(?:-related)?|greenhouse\s+gas|GHG|carbon|emissions?\s+reduction|net[- ]zero|decarbonization|sustainability|ESG)\W+(?:\w+\W+){0,10}\b(?:metrics?|goals?|targets?|scorecard|KPIs?)\W+(?:\w+\W+){0,14}\b(?:executive\s+compensation|(?:annual|short[- ]term|long[- ]term)\s+incentive|incentive\s+(?:plan|program|compensation|awards?)|management\s+bonuses?))\b
```

**Negative Patterns (Vetoes):**
- `\b(?:ASC\s+718|stock[- ]based\s+compensation\s+expense|grant[- ]date\s+fair\s+value|black[- ]scholes)\b`
- `\b(?:cyber\s*security|information\s+security)\W+(?:\w+\W+){0,12}\b(?:metrics?|incentive|compensation)\b`
- `\b(?:total\s+shareholder\s+return|TSR|earnings\s+per\s+share|EPS)\W+(?:\w+\W+){0,10}\bsolely\b`

### `GV_03_climate_erm_scenario_analysis`
- **Description:** Identifies integration of climate and sustainability risks into Enterprise Risk Management (ERM) structures, Risk Management Offices or committees, and formal climate scenario analysis, stress testing, or 1.5C/2C warming pathway evaluations.
- **Expansion Mode:** `paragraph`
- **Anchor Lexicon:** `Enterprise Risk Management, ERM, Risk Management Office, climate scenario analysis, climate stress testing, 1.5C, 2C, IEA, NGFS, IPCC, Climate-related Risk Strategy`
- **Rationale:** Motivated by Positive Seed #2 (PepsiCo cross-functional Enterprise Risk and Sustainability leadership integrated with Risk Management Office and risk committees) and Positive Seed #4 (ConocoPhillips Climate-related Risk Strategy), plus standard 1.5C/2C scenario analysis disclosures. Actively excludes cybersecurity risk management (FP #2 Emerson), generic banking strategic/capital risk governance (FP #15 Citigroup), vague risk governance structure statements lacking ERM/scenario mechanics (FP #11 Goldman Sachs), and reputational risk factors (FP #5 McDonald's, FP #13 Bank of America).
- **Pattern Linter Status:** [OK] Valid syntax, safe polarity, no unbounded wildcards
- **Packet Smoke Test:** Positives: 1/25 retained (triggered=1, vetoed=0) | FPs: 0/15 leaked (triggered=0, vetoed=0)

```regex
\b(?:(?:enterprise\s+risk(?:\s+management)?|ERM|risk\s+management\s+(?:office|committee|framework))\W+(?:\w+\W+){0,18}\b(?:climate(?:-related)?|greenhouse\s+gas|GHG|decarbonization|sustainability|ESG|transition\s+risks?|physical\s+risks?)|(?:climate(?:-related)?|greenhouse\s+gas|GHG|decarbonization|sustainability|ESG)\W+(?:\w+\W+){0,14}\b(?:enterprise\s+risk(?:\s+management)?|ERM|risk\s+management\s+(?:office|committee|framework))|climate(?:-related)?\s+(?:scenario\s+analysis|stress\s+test(?:s|ing)?|resilience\s+assessment|risk\s+strategy)|(?:1\.5|2(?:\.0)?)\s*(?:°|degrees?\s*)?C\W+(?:\w+\W+){0,12}\b(?:scenario|pathway|warming|Paris\s+Agreement|temperature)|(?:IEA|NGFS|IPCC)\W+(?:\w+\W+){0,12}\b(?:scenario|pathway|RCP|SSP|NZE|Net\s+Zero\s+Emissions|climate))\b
```

**Negative Patterns (Vetoes):**
- `\b(?:cyber\s*security|information\s+security|ransomware)\W+(?:\w+\W+){0,15}\b(?:risk\s+management|framework|program|controls?)\b`
- `\b(?:FRB|OCC)\s+Consent\s+Orders?\b|\bstrategic\s+risk\W+(?:\w+\W+){0,12}\bcapital\s+allocation\b`
- `\b(?:interest\s+rate|foreign[- ]exchange|currency)\s+stress\s+test(?:s|ing)?\b|\bDodd[- ]Frank\s+Act\s+stress\s+test\b|\bCCAR\b`
- `\b(?:stakeholder\s+expectations?|negative\s+public\s+sentiment|reputational\s+harm)\W+(?:\w+\W+){0,14}\b(?:ESG|climate|sustainability)\b`

### `GV_04_climate_reporting_frameworks`
- **Description:** Extracts active corporate alignment, calculation, or reporting of climate and GHG disclosures in accordance with recognized climate reporting standards including TCFD, ISSB (IFRS S1/S2), SASB, GHG Protocol, SBTi, and CDP Climate.
- **Expansion Mode:** `sentence`
- **Anchor Lexicon:** `TCFD, Task Force on Climate-related Financial Disclosures, ISSB, IFRS S1, IFRS S2, SASB, GHG Protocol, Greenhouse Gas Protocol, SBTi, CDP Climate`
- **Rationale:** Targets the climate framework reporting alignment domain specification (TCFD, ISSB/IFRS S1-S2, SASB, GHG Protocol). Explicitly vetoes passive disclaimer phrasing such as 'informed by standards and guidelines' and materiality threshold disclaimers (Stage 2 FP #10 Procter & Gamble), as well as regulatory penalty and goal-failure risk boilerplate (FP #7 Visa, FP #8 AMD, FP #12 Medtronic, FP #13 Bank of America).
- **Pattern Linter Status:** [OK] Valid syntax, safe polarity, no unbounded wildcards
- **Packet Smoke Test:** Positives: 0/25 retained (triggered=0, vetoed=0) | FPs: 0/15 leaked (triggered=1, vetoed=1) | [WARN] DEAD RULE (0 sampled positive hits)

```regex
\b(?:(?:align(?:s|ed|ing|ment)?|report(?:s|ed|ing)?|prepar(?:e|es|ed|ing)|publish(?:es|ed|ing)?|disclos(?:e|es|ed|ing)|adopt(?:s|ed|ing)?|follow(?:s|ed|ing)?|calculat(?:e|es|ed|ing)|measur(?:e|es|ed|ing)|in\s+accordance\s+with)\W+(?:\w+\W+){0,14}\b(?:TCFD|Task\s+Force\s+on\s+Climate[- ]related\s+Financial\s+Disclosures|ISSB|International\s+Sustainability\s+Standards\s+Board|IFRS\s+S[12]|SASB|Sustainability\s+Accounting\s+Standards\s+Board|GHG\s+Protocol|Greenhouse\s+Gas\s+Protocol|SBTi|Science\s+Based\s+Targets\s+initiative|CDP\s+Climate)|(?:TCFD|Task\s+Force\s+on\s+Climate[- ]related\s+Financial\s+Disclosures|ISSB|IFRS\s+S[12]|SASB|GHG\s+Protocol|Greenhouse\s+Gas\s+Protocol)\W+(?:\w+\W+){0,10}\b(?:report(?:s|ing)?|framework|alignment|aligned|index|disclosures?|recommendations?|standards?))\b
```

**Negative Patterns (Vetoes):**
- `\binformed\s+by\s+(?:standards|guidelines|frameworks)\b`
- `\bmateriality\W+(?:\w+\W+){0,8}\b(?:thresholds?|differ|not\s+material)\b`
- `\b(?:regulatory\s+fines|penalties|litigation|reputational\s+harm)\W+(?:\w+\W+){0,15}\b(?:reporting\s+requirements?|standards?|disclosures?)\b`
- `\bfailure\s+to\s+achieve\W+(?:\w+\W+){0,8}\b(?:goals?|targets?)\b`

### `GV_05_ghg_assurance_internal_controls`
- **Description:** Captures third-party or independent limited/reasonable assurance and verification of GHG emissions or Scope 1/2/3 inventory data, as well as internal audit and disclosure controls specifically governing climate and emissions data.
- **Expansion Mode:** `sentence`
- **Anchor Lexicon:** `third-party assurance, independent verification, limited assurance, reasonable assurance, attestation, internal audit, disclosure controls, GHG, Scope 1, Scope 2, Scope 3`
- **Rationale:** Covers third-party GHG emissions assurance and internal climate audit controls (related to Positive Seed #16 emissions data risk assessments and Positive Seed #25 internal control testing). Requires explicit GHG/Scope/climate data anchors and actively vetoes non-climate corporate responsibility goal assurance limitations (Stage 2 FP #8 AMD), boilerplate 'no assurance' legal caveats (FP #12 Medtronic context), cybersecurity controls (FP #2 Emerson), and routine ICFR/SOX financial reporting controls.
- **Pattern Linter Status:** [OK] Valid syntax, safe polarity, no unbounded wildcards
- **Packet Smoke Test:** Positives: 0/25 retained (triggered=0, vetoed=0) | FPs: 0/15 leaked (triggered=0, vetoed=0) | [WARN] DEAD RULE (0 sampled positive hits)

```regex
\b(?:(?:third[- ]party|independent|external)\W+(?:\w+\W+){0,6}(?:(?:limited|reasonable)\W+)?(?:assurance|verif(?:ication|ied)|attestation|audit)\W+(?:\w+\W+){0,14}\b(?:greenhouse\s+gas|GHG|Scope\s+[123]|emissions?|carbon\s+(?:footprint|inventory|data)|climate(?:-related)?\s+(?:data|metrics?|disclosures?))|(?:greenhouse\s+gas|GHG|Scope\s+[123]|emissions?\s+(?:data|inventory|reporting)|carbon\s+(?:footprint|inventory|data))\W+(?:\w+\W+){0,14}\b(?:(?:third[- ]party|independent|external)\W+(?:\w+\W+){0,5}(?:(?:limited|reasonable)\W+)?|(?:limited|reasonable)\W+)(?:assurance|verif(?:ication|ied)|attestation)|(?:internal\s+(?:audit|controls?)|disclosure\s+controls?\s+and\s+procedures|control\s+framework)\W+(?:\w+\W+){0,14}\b(?:greenhouse\s+gas|GHG|Scope\s+[123]|emissions?\s+(?:data|reporting|inventory)|climate(?:-related)?\s+(?:data|reporting|disclosures?|metrics?)))\b
```

**Negative Patterns (Vetoes):**
- `\b(?:not\s+reasonable\s+assurance|may\s+not\s+be\s+subject\s+to\W+(?:\w+\W+){0,8}\bassurance)\b`
- `\b(?:there\s+can\s+be\s+no\s+assurance|no\s+assurance\s+(?:can\s+be\s+given|that))\b`
- `\bfailure\s+to\s+achieve\W+(?:\w+\W+){0,8}\b(?:goals?|targets?)\b`
- `\b(?:cyber\s*security|information\s+security|internal\s+control\s+over\s+financial\s+reporting|ICFR|Sarbanes[- ]Oxley)\b`

### `GV_06_climate_officers_and_ehs_systems`
- **Description:** Extracts disclosures of dedicated executive climate/sustainability leadership roles (e.g., Chief Sustainability Officer) and formal environmental, health, safety, and energy (EHS or ISO 14001/50001) management policies incorporating operational controls and management review.
- **Expansion Mode:** `paragraph`
- **Anchor Lexicon:** `Chief Sustainability Officer, Chief Climate Officer, Head of Sustainability, ISO 14001, ISO 50001, environmental, health, safety, and energy policy, EHS management system, management review, operational control`
- **Rationale:** Directly motivated by Positive Seed #22 (Micron Technology global environmental, health, safety, and energy policy covering operational control, compliance obligations, and management review) and executive sustainability leadership structures (Positive Seed #2). Vetoes cybersecurity officers/ISO 27001 policies (FP #2 Emerson), stakeholder/reputational risk factors (FP #4 Duke, FP #5 McDonald's, FP #12 Medtronic, FP #13 Bank of America, FP #14 Pfizer), and non-climate hazardous waste remediation liabilities.
- **Pattern Linter Status:** [OK] Valid syntax, safe polarity, no unbounded wildcards
- **Packet Smoke Test:** Positives: 0/25 retained (triggered=0, vetoed=0) | FPs: 0/15 leaked (triggered=0, vetoed=0) | [WARN] DEAD RULE (0 sampled positive hits)

```regex
\b(?:(?:Chief\s+(?:Sustainability|Climate|Environmental|ESG)\s+Officer|Head\s+of\s+(?:Global\s+)?(?:Sustainability|Climate|ESG)|Vice\s+President\s+of\s+(?:Sustainability|Climate|Environmental\s+Affairs))\W+(?:\w+\W+){0,18}\b(?:report(?:s|ing)?|oversee(?:s|ing)?|lead(?:s|ing)?|responsible\s+for|strategy|climate|emissions?|ESG|Board|CEO|Chief\s+Executive\s+Officer)|(?:ISO\s+(?:14001|50001)|(?:environmental(?:,\s*health(?:,?\s*and|,?\s*&|,)\s*safety)?(?:,?\s*(?:and|&)\s*energy)?|EHS|climate\s+management)\s+(?:policy|management\s+system))\W+(?:\w+\W+){0,25}\b(?:management\s+review|operational\s+control|compliance\s+obligations?|audit(?:s|ed|ing)?|certif(?:ied|ication)|governance|oversight))\b
```

**Negative Patterns (Vetoes):**
- `\b(?:cyber\s*security|information\s+security)\W+(?:\w+\W+){0,12}\b(?:policy|management\s+system|officer|ISO\s+27001)\b`
- `\b(?:stakeholder\s+expectations?|negative\s+public\s+sentiment|reputational\s+harm)\b`
- `\b(?:hazardous\s+waste\s+remediation|Superfund|CERCLA|PFAS)\b`

---

## Regulatory Risk (6 Rules)

### `RR_01_mandatory_climate_disclosure_rules`
- **Description:** Captures mandatory corporate climate, GHG, and ESG reporting statutes and frameworks (SEC climate disclosure rules, California SB 253/SB 261, EU CSRD, ISSB/IFRS S1-S2, ESRS) and regulated or prescriptive sustainability disclosure obligations tied to compliance risk, costs, assurance, or scrutiny.
- **Expansion Mode:** `paragraph`
- **Anchor Lexicon:** `SEC climate disclosure, SB 253, SB 261, CSRD, Corporate Sustainability Reporting Directive, ISSB, IFRS S2, ESRS, regulated disclosure requirements, prescriptive reporting, non-financial reporting, disclosure obligations, sustainability disclosures`
- **Rationale:** Motivated by verified positive seeds #3 (Netflix ESG disclosure frameworks), #15 (Emerson prescriptive ESG reporting), #17 (P&G non-financial reporting), #19 (Oracle regulated disclosure requirements), #20 (Applied Materials sustainability disclosure scrutiny), and #23 (Altria climate disclosure obligations). Requires compliance/risk predicates alongside statutory names to avoid bare factual notices like FP #9 (Uber CSRD mention) and FP #12 (Goldman California law summary), while vetoing healthcare/FDA (FP #10), tax Pillar Two (FP #3), cross-references (FP #15), and generic monitoring boilerplate (FP #1).
- **Pattern Linter Status:** [OK] Valid syntax, safe polarity, no unbounded wildcards
- **Packet Smoke Test:** Positives: 5/25 retained (triggered=5, vetoed=0) | FPs: 0/15 leaked (triggered=0, vetoed=0)

```regex
(?:\b(?:SEC\W+(?:\w+\W+){0,5}climate(?:\W+related)?\W+(?:disclosure|reporting)\W+rules?|SB\s*253|SB\s*261|Climate\s+Corporate\s+Data\s+Accountability\s+Act|Climate\W+Related\s+Financial\s+Risk\s+Act|CSRD|Corporate\s+Sustainability\s+Reporting\s+Directive|ISSB|IFRS\s+S[12]|ESRS)\W+(?:\w+\W+){0,20}\b(?:mandat\w+|requir\w+|compliance|cost\w*|burden\w*|assurance|attestation|audit\w*|scope\s+[123]|penalt\w*|fine\w*|risk\w*|obligation\w*)\b|\b(?:mandat\w+|requir\w+|compliance|cost\w*|burden\w*|assurance|attestation|audit\w*|penalt\w*|risk\w*|obligation\w*)\W+(?:\w+\W+){0,15}\b(?:SEC\W+(?:\w+\W+){0,4}climate(?:\W+related)?\W+(?:disclosure|reporting)|SB\s*253|SB\s*261|CSRD|Corporate\s+Sustainability\s+Reporting\s+Directive|ISSB|IFRS\s+S[12]|ESRS)\b|\b(?:regulated\s+disclosure\s+requirements?|prescriptive\s+reporting|non\W+financial\s+reporting|mandatory\s+(?:climate|ESG|sustainability|GHG)\W+(?:disclosure|reporting)|disclosure\s+and\s+regulatory\s+frameworks?|disclosure\s+obligations?\W+(?:\w+\W+){0,8}(?:climate\s+change|sustainability|ESG|greenhouse\s+gas|GHG)|(?:scrutiny|failure\s+to\s+disclose)\W+(?:\w+\W+){0,12}(?:greenhouse\s+gas|GHG|sustainability|ESG|climate)\W+(?:\w+\W+){0,6}(?:disclosures?|measures?))\b)
```

**Negative Patterns (Vetoes):**
- `\bRefer\s+to\s+Item\s+1A\b`
- `\b(?:Complete\s+Response\s+Letters|Medicare|Medicaid|340B\s+Program|pharmaceutical\s+product\s+pricing)\b`
- `\b(?:Pillar\s+Two|OECD\W+G20|provision\s+for\s+income\s+taxes)\b`
- `\b(?:share\s+(?:certain\s+)?personal\s+data|targeted\s+advertis\w+|cybersecurity\s+incident\s+disclosure)\b`
- `\b(?:litigation\s+challenging\s+(?:such|the|these)\s+laws?|monitor\s+developments\s+in\s+environmental)\b`

### `RR_02_agency_ghg_emission_standards`
- **Description:** Captures concrete administrative GHG emissions standards and statutory rulemakings by regulatory agencies (EPA, Clean Air Act GHG rules, ICAO, FAA, CARB, NHTSA), including power-sector, aviation, tailpipe, fuel-economy, and zero-emission vehicle mandates.
- **Expansion Mode:** `paragraph`
- **Anchor Lexicon:** `EPA, Environmental Protection Agency, Clean Air Act, ICAO, FAA, CARB, NHTSA, GHG emissions standards, greenhouse gas rules, fuel economy standards, CAFE standards, zero-emission vehicle`
- **Rationale:** Motivated by verified positive seeds #11 (Berkshire Hathaway EPA power-sector GHG rules), #16 (Costco fuel economy and zero-emission vehicle standards), and #21 (FedEx EPA/ICAO/FAA aircraft GHG standards). Targets enacted or active agency rulemaking rather than speculative limits like FP #6 (NextEra), and vetoes non-climate environmental statutes (PFAS/CERCLA/Clean Water Act/OSHA/RoHS), EPR waste laws (FP #5), and SAF/CORSIA aviation fuel pass-through passages (FP #8).
- **Pattern Linter Status:** [OK] Valid syntax, safe polarity, no unbounded wildcards
- **Packet Smoke Test:** Positives: 3/25 retained (triggered=3, vetoed=0) | FPs: 0/15 leaked (triggered=0, vetoed=0)

```regex
(?:\b(?:EPA|Environmental\s+Protection\s+Agency|ICAO|FAA|CARB|NHTSA)\W+(?:\w+\W+){0,12}\b(?:finaliz\w+|adopt\w+|promulgat\w+|enforc\w+|issu\w+|propos\w+|establish\w+|address\w+|implement\w+|conforming\s+rulemaking)\W+(?:\w+\W+){0,12}\b(?:GHG|greenhouse\s+gas|CO2|carbon\s+dioxide|methane|emissions?\s+standards?|tailpipe)\b|\b(?:EPA|Environmental\s+Protection\s+Agency|ICAO|FAA|CARB|NHTSA)\W+(?:\w+\W+){0,8}\b(?:GHG|greenhouse\s+gas|emissions?)\W+(?:\w+\W+){0,5}\b(?:standards?|rules?|rulemaking|mandates?)\b|\bClean\s+Air\s+Act\W+(?:\w+\W+){0,15}\b(?:GHG|greenhouse\s+gas|carbon\s+dioxide|methane|climate\s+change)\b|\b(?:GHG|greenhouse\s+gas|carbon\s+dioxide|methane)\W+(?:\w+\W+){0,15}\bClean\s+Air\s+Act\b|\b(?:more\s+stringent\s+fuel\s+economy\s+standards?|CAFE\s+standards?|zero\W+emission\s+vehicle\W+(?:\w+\W+){0,6}(?:mandat\w+|standard\w*|regulation\w*|polic\w+)|public\s+policies\W+(?:\w+\W+){0,8}zero\W+emission)\b)
```

**Negative Patterns (Vetoes):**
- `\b(?:PFAS|perfluoroalkyl|CERCLA|Superfund|RCRA|hazardous\s+waste|Clean\s+Water\s+Act|wastewater|stormwater|RoHS|OSHA)\b`
- `\b(?:ReFuelEU\s+Aviation|non\W+carbon\s+dioxide\s+aviation\s+effects|CORSIA)\b`
- `\b(?:Refer\s+to\s+Item\s+1A|actual\s+or\s+alleged\s+environmental\s+contamination)\b`
- `\b(?:extended\s+producer\s+responsibility|Medicare|Medicaid|Pillar\s+Two)\b`

### `RR_03_carbon_pricing_ets_lcfs`
- **Description:** Captures statutory carbon pricing mechanisms, carbon taxes, border carbon adjustments (CBAM), emissions-trading systems (EU ETS, UK ETS, California Cap-and-Trade, RGGI), and low-carbon fuel standards (LCFS) compliance obligations.
- **Expansion Mode:** `sentence`
- **Anchor Lexicon:** `carbon tax, carbon pricing, CBAM, carbon border adjustment, cap-and-trade, emissions trading system, EU ETS, RGGI, low-carbon fuel standards, LCFS, emissions allowances, carbon levy`
- **Rationale:** Addresses core Regulatory Risk domain specification mechanisms (carbon taxes, EU ETS, cap-and-trade, CBAM, LCFS) while preventing conflation with internal/shadow corporate carbon pricing, voluntary offset markets, corporate income tax Pillar Two legislation (FP #3), EPR packaging fees (FP #5), and CORSIA offset passages (FP #8).
- **Pattern Linter Status:** [OK] Valid syntax, safe polarity, no unbounded wildcards
- **Packet Smoke Test:** Positives: 0/25 retained (triggered=0, vetoed=0) | FPs: 0/15 leaked (triggered=0, vetoed=0) | [WARN] DEAD RULE (0 sampled positive hits)

```regex
(?:\b(?:carbon\s+tax(?:es|ation)?|carbon\s+border\s+adjustment(?:\s+mechanism)?|CBAM|cap\W+and\W+trade|emissions?\W+trading\s+(?:system|scheme|program)s?|(?:EU|UK|California)\s+ETS|RGGI|Regional\s+Greenhouse\s+Gas\s+Initiative|low\W+carbon\s+fuel\s+standards?|LCFS)\b|\b(?:carbon\s+pric(?:e|ing)|carbon\s+lev(?:y|ies)|emissions?\s+allowances?|greenhouse\s+gas\s+(?:tax(?:es)?|fee\w*|lev(?:y|ies)))\W+(?:\w+\W+){0,15}\b(?:government\w*|legislat\w+|regul\w+|statut\w+|mandat\w+|compliance|obligation\w*|surrender\w*|impos\w+|enact\w+|jurisdiction\w*)\b|\b(?:government\w*|legislat\w+|regul\w+|mandat\w+|impos\w+|enact\w+)\W+(?:\w+\W+){0,12}\b(?:carbon\s+pric(?:e|ing)|carbon\s+lev(?:y|ies)|emissions?\s+allowances?)\b)
```

**Negative Patterns (Vetoes):**
- `\b(?:internal|shadow)\s+carbon\s+pric(?:e|ing)\b`
- `\b(?:Pillar\s+Two|OECD\W+G20|provision\s+for\s+income\s+taxes)\b`
- `\b(?:extended\s+producer\s+responsibility|voluntary\s+carbon\s+(?:offset|credit|market)s?)\b`
- `\b(?:ReFuelEU\s+Aviation|CORSIA|Refer\s+to\s+Item\s+1A)\b`

### `RR_04_climate_esg_litigation_enforcement`
- **Description:** Captures corporate exposure to climate change, GHG, greenwashing, and ESG-related lawsuits, tort/statutory litigation, administrative or regulatory proceedings, regulatory fines and penalties, and anti-ESG retaliatory legislation.
- **Expansion Mode:** `paragraph`
- **Anchor Lexicon:** `anti-ESG legislation, greenwashing, climate litigation, ESG litigation, regulatory proceedings, administrative proceedings, regulatory fines and penalties, public nuisance, enforcement actions`
- **Rationale:** Motivated by verified positive seeds #1 (PepsiCo anti-ESG legislation and regulatory proceedings), #22 (Walmart administrative proceedings and litigation on environmental issues), and #25 (Medtronic sustainability regulatory fines and penalties). Explicitly vetoes third-party litigation challenging state climate statutes (FP #12), non-climate contamination/tax/IP litigation (FP #10), and non-climate waste enforcement (FP #5).
- **Pattern Linter Status:** [OK] Valid syntax, safe polarity, no unbounded wildcards
- **Packet Smoke Test:** Positives: 1/25 retained (triggered=1, vetoed=0) | FPs: 0/15 leaked (triggered=1, vetoed=1)

```regex
(?:\banti\W+ESG\W+(?:\w+\W+){0,8}\b(?:legislation|laws?|bills?|statutes?|regulation\w*|retaliat\w+|policies?)\b|\bgreenwashing\W+(?:\w+\W+){0,12}\b(?:litigation|lawsuits?|claims?|enforcement|investigat\w+|inquir\w+|penalt\w+|fine\w*|proceedings?)\b|\b(?:climate(?:\W+change|\W+related)?|greenhouse\s+gas|GHG|ESG|sustainability)\W+(?:\w+\W+){0,10}\b(?:litigation|lawsuits?|tort\s+claims?|public\s+nuisance|regulatory\s+proceedings?|administrative\s+proceedings?|regulatory\s+fines?\s+and\s+penalties|enforcement\s+actions?)\b|\b(?:litigation|lawsuits?|regulatory\s+proceedings?|administrative\s+proceedings?|regulatory\s+fines?\s+and\s+penalties|enforcement\s+actions?)\W+(?:\w+\W+){0,10}\b(?:climate(?:\W+change|\W+related)?|greenhouse\s+gas|GHG|ESG|sustainability|greenwashing)\b|\bsocial\s+and\s+environmental\s+issues?\W+(?:\w+\W+){0,12}\b(?:administrative\s+proceedings?|litigation|class\s+or\s+mass\s+actions?)\b)
```

**Negative Patterns (Vetoes):**
- `\blitigation\s+challenging\s+(?:such|the|these)\s+(?:laws?|rules?|regulations?)\b`
- `\b(?:patent|antitrust|intellectual\s+property|product\s+liability|tax\W+related\s+litigation|environmental\s+contamination)\b`
- `\b(?:PFAS|CERCLA|Superfund|hazardous\s+waste|extended\s+producer\s+responsibility|OSHA|RoHS)\b`
- `\b(?:Medicare|Medicaid|pharmaceutical\s+product\s+pricing|Pillar\s+Two|Refer\s+to\s+Item\s+1A)\b`

### `RR_05_climate_policy_compliance_burden`
- **Description:** Captures substantive climate change, GHG, and sustainability laws, regulations, and government policies that impose operational restrictions, production limits, compliance burdens or costs, supply-chain disruptions, or capital expenditure and profitability impacts.
- **Expansion Mode:** `paragraph`
- **Anchor Lexicon:** `climate change legislation, sustainability laws, government policies, reduce greenhouse gas emissions, regulations related to climate change, legal and regulatory requirements, operational restrictions, compliance burdens, compliance requirements, regulatory uncertainty`
- **Rationale:** Motivated by verified positive seeds #15 (Emerson climate legislation uncertainty and operational restrictions), #16 (Costco climate regulations affecting profitability and capex), #18 (Exxon GHG government policies restricting production and raising compliance costs), #23 (Altria new climate legal/regulatory requirements), and #25 (Medtronic conflicting sustainability laws increasing supply-chain compliance burdens). Excludes bare headings (FP #2), generic monitoring boilerplate (FP #1), unanchored regulatory complexity (FP #11, FP #13), pure market-demand shifts (FP #14), and cross-reference pointers (FP #15).
- **Pattern Linter Status:** [OK] Valid syntax, safe polarity, no unbounded wildcards
- **Packet Smoke Test:** Positives: 5/25 retained (triggered=5, vetoed=0) | FPs: 0/15 leaked (triggered=0, vetoed=0)

```regex
(?:\b(?:climate\s+change\s+legislation|sustainability\s+laws?\W+(?:\w+\W+){0,4}regulations?)\W+(?:\w+\W+){0,18}\b(?:regulatory\s+uncertainty|compliance\s+burdens?|compliance\s+requirements?|operational\s+restrictions?|supply\s+chain)\b|\b(?:government\s+policies|public\s+policies)\W+(?:\w+\W+){0,15}\b(?:reduce\s+greenhouse\s+gas\s+emissions|zero\W+emission|climate\s+change)\W+(?:\w+\W+){0,18}\b(?:restrict\w*\W+(?:\w+\W+){0,4}production|compliance\s+costs?|capital\s+expenditures?|profitability|operational\s+restrictions?)\b|\bregulations?\s+related\s+to\s+climate\s+change\W+(?:\w+\W+){0,20}\b(?:capital\s+expenditures?|profitability|operational\s+restrictions?|compliance\s+burdens?)\b|\bnew\s+(?:or\s+additional\s+)?legal\s+and\s+regulatory\s+requirements?\W+(?:\w+\W+){0,12}\b(?:climate\s+change|greenhouse\s+gas|GHG|corporate\s+sustainability)\b|\benvironmental\s+laws?\W+(?:\w+\W+){0,6}regulations?\W+(?:\w+\W+){0,14}\bimpose\W+(?:\w+\W+){0,5}\b(?:operational\s+restrictions?|compliance\s+requirements?)\b)
```

**Negative Patterns (Vetoes):**
- `\b(?:PFAS|CERCLA|Superfund|RCRA|hazardous\s+waste|wastewater|stormwater|OSHA|RoHS|extended\s+producer\s+responsibility)\b`
- `\b(?:Refer\s+to\s+Item\s+1A|monitor\s+developments\s+in\s+environmental)\b`
- `\b(?:ReFuelEU\s+Aviation|CORSIA)\b`
- `\b(?:Medicare|Medicaid|pharmaceutical\s+product\s+pricing|Pillar\s+Two)\b`

### `RR_06_international_climate_treaties_statutes`
- **Description:** Captures sovereign climate treaties, statutory climate acts, and regulatory phase-down mandates including the Paris Agreement/Accord, Kyoto Protocol, Kigali Amendment/AIM Act HFC regulations, EU Climate Law, UK Climate Change Act, and national NDC commitments.
- **Expansion Mode:** `paragraph`
- **Anchor Lexicon:** `Paris Agreement, Paris climate accord, Kyoto Protocol, Kigali Amendment, American Innovation and Manufacturing Act, AIM Act, EU Climate Law, UK Climate Change Act, nationally determined contributions`
- **Rationale:** Motivated by verified positive seed #21 (FedEx disclosure of U.S. withdrawal from the Paris climate accord) and statutory climate treaty frameworks. Requires governmental/sovereign/regulatory predicates around Paris Agreement mentions and actively vetoes voluntary corporate net-zero or SBTi targets merely aligned with the Paris Agreement (Decarbonization) as well as FP #8 aviation fuel/CORSIA distractors.
- **Pattern Linter Status:** [OK] Valid syntax, safe polarity, no unbounded wildcards
- **Packet Smoke Test:** Positives: 0/25 retained (triggered=0, vetoed=0) | FPs: 0/15 leaked (triggered=0, vetoed=0) | [WARN] DEAD RULE (0 sampled positive hits)

```regex
(?:\b(?:Paris\s+(?:Climate\s+)?(?:Agreement|Accord)|Kyoto\s+Protocol)\W+(?:\w+\W+){0,18}\b(?:withdr(?:ew|aw\w*)|rejoin\w*|ratif\w+|signator\w+|implement\w+|legislat\w+|regul\w+|polic\w+|mandat\w+|enforc\w+|treaty|accord|countries\s+to\s+reduce\s+GHG)\b|\b(?:withdr(?:ew|aw\w*)|rejoin\w*|ratif\w+|pursuant\s+to|under|implement\w*|legislat\w+|regul\w+|government\w*)\W+(?:\w+\W+){0,12}\b(?:Paris\s+(?:Climate\s+)?(?:Agreement|Accord)|Kyoto\s+Protocol)\b|\b(?:Kigali\s+Amendment|American\s+Innovation\s+and\s+Manufacturing\s+Act|AIM\s+Act\W+(?:\w+\W+){0,10}(?:HFC|hydrofluorocarbon|phase\W+down|EPA)|(?:EU|European)\s+Climate\s+Law|UK\s+Climate\s+Change\s+Act|nationally\s+determined\s+contributions?)\b)
```

**Negative Patterns (Vetoes):**
- `\b(?:voluntary\s+(?:goal|target|commitment)|science\W+based\s+targets?|SBTi|net\W+zero\s+(?:by|goal|target|commitment))\W+(?:\w+\W+){0,12}\baligned\s+with\s+the\s+Paris\b`
- `\baligned\s+with\s+the\s+Paris\s+(?:Climate\s+)?(?:Agreement|Accord)\W+(?:\w+\W+){0,12}\b(?:net\W+zero|target|goal|commitment|SBTi)\b`
- `\b(?:ReFuelEU\s+Aviation|CORSIA|Refer\s+to\s+Item\s+1A)\b`
- `\b(?:PFAS|CERCLA|Superfund|OSHA|RoHS|Medicare|Medicaid|Pillar\s+Two)\b`

---
