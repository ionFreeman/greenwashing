# Greenwashing Claims Extraction Pipeline: Architectural & Design Decisions

This document details the engineering challenges, root-cause diagnoses, and architectural decisions made across the Greenwashing Triples extraction pipeline. It serves as a technical record for write-ups and cross-model comparison with the Gemini/Argon pipeline.

---

## 1. System Overview & Dual-Pipeline Architecture

The project extracts corporate climate, environmental, and greenwashing claims from SEC Form 10-K filings and formats them for annotation in Label Studio. The architecture operates across two distinct execution tracks:

1. **Cloud Foundation Model Pipeline (`run_gemini_batch_standalone.py` / Argon):** 
   - Uses remote cloud APIs (Google Gemini 1.5/2.0) with large context windows to process candidate passages.
   - Preserved in its original state to maintain baseline integrity for the Argon run.
2. **Local / LAN GPU Pipeline (`pretrained_model_extractions_url_mode.py` / Qwen 2.5 7B Instruct):**
   - Dispatches inference to an on-premises LAN GPU server running Ollama (`qwen2.5:7b-instruct`) at `http://192.168.1.239:11434`.
   - Engineered for resource-constrained local inference, handling context limitations, rate limits, schema enforcement, and discontinuous text relations.

```
                  +-----------------------------------+
                  |     Raw SEC 10-K Filings (.txt)   |
                  +-----------------------------------+
                                    |
                    [FilingContextExtractor]
              - Hierarchical Paragraph Splitting (<= 200 words)
              - False-Positive Regex Filtering (e.g. wind-down)
              - Overlapping Candidate Windows (800w / 150w overlap)
                                    |
            +-----------------------+-----------------------+
            |                                               |
[run_gemini_batch_standalone.py]     [pretrained_model_extractions_url_mode.py]
  - Google Gemini API (Argon)         - Local Ollama LAN GPU (Qwen 2.5 7B)
  - Preserved Baseline State          - Deterministic Slice-Advancing Pagination
                                      - max_tokens Top-Level Enforcement
                                      - Truncated JSON Stream Recovery
                                      - Character Offset Alignment (CRLF/LF)
                                      - Elliptical / Discontinuous Relations
            |                                               |
            +-----------------------+-----------------------+
                                    |
                  +-----------------------------------+
                  |   Label Studio Merged Predictions |
                  |   (Safe Dictionary In-Place Merge)|
                  +-----------------------------------+
                                    |
                       [push_to_label_studio.py]
                 - REST API Task Matching (CIK / Name)
                 - URL-Safe Company Encoding (& -> %26)
                 - Zero-Duplication Prediction Injection
```

---

## 2. Local GPU Pipeline (`pretrained_model_extractions_url_mode.py`)

### 2.1. Candidate Windowing & The SEC Single-Newline Problem

#### Problem
SEC Form 10-K filings from EDGAR contain dense tables, financial notes, and bulleted risk factors formatted with single line breaks (`\n`) or continuous run-on sentences without double newlines (`\n\n`).
- Initial window splitters relied on `re.split(r"(?:\r?\n){2,}", text)`.
- When encountering single-newline blocks in companies like **Duke Energy** and **Pfizer**, the splitter produced single candidate windows of **20,422 words** (~27,000 tokens) and **14,895 words**.
- Sending 20k-word windows into Ollama caused prompt prefill to overflow VRAM and trigger repeated 300-second read timeouts.

#### Architectural Decision: Hierarchical Subdivision
We replaced the double-newline splitter with a multi-stage hierarchical breakdown:
1. **Raw Paragraphs:** Initially split on `\n\n`.
2. **Line Subdivision:** If a paragraph exceeds `target_unit_size` (set to `window_size // 4` = **200 words**), it is split by single newlines `\r?\n+` (capturing bulleted lists, risk factor headers, and table rows).
3. **Sentence/Clause Boundary Splitting:** Any line still exceeding 200 words is split on sentence/clause punctuation: `(?<=[.!?;])\s+`.
4. **Hard Word Chunking Fallback:** Any remaining unpunctuated run exceeding 200 words is sliced into 200-word segments.
5. **Window Assembly:** Units are packed into sliding windows of $\le 800$ words with a 150-word overlap.

**Result:** Across all 100 filings, maximum candidate window sizes are strictly bounded below 800 words (averaging ~650–700 words), dropping inference latency from $>300$s down to seconds.

---

### 2.2. False-Positive Candidate Keyword Elimination

#### Problem
The candidate filter regex `CLIMATE_REGEX` scans candidate windows for climate relevance before calling the LLM. Several generic financial terms caused false-positive matches:
- **`\bwind\b` vs. `wind-down`:** In Bank of America and Citigroup, FDIC bankruptcy resolution plans frequently discuss *"an orderly wind-down of operations"*. Because `\b` treats `-` as a word boundary, `\bwind\b` matched `wind-down` and pulled in 5,000 characters of banking liquidation legal text.
- **Table of Contents:** Pipe-delimited index rows like `| 35 | SUSTAINABILITY |` pulled in non-disclosure index tables.

#### Architectural Decision: Negative Lookaheads
- Refined the renewable wind regex to:
  $$\verb|\bwind(?!\s*-?\s*down)\b|$$
- The optional `-?` rejects both hyphenated (`wind-down`), spaced hyphen (`wind - down`), and unhyphenated (`wind down`) phrasal verbs, while continuing to match legitimate renewable energy terms (`wind power`, `offshore wind`, `wind generation`, `wind damage`).
- This reduced Citigroup's candidate window count from 34 down to 21, eliminating 13 completely irrelevant windows.

---

### 2.3. Ollama `/v1` Endpoint: The Missing `max_tokens` & 200,000-Character Runaway Loop

#### Problem & Diagnosis
When testing FedEx and Intel with an extended timeout (`--timeout 1200`), the script failed with:
```
JSONDecodeError: Unterminated string starting at: line 2626 column 9 (char 208745)
JSONDecodeError: Expecting property name enclosed in double quotes: line 4970 column 6 (char 198020)
```
- **Root Cause:** The script communicated with Ollama via `http://<host>:11434/v1/chat/completions` (OpenAI format). It passed token limits inside `"options": {"num_predict": 2048}`.
- However, Ollama's `/v1/chat/completions` compatibility layer **only reads top-level `"max_tokens"`**; it completely ignores `"options"`.
- Without `"max_tokens"`, output length was unbounded. On dense passages, Qwen entered an infinite repetition loop, generating **208,745 characters** (over 2,600 lines of JSON) for **14 minutes straight** until Ollama's internal buffer severed the connection mid-string, triggering `JSONDecodeError`.

#### Architectural Decisions
1. **Explicit Top-Level `max_tokens: 2048`:** Added to the request payload to ensure Ollama strictly caps output generation.
2. **Stream Recovery (`_repair_truncated_json`):** If an LLM ever hits its token limit mid-claim, the client intercepts the `JSONDecodeError`, scans backward to the last complete JSON object, appends `]}` to close the array, and recovers all valid claims up to the truncation point rather than discarding the window.
   - *Example:* On FedEx Window 13, this recovered **18 complete climate claims** that were previously discarded.

---

### 2.4. Pagination: Deterministic Text-Slice Advancing & Page Size Optimization

#### Conceptual Problem
When a candidate window contains a high density of disclosures (e.g. 15–20 distinct regulatory requirements or KPI targets), returning all claims in a single API call risks token exhaustion (`max_tokens = 2048`) or grammar repetition loops.

#### Why Prompt-Only Pagination Failed
We tested instructing the model: *"Skip the first 10 claims and return the next claims..."*
- 7B instruction models lack the internal attention scratchpad to accurately count prior claims in a single prompt.
- In live testing, the model repeatedly output duplicate claims (repeating claim #4 as claim #5).

#### Architectural Decision: Deterministic Text-Slice Advancing
Instead of relying on the LLM to count or skip text, Python deterministically manages the spatial progression:
1. **Initial Page:** The LLM is requested to extract up to $N$ claims ($N = \text{page\_size} = 12$):
   `"Analyze this passage. Extract up to 12 distinct claims..."`
2. **If $N$ claims return:** Python locates the exact end position of the last extracted quote in the window text:
   $$\text{advance\_pos} = \text{remaining\_text.find}(\text{last\_quote}) + \text{len}(\text{last\_quote})$$
   $$\text{remaining\_text} = \text{remaining\_text}[\text{advance\_pos}:].\text{lstrip}()$$
3. **Subsequent Slices:** The LLM is queried with only the `remaining_text`.
4. **Natural & Guaranteed Termination:**
   - **Model Signal:** When a page returns $< N$ claims (or empty), the model has exhausted all claims in the slice and the loop terminates.
   - **Strict Progress Assertion:** `len(remaining_text) < prev_len` ensures forward progress is strictly monotonic. If a slice fails to advance, the loop exits safely.
   - **Word Count Depletion:** If `remaining_text` drops below 20 words, the loop terminates.
   - **Elevated Safety Ceiling & Anomaly Alerting:** `max_pages = 20` (permitting up to 240 claims per window) prevents infinite loops. If a pathological passage ever trips this ceiling, the client abandons the anomalous window and immediately reports to the console:
     `ANOMALY: {file} window {window} extracted over {max_pages * page_size} claims. Abandoning, please investigate`

#### Optimal Page Size Estimation & Empirical Benchmarking
To determine the optimal `page_size` that minimizes HTTP roundtrips while preventing token truncation and hallucination, we benchmarked the densest windows in the dataset (ConocoPhillips Window 24 and FedEx Window 13) against the LAN GPU:

| Candidate Window | `page_size` | Latency | Response Size | Claims Extracted | Truncated? | Verbatim Accuracy |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **ConocoPhillips W24** | 10 | 13.3s | 2,807 chars | 7 claims | No | 100% |
| **ConocoPhillips W24** | 15 | 18.5s | 4,002 chars | 10 claims | No | 100% |
| **ConocoPhillips W24** | 20 | 16.2s | 3,450 chars | 10 claims | No | 100% |
| **FedEx W13** | 10 | 7.3s | 1,573 chars | 4 claims | No | 100% |
| **FedEx W13** | 12 | 9.5s | 2,177 chars | 6 claims | No | 100% |
| **FedEx W13** | 15 | 9.5s | 2,177 chars | 6 claims | No | 100% |

**Key Findings:**
1. **Token Budget:** Each extracted claim consumes $\approx 100 \text{--} 130$ output tokens in JSON format (~350–450 characters). At `max_tokens = 2048`, 10–12 claims occupy $\approx 1,200 \text{ tokens}$, leaving a comfortable $40\% \text{ safety buffer}$ ($> 800 \text{ tokens}$) against truncation.
2. **Model Attention Saturation:** On a 7B model, requesting $\ge 20$ claims plateaus at 10 claims in a single forward pass without extracting additional items.
3. **Optimal Operating Point:** Setting `page_size = 12` (or 15) captures up to a dozen claims in a single request, reducing roundtrips by 50% on dense passages while avoiding the risk of hitting the 2,048 token boundary. Normal windows ($< 10$ claims) complete in exactly 1 fetch.

---

### 2.5. Ollama Grammar Sampler Collisions with Embedded Quotes (HTTP 500: Token Repeat Limit Reached)

#### Symptom
Filings containing legal definitions or regulatory cross-references with quotation marks (e.g. BlackRock, Duke Energy) failed with:
```text
HTTPError: 500 Server Error: Internal Server Error for url: http://<host>:11434/v1/chat/completions
Details: {"error":{"message":"prediction aborted, token repeat limit reached","type":"api_error"}}
```

#### Root Cause
1. **Verbatim Quotation of Internal Quotes:** SEC filings frequently contain terms in ASCII quotation marks (e.g. `Corporate Sustainability Due Diligence Directive ("CSDDD")` or `"Regulatory Matters"`).
2. **Grammar Sampler Deadlock:** When Qwen runs under `response_format: {"type": "json_object"}`, Ollama enforces JSON grammar via token masking. When the model outputs an unescaped ASCII straight quote `"` inside a JSON string value (`"quotes": ["... Directive ("CSDDD")`), the grammar engine interprets it as the end of the JSON string and restricts next tokens strictly to delimiters (`,`, `]`, `\n`).
3. **Sampling Collision:** Because the model's forward attention is fixated on continuing the sentence with `CSDDD`, but all alphanumeric tokens are masked out by the JSON grammar, the model becomes trapped in an impossible sampling state and repeatedly proposes invalid tokens.
4. **Repeat Guard Trigger:** Ollama's repeat-detector aborts generation after cycling on the deadlock and returns HTTP 500.

#### Architectural Decisions
1. **Passage Quote Sanitization:** Candidate window passages are sanitized prior to prompt assembly:
   $$\text{clean\_passage} = \text{remaining\_text.replace}('"', '“')$$
   In JSON, typographic quotes (`“`, `”`) are valid UTF-8 prose characters and do not terminate JSON strings or conflict with the grammar sampler.
2. **Transparent Offset Recovery:** The 4-tier string alignment engine in [`find_span_offsets`](file:///c:/Users/ion/git/GreenwashingTriples/greenwashing/src/pretrained_model_extractions_url_mode.py#L80-L95) already normalizes typographic quotes (`“`, `”`) back to ASCII quotes (`"`), ensuring extracted spans match the original 10-K byte-for-byte with 100% character accuracy.
3. **Slice Advancing Normalization:** The advancing pointer normalizes quote styles before computing string offsets to ensure seamless multi-page slicing.

---

### 2.6. Discontinuous / Elliptical Claim Relations

#### Problem
In corporate filings, claims often contain elliptical structures where a core commitment is separated from a caveat or qualification by non-claim text:
> *"We plan to achieve net-zero operations by 2040... subject to commercially viable alternative fuels and regulatory approvals."*

Stitching these with ellipses (`"..."`) breaks verbatim character offset matching in Label Studio.

#### Architectural Decision
1. **Multi-Span Slices:** The prompt instructs Qwen to return discontinuous clauses as separate elements in a `"quotes"` list:
   ```json
   "quotes": [
     "We plan to achieve net-zero operations by 2040",
     "subject to commercially viable alternative fuels and regulatory approvals"
   ]
   ```
2. **Relation Graph Generation:** In `_parse_and_enrich_results`, the client creates an independent Label Studio `labels` span for each clause, then creates directional `relation` objects linking `clause[i]` to `clause[i+1]` with:
   - `direction: "right"`
   - `labels: ["continues_to"]`
   This represents elliptical claims as a linked relation graph in Label Studio without modifying source text.

---

### 2.7. Safe In-Place Dictionary Merge

#### Problem
When using the `--company` filter to re-extract specific filings (e.g. `--company "Chevron, Intel"`), writing the combined `label_studio_annotated_all.json` would overwrite the master file with *only* the filtered tasks, dropping the remaining 98 companies.

#### Architectural Decision
`pretrained_model_extractions_url_mode.py` loads the existing `label_studio_annotated_all.json`, indexes existing tasks into a dictionary keyed by zero-padded 10-digit `cik` (or company name), updates only the newly extracted tasks in-place, and writes back the full merged dataset of 100 tasks.

---

## 3. Label Studio Synchronization (`push_to_label_studio.py`)

### 3.1. Why UI Import Doubles Tasks
In Label Studio Community Edition, clicking "Import" in the Web UI always creates brand-new task rows (turning 100 tasks into 200, 300, etc.). 
- `push_to_label_studio.py` bypasses the UI import mechanism by querying the existing project tasks via `GET /api/projects/{id}/tasks/`.
- It matches tasks by `cik` or `company_name` and uses `POST /api/predictions/` (or `POST /api/annotations/`) directly onto the existing Task ID.

### 3.2. URL Encoding for Ampersands (`&`)
Label Studio serves local text files via `/data/local-files/?d=seed_set/<filename>.txt`.
- Filings with ampersands in their names (`AT&T`, `Deere & Company`, `Johnson & Johnson`, `Merck & Co.`, `Procter & Gamble`) caused HTTP 404 errors in the Label Studio document viewer.
- The unencoded `&` broke the URL query parameter (`?d=...`).
- We updated task payloads and import JSONs to encode `&` as `%26`. All 5 companies now return HTTP 200 in the UI.

---

## 4. Prompt Evolution: Exploratory Pilot Probing (EPP 1 vs. EPP 2)

Following the iterative prompt design methodology described by Zamfirescu-Pereira et al. (2023) (*"Why Johnny Can’t Prompt: How Non-AI Experts Try to Write Prompts"*), the prompt engineering process is formalized as structured Exploratory Pilot Probing (EPP) rounds:

| Feature | EPP 1 (`extraction_prompt_epp_1.txt`) | EPP 2 (`extraction_prompt_epp_2.txt`) |
| :--- | :--- | :--- |
| **Objective** | Broad discovery of corporate climate & sustainability claims. | Rigorous extraction with active detection of "aspirational hedging". |
| **Taxonomy** | 6 categories: Decarbonization, Transition Risk, Physical Risk, Green Financing, Governance, Regulatory Risk. | Same 6 categories with refined operational definitions. |
| **Negative Constraints** | Added exclusion rule blocking generic corporate governance / financial regulations (BHC, FDIC, Dodd-Frank). | Explicit exclusion of non-climate environmental hazards (PFAS, lead cables, chemical spills) unless greenhouse gas linked; min length $\ge 10$ chars. |
| **Contextual Rules** | Baseline schema. | Table element extraction rules: when extracting table values, also capture table headers. |
| **Contiguous Slices** | Mandates verbatim contiguous substrings; prohibits `...` stitching; supports elliptical list. | Same contiguous requirements with explicit multi-span quote formatting rules. |

---

## 5. Summary of Key Configuration Defaults

| Parameter | Default | Purpose |
| :--- | :---: | :--- |
| `--num_ctx` | `8192` | Bounded context buffer to prevent GPU VRAM exhaustion on local hardware. |
| `max_tokens` | `2048` | Top-level generation ceiling passed to `/v1/chat/completions` to halt runaway loops. |
| `--timeout` | `120s` / `300s` | HTTP read timeout per window query. |
| `--retries` | `3` | Exponential backoff retry count ($5\text{s}, 10\text{s}, 20\text{s}$). |
| `target_unit_size` | `200` words | Maximum paragraph length before triggering sentence/clause subdivision. |
| `page_size` | `12` claims | Pagination slice ceiling per window. |

