"""Batch extraction and offset-synchronization pipeline for Label Studio URL-mode tasks.

This script is tailored for Label Studio projects configured with:
    <Text name="text" value="$text" valueType="url" />
where each task in `label_studio_import.json` points to a full SEC Form 10-K `.txt`
file via `/data/local-files/?d=seed_set/<filename>.txt`.

Key Features:
1. Full-Filing Character Offsets: While candidate 800-word windows are sent to Qwen 2.5 7B
   Instruct for inference, all extracted quotes are resolved against the FULL `.txt`
   filing (`raw_text`) so that `value.start` and `value.end` align with the complete
   document loaded by Label Studio's `valueType="url"`.
2. Direct `label_studio_import.json` Augmentation: Preserves the exact `data` and `url`
   fields from `label_studio_import.json` and attaches `annotations` and `predictions`
   to each filing task.
3. `--sync_offsets` Mode: Snaps pre-annotated JSON files (such as
   `label_studio_annotated_seed_set.json`) to the exact character offsets of the local
   `.txt` files on disk before importing into Label Studio.
"""

import argparse
import json
import logging
import re
import time
import urllib.parse
import uuid
from pathlib import Path
from typing import Any

import requests

logger = logging.getLogger("climate_ingest")

DEFAULT_LLM_URL = "http://192.168.1.239:11434/v1/chat/completions"
DEFAULT_MODEL_NAME = "qwen2.5:7b-instruct"

# Robust path discovery for project directories
BASE_PROJECT_DIR = Path(__file__).resolve().parent.parent
DEFAULT_RESOURCES_DIR = BASE_PROJECT_DIR / "resources"
DEFAULT_PROMPT_PATH = DEFAULT_RESOURCES_DIR / "extraction_prompt_round_1.txt"

CLIMATE_REGEX = re.compile(
    r"\b(climate|greenhouse|ghg|carbon|emissions?|decarboni[sz]ation|renewable|"
    r"sustainab(?:le|ility)|esg|energy transition|pfas|extreme weather|"
    r"flood(?:s|ing|wall)?|droughts?|wildfires?|hurricanes?|net[- ]zero|"
    r"scope\s+[123]|clean air act|epa|lead[- ]sheathed|solar|wind(?!\s*-?\s*down))\b",
    re.IGNORECASE,
)


def find_span_offsets(full_text: str, quote: str, hint_start: int = 0) -> tuple[int, int]:
    """Finds exact start and end character offsets of quote within full_text.

    Searches first near `hint_start` (the character offset of the candidate window)
    and falls back to searching the entire filing text using CRLF/LF variations,
    normalized quotes, and whitespace-agnostic regex matching.
    """
    if not quote or not full_text:
        return 0, 0

    clean_quote = quote.strip()

    # 1. Exact match near window hint_start, then full text
    idx = full_text.find(clean_quote, hint_start)
    if idx == -1:
        idx = full_text.find(clean_quote)
    if idx != -1:
        return idx, idx + len(clean_quote)

    # 1b. Exact match with CRLF / LF line endings swapped
    quote_crlf = clean_quote.replace("\r\n", "\n").replace("\n", "\r\n")
    idx = full_text.find(quote_crlf, hint_start)
    if idx == -1:
        idx = full_text.find(quote_crlf)
    if idx != -1:
        return idx, idx + len(quote_crlf)

    # 2. Normalized quotes, apostrophes, and dashes (1-to-1 character length)
    def normalize_str(s: str) -> str:
        s = s.replace("“", '"').replace("”", '"').replace("’", "'").replace("‘", "'")
        s = s.replace("–", "-").replace("—", "-").replace("\u00a0", " ")
        return s

    norm_full = normalize_str(full_text)
    norm_quote = normalize_str(clean_quote)

    idx = norm_full.find(norm_quote, hint_start)
    if idx == -1:
        idx = norm_full.find(norm_quote)
    if idx != -1:
        return idx, idx + len(clean_quote)

    # 3. Whitespace/newline-agnostic regex match on normalized text
    tokens = norm_quote.split()
    if tokens:
        pattern = r"\s+".join(map(re.escape, tokens))
        # Search in window slice first if hint_start is provided
        if hint_start > 0:
            sub_match = re.search(pattern, norm_full[hint_start : hint_start + 15000], flags=re.IGNORECASE)
            if sub_match:
                return hint_start + sub_match.start(), hint_start + sub_match.end()
        match = re.search(pattern, norm_full, flags=re.IGNORECASE)
        if match:
            return match.start(), match.end()

    # 4. Partial prefix + suffix anchor match (only if BOTH prefix and suffix match)
    if len(tokens) >= 8:
        prefix_pat = r"\s+".join(map(re.escape, tokens[:5]))
        suffix_pat = r"\s+".join(map(re.escape, tokens[-5:]))
        p_match = re.search(prefix_pat, norm_full[hint_start:], flags=re.IGNORECASE)
        base_offset = hint_start
        if not p_match and hint_start > 0:
            p_match = re.search(prefix_pat, norm_full, flags=re.IGNORECASE)
            base_offset = 0
        if p_match:
            abs_start = base_offset + p_match.start()
            s_match = re.search(suffix_pat, norm_full[abs_start : abs_start + 5000], flags=re.IGNORECASE)
            if s_match:
                return abs_start, abs_start + s_match.end()

    return 0, 0


class FilingContextExtractor:
    """Extracts candidate climate-relevant context windows and their char offsets."""

    def __init__(self, window_size: int = 800, window_overlap: int = 150) -> None:
        self.window_size = window_size
        self.window_overlap = window_overlap

    def get_candidate_windows_with_offsets(self, text: str) -> list[tuple[int, str]]:
        """Splits filing text into overlapping windows and tracks start char offset."""
        raw_paras = [p.strip() for p in re.split(r"(?:\r?\n){2,}", text) if p.strip()]
        units: list[str] = []
        target_unit_size = max(100, self.window_size // 4)

        for p in raw_paras:
            p_words = p.split()
            if len(p_words) <= target_unit_size:
                units.append(p)
                continue

            # For oversized paragraphs (e.g. dense SEC tables, bulleted risk factor lists),
            # subdivide hierarchically: first by single newlines, then by sentences/clauses,
            # and finally word chunks if any single run still exceeds target_unit_size.
            lines = [line.strip() for line in re.split(r"\r?\n+", p) if line.strip()]
            line_units: list[str] = []
            for line in lines:
                if len(line.split()) <= target_unit_size:
                    line_units.append(line)
                else:
                    sents = [s.strip() for s in re.split(r"(?<=[.!?;])\s+", line) if s.strip()]
                    for s in sents:
                        s_words = s.split()
                        if len(s_words) <= target_unit_size:
                            line_units.append(s)
                        else:
                            for i in range(0, len(s_words), target_unit_size):
                                line_units.append(" ".join(s_words[i : i + target_unit_size]))

            curr: list[str] = []
            curr_len = 0
            for u in line_units:
                u_len = len(u.split())
                if curr and curr_len + u_len > target_unit_size:
                    units.append("\n".join(curr))
                    curr = []
                    curr_len = 0
                curr.append(u)
                curr_len += u_len
            if curr:
                units.append("\n".join(curr))

        windows: list[tuple[int, str]] = []
        current_window: list[str] = []
        current_len = 0
        last_hint = 0

        for u in units:
            u_len = len(u.split())
            if current_window and current_len + u_len > self.window_size:
                chunk = "\n\n".join(current_window)
                if CLIMATE_REGEX.search(chunk):
                    first_anchor = current_window[0][:100]
                    hint_idx = text.find(first_anchor, last_hint)
                    if hint_idx == -1:
                        hint_idx = max(0, text.find(first_anchor))
                    if hint_idx > 0:
                        last_hint = hint_idx
                    windows.append((hint_idx, chunk))
                while current_window and current_len > self.window_overlap:
                    removed = current_window.pop(0)
                    current_len -= len(removed.split())

            current_window.append(u)
            current_len += u_len

        if current_window:
            chunk = "\n\n".join(current_window)
            if CLIMATE_REGEX.search(chunk):
                first_anchor = current_window[0][:100]
                hint_idx = text.find(first_anchor, last_hint)
                if hint_idx == -1:
                    hint_idx = max(0, text.find(first_anchor))
                windows.append((hint_idx, chunk))

        return windows


class RemoteLLMClient:
    """Client for dispatching inference tasks to remote LAN GPU server."""

    def __init__(
        self,
        endpoint_url: str,
        model_name: str,
        extraction_prompt: str = "",
        timeout: int = 300,
        max_retries: int = 3,
        retry_delay: float = 5.0,
        num_ctx: int = 8192,
    ) -> None:
        self.endpoint_url = endpoint_url
        self.model_name = model_name
        self.extraction_prompt = extraction_prompt
        self.timeout = timeout
        self.max_retries = max_retries
        self.retry_delay = retry_delay
        self.num_ctx = num_ctx

    def extract_claims_from_chunk(
        self,
        window_text: str,
        full_filing_text: str,
        hint_start: int = 0,
        page_size: int = 12,
        max_pages: int = 20,
        file_label: str = "",
        window_idx: int | str = "",
    ) -> list[dict[str, Any]]:
        """Queries Qwen 2.5 7B Instruct using deterministic slice-advancing pagination."""
        system_prompt = (
            f"""{self.extraction_prompt}\n
TAXONOMY:
- Decarbonization: Emissions targets (Scope 1/2/3), Net Zero goals, renewable energy sourcing, carbon footprint reductions.
- Transition Risk: Market risks, carbon pricing, stranded assets, shifting consumer demand, and risks or caveats that climate/ESG targets may not be achieved.
- Physical Risk: Severe weather, flooding, hurricanes, droughts, wildfires, extreme heat, or water scarcity impacting facilities, operations, or supply chains.
- Green Financing: Green bonds, sustainability-linked loans, renewable energy project financing/VIEs, clean energy tax credits, and climate capex commitments.
- Governance: Board/committee oversight of climate risk, executive compensation tied to climate/ESG metrics, and third-party assurance or SEC materiality disclaimers for sustainability reports.
- Regulatory Risk: Compliance with climate and GHG regulations, mandatory climate disclosure rules (e.g., SEC, EU CSRD, California climate laws), Clean Air Act GHG rules, and EPA emissions guidelines.

CONTEXTUAL RULES:
- When extracting table elements |value|value| also extract the table header so numerical columns retain their labels and units.

CONTIGUOUS SLICES ONLY:
- Never stitch non-adjacent sentences with '...' into a single quote.
- When consecutive sentences in the same paragraph address the same climate claim or risk, extract them together as a single unbroken quote.
- For discontinuous or elliptical claims (where a claim and its qualification/caveat are separated by unrelated intermediate text), split each contiguous piece into sequential elements in the 'quotes' list.

EXCLUSION RULES (STRUCTURAL):
- Do not extract text with less than 10 characters or placeholder words such as None or N/A."""
            "### OUTPUT JSON SCHEMA:\n"
            "{\n"
            '  "claims": [\n'
            "    {\n"
            '      "claim_type": "Decarbonization | Transition Risk | Physical Risk | Green Financing | Governance | Regulatory Risk",\n'
            '      "quotes": [\n'
            '        "First verbatim continuous clause",\n'
            '        "Second verbatim continuous clause (continuation, if applicable)"\n'
            '      ],\n'
            '      "source_section": "Item or Note name where this disclosure appears",\n'
            '      "metrics": "Specific metrics, dollar figures, or GW/MW targets mentioned (or None)",\n'
            '      "greenwashing_flags": "Specific analysis of ambiguity, hedging, lack of assurance, or caveats (or None)"\n'
            "    }\n"
            "  ]\n"
            "}\n\n"
            'If no distinct environmental or climate claims exist in the passage, return: {"claims": []}'
        )

        all_enriched_results: list[dict[str, Any]] = []
        remaining_text = window_text
        page = 1

        while len(remaining_text.split()) > 20:
            if max_pages is not None and page > max_pages:
                limit_claims = max_pages * page_size
                fname = file_label or "filing"
                w_str = str(window_idx) if window_idx else "current"
                anomaly_msg = f"ANOMALY: {fname} window {w_str} extracted over {limit_claims} claims. Abandoning, please investigate"
                print(f"\n{anomaly_msg}", flush=True)
                logger.warning(anomaly_msg)
                return []

            prev_len = len(remaining_text)

            # Sanitize ASCII straight quotes to unicode typographic quotes in prompt passage.
            # This prevents Ollama's JSON grammar sampler from deadlocking and triggering
            # "prediction aborted, token repeat limit reached" when the LLM quotes text containing quotes.
            # find_span_offsets already normalizes “ and ” back to " when mapping to the raw filing.
            clean_passage = remaining_text.replace('"', '“')

            user_prompt = (
                f"Analyze this SEC filing passage. Extract up to {page_size} distinct claims from the text. "
                f"Return only those claims (maximum {page_size}).\n\n"
                f"Passage:\n{clean_passage}"
            )

            payload = {
                "model": self.model_name,
                "keep_alive": "2h",
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                "temperature": 0.0,
                "response_format": {"type": "json_object"},
                "stream": False,
                "max_tokens": 2048,
                "options": {
                    "num_ctx": self.num_ctx,
                    "num_predict": 2048,
                    "temperature": 0.0,
                    "top_p": 0.1,
                },
            }

            page_data: dict[str, Any] = {}
            for attempt in range(1, self.max_retries + 1):
                try:
                    response = requests.post(self.endpoint_url, json=payload, timeout=self.timeout)
                    response.raise_for_status()
                    raw_content = response.json()["choices"][0]["message"]["content"]
                    try:
                        page_data = json.loads(raw_content)
                    except json.JSONDecodeError:
                        page_data = self._repair_truncated_json(raw_content)
                    break
                except Exception as err:
                    err_msg = str(err)
                    if hasattr(err, "response") and getattr(err, "response", None) is not None and getattr(err.response, "text", None):
                        err_msg = f"{err} | Details: {err.response.text.strip()}"

                    if attempt < self.max_retries:
                        wait_time = self.retry_delay * (2 ** (attempt - 1))
                        logger.warning(
                            "Window extraction attempt %d/%d failed with %s: %s. Retrying in %.1fs...",
                            attempt,
                            self.max_retries,
                            type(err).__name__,
                            err_msg,
                            wait_time,
                        )
                        time.sleep(wait_time)
                    else:
                        logger.error(
                            "LLM extraction failed after %d attempts for window slice: %s",
                            self.max_retries,
                            err_msg,
                        )
                        page_data = {"claims": []}

            raw_claims = page_data.get("claims", []) if isinstance(page_data, dict) else []
            if not raw_claims:
                break

            enriched_page = self._parse_and_enrich_results(page_data, full_filing_text, hint_start)
            all_enriched_results.extend(enriched_page)

            # If fewer than page_size claims were returned, this was the final page
            if len(raw_claims) < page_size:
                break

            # Deterministically advance past the last extracted quote
            last_quote = None
            for c in reversed(raw_claims):
                q = c.get("quotes") or c.get("quote") or []
                if isinstance(q, list) and q:
                    last_quote = q[-1]
                    break
                elif isinstance(q, str) and q:
                    last_quote = q
                    break

            if last_quote:
                q_clean = last_quote.strip()
                # Normalize quote styles so finding works regardless of straight/curly quotes
                q_norm = q_clean.replace("“", '"').replace("”", '"')
                rem_norm = remaining_text.replace("“", '"').replace("”", '"')
                idx = rem_norm.find(q_norm)
                if idx == -1:
                    idx = rem_norm.find(q_norm[:30])
                if idx != -1:
                    advance_pos = idx + len(q_norm)
                    remaining_text = remaining_text[advance_pos:].lstrip()
                else:
                    break
            else:
                break

            # Strict progress check: ensure the remaining passage strictly shrank
            if len(remaining_text) >= prev_len:
                logger.debug("Slice pagination made no forward progress; exiting loop.")
                break

            page += 1

        return all_enriched_results

    def _repair_truncated_json(self, raw: str) -> dict[str, Any]:
        """Recovers complete claims from an incomplete or truncated JSON string."""
        raw = raw.strip()
        last_brace = raw.rfind("}")
        while last_brace > 0:
            candidate = raw[:last_brace + 1]
            for suffix in ["]}", "}", "]"]:
                try:
                    parsed = json.loads(candidate + suffix)
                    if isinstance(parsed, dict) and "claims" in parsed:
                        logger.info("Successfully recovered %d complete claim(s) from truncated JSON.", len(parsed["claims"]))
                        return parsed
                except Exception:
                    pass
            last_brace = raw.rfind("}", 0, last_brace)

        claims = []
        pattern = re.compile(r'\{\s*"claim_type":\s*"[^"]+"[^}]*\}', re.DOTALL)
        for m in pattern.finditer(raw):
            try:
                claims.append(json.loads(m.group()))
            except Exception:
                pass
        if claims:
            logger.info("Extracted %d claim(s) via regex recovery from truncated JSON.", len(claims))
        return {"claims": claims}

    def _parse_and_enrich_results(
        self,
        data: Any,
        full_filing_text: str,
        hint_start: int = 0,
    ) -> list[dict[str, Any]]:
        """Enriches model output with global character offsets, supporting multi-span linked relations."""
        if not data:
            return []

        enriched_results: list[dict[str, Any]] = []

        # 1. Primary path: Structured "claims" schema with multi-span / relations support
        if isinstance(data, dict) and "claims" in data and isinstance(data["claims"], list):
            for claim in data["claims"]:
                if not isinstance(claim, dict):
                    continue

                raw_quotes = claim.get("quotes") or claim.get("quote") or claim.get("text") or []
                if isinstance(raw_quotes, str):
                    raw_quotes = [s.strip() for s in re.split(r"\s*(?:\.{3,}|…|\[\.\.\.\])\s*", raw_quotes) if s.strip()]

                raw_labels = claim.get("claim_type") or claim.get("labels") or ["Decarbonization"]
                if isinstance(raw_labels, str):
                    labels = [l.strip() for l in raw_labels.split("|") if l.strip()]
                elif isinstance(raw_labels, list):
                    labels = [sub.strip() for l in raw_labels for sub in str(l).split("|") if sub.strip()]
                else:
                    labels = ["Decarbonization"]

                region_spans: list[tuple[str, int, int, str]] = []

                for q in raw_quotes:
                    clean_q = str(q).strip()
                    if not clean_q:
                        continue
                    s, e = find_span_offsets(full_filing_text, clean_q, hint_start=hint_start)
                    if s == 0 and e == 0 and clean_q not in full_filing_text:
                        continue

                    exact_text = full_filing_text[s:e] if e > s else clean_q
                    seg_id = uuid.uuid4().hex[:8]
                    region_spans.append((seg_id, s, e, exact_text))

                    enriched_results.append({
                        "id": seg_id,
                        "from_name": "claim_type",
                        "to_name": "text",
                        "type": "labels",
                        "value": {
                            "start": s,
                            "end": e,
                            "text": exact_text,
                            "labels": labels,
                        },
                    })

                if not region_spans:
                    continue

                primary_id, p_start, p_end, _ = region_spans[0]

                # Link secondary continuation segments back to primary head region via continuation_of relation
                for cont_id, _, _, _ in region_spans[1:]:
                    enriched_results.append({
                        "from_id": cont_id,
                        "to_id": primary_id,
                        "type": "relation",
                        "direction": "right",
                        "labels": ["continuation_of"],
                    })

                # Attach metadata TextAreas to primary head region
                for field_name in ("source_section", "metrics", "greenwashing_flags"):
                    val_text = claim.get(field_name, "None")
                    text_list = val_text if isinstance(val_text, list) else [str(val_text)]
                    enriched_results.append({
                        "id": primary_id,
                        "from_name": field_name,
                        "to_name": "text",
                        "type": "textarea",
                        "value": {
                            "start": p_start,
                            "end": p_end,
                            "text": text_list,
                        },
                    })

            return enriched_results

        # 2. Backward compatibility fallback: raw Label Studio format
        raw_items: list[dict[str, Any]] = []
        if isinstance(data, dict):
            if "predictions" in data and isinstance(data["predictions"], list):
                for pred in data["predictions"]:
                    if isinstance(pred, dict) and isinstance(pred.get("result"), list):
                        raw_items.extend(pred["result"])
                    elif isinstance(pred, dict):
                        raw_items.append(pred)
            elif "result" in data and isinstance(data["result"], list):
                raw_items = data["result"]
            else:
                for val in data.values():
                    if isinstance(val, list):
                        raw_items.extend(val)
        elif isinstance(data, list):
            raw_items = data

        current_id: str | None = None
        current_span: tuple[int, int, str] | None = None

        for item in raw_items:
            if not isinstance(item, dict):
                continue
            from_name = item.get("from_name", "claim_type")
            to_name = item.get("to_name", "text")
            tag_type = item.get("type", "labels")
            val = item.get("value", {})

            if tag_type == "labels":
                current_id = uuid.uuid4().hex[:8]
                quote = val.get("text", "")
                start, end = find_span_offsets(full_filing_text, quote, hint_start=hint_start)
                exact_text = full_filing_text[start:end] if end > start else quote
                current_span = (start, end, exact_text)

                raw_labels = val.get("labels", ["Decarbonization"])
                if isinstance(raw_labels, str):
                    labels = [l.strip() for l in raw_labels.split("|") if l.strip()]
                elif isinstance(raw_labels, list):
                    labels = [
                        sub.strip()
                        for l in raw_labels
                        for sub in str(l).split("|")
                        if sub.strip()
                    ]
                else:
                    labels = ["Decarbonization"]

                enriched_results.append({
                    "id": current_id,
                    "from_name": from_name,
                    "to_name": to_name,
                    "type": "labels",
                    "value": {
                        "start": start,
                        "end": end,
                        "text": exact_text,
                        "labels": labels,
                    },
                })
            elif tag_type == "textarea":
                region_id = current_id or uuid.uuid4().hex[:8]
                raw_t = val.get("text", [])
                text_list = raw_t if isinstance(raw_t, list) else [str(raw_t)]
                res_val: dict[str, Any] = {"text": text_list}
                if current_span:
                    res_val["start"] = current_span[0]
                    res_val["end"] = current_span[1]

                enriched_results.append({
                    "id": region_id,
                    "from_name": from_name,
                    "to_name": to_name,
                    "type": "textarea",
                    "value": res_val,
                })
            elif tag_type == "relation":
                enriched_results.append(item)

        return enriched_results


def resolve_local_txt_path(task: dict[str, Any], filings_dir: Path) -> Path | None:
    """Resolves the local .txt file path corresponding to a Label Studio import task."""
    data_text = task.get("data", {}).get("text", "")
    if "?d=" in data_text:
        rel_part = urllib.parse.unquote(data_text.split("?d=")[-1])
        fname = Path(rel_part).name
        candidate = filings_dir / fname
        if candidate.exists():
            return candidate
    url_field = task.get("url", "")
    if url_field:
        fname = Path(urllib.parse.unquote(url_field)).name
        candidate = filings_dir / fname
        if candidate.exists():
            return candidate
    return None


def sync_offsets_in_json(
    annotated_json_path: str | Path,
    filings_dir: str | Path,
    output_json_path: str | Path,
) -> None:
    """Snaps all (start, end) character offsets in an annotated JSON file to the exact local .txt files."""
    in_file = Path(annotated_json_path)
    f_dir = Path(filings_dir)
    out_file = Path(output_json_path)

    with open(in_file, "r", encoding="utf-8") as f:
        tasks = json.load(f)

    synced_count = 0
    for task in tasks:
        txt_path = resolve_local_txt_path(task, f_dir)
        if not txt_path or not txt_path.exists():
            continue
        full_text = txt_path.read_bytes().decode("utf-8", errors="ignore")

        for key in ("annotations", "predictions"):
            for entry in task.get(key, []):
                results = entry.get("result", [])
                span_map: dict[str, tuple[int, int, str]] = {}
                for r in results:
                    if r.get("type") == "labels":
                        rid = r.get("id", "")
                        quote = r.get("value", {}).get("text", "")
                        s, e = find_span_offsets(full_text, quote)
                        exact_slice = full_text[s:e] if e > s else quote
                        r["value"]["start"] = s
                        r["value"]["end"] = e
                        r["value"]["text"] = exact_slice
                        span_map[rid] = (s, e, exact_slice)
                        synced_count += 1
                for r in results:
                    if r.get("type") == "textarea":
                        rid = r.get("id", "")
                        if rid in span_map:
                            r["value"]["start"] = span_map[rid][0]
                            r["value"]["end"] = span_map[rid][1]

    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(tasks, f, indent=2)
    print(f"Synced {synced_count} claim spans against local .txt files -> {out_file}")


def _task_merge_key(task: dict) -> str:
    """Resolve a deterministic filing-level merge key for multi-year corpora."""
    data = task.get("data", {}) if isinstance(task, dict) else {}
    if not isinstance(data, dict):
        data = {}

    for acc_field in ("accession", "accession_number", "accession_no"):
        acc_val = str(data.get(acc_field) or "").strip()
        if acc_val:
            return acc_val

    filename = str(data.get("filename") or data.get("file_name") or "").strip()
    if filename:
        return filename

    cik_raw = str(data.get("cik") or "").strip()
    cik = cik_raw.zfill(10) if cik_raw else ""
    filing_period = str(data.get("filing_period") or "").strip()
    if filing_period:
        base = cik or str(data.get("company_name") or "").strip()
        if base:
            return f"{base}::{filing_period}"
        return filing_period

    task_id = task.get("id") if isinstance(task, dict) else None
    if task_id is not None and str(task_id).strip() != "":
        return str(task_id).strip()

    return cik or str(data.get("company_name") or "").strip()


def run_url_mode_batch(
    import_json_path: str | Path,
    filings_dir: str | Path,
    output_dir: str | Path | None = None,
    extraction_prompt_path: str | Path = DEFAULT_PROMPT_PATH,
    remote_ip: str = "192.168.1.239",
    remote_port: int = 11434,
    model_name: str = DEFAULT_MODEL_NAME,
    limit: int | None = None,
    company_filter: str = "",
    resume: bool = False,
    timeout: int = 300,
    max_retries: int = 3,
    retry_delay: float = 5.0,
    num_ctx: int = 8192,
) -> None:
    """Runs Qwen extraction over tasks in label_studio_import.json and saves URL-mode JSONs."""
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")

    # Resolve extraction prompt path robustly
    p_path = Path(extraction_prompt_path)
    if not p_path.exists():
        candidate = DEFAULT_RESOURCES_DIR / p_path.name
        if candidate.exists():
            p_path = candidate
    with open(p_path, "r", encoding="utf-8") as f:
        extraction_prompt = f.read()

    # Determine round tag from prompt path, e.g. '_'.join(stem.split('_')[-2:]) -> 'round_1' or 'round_2'
    prompt_stem = p_path.stem
    round_parts = prompt_stem.split("_")
    round_tag = "_".join(round_parts[-2:]) if len(round_parts) >= 2 else prompt_stem

    # Set output directory, appending round tag if default is used
    if output_dir:
        out_dir = Path(output_dir)
    else:
        f_path = Path(filings_dir)
        if f_path.parent != Path("."):
            out_dir = f_path.parent / f"seed_set_annotations_{round_tag}"
        else:
            out_dir = Path(f"seed_set_annotations_{round_tag}")
    out_dir.mkdir(parents=True, exist_ok=True)

    tagged_model_version = f"{model_name}-{round_tag}" if round_tag else model_name

    f_dir = Path(filings_dir)
    in_json = Path(import_json_path)
    if not in_json.exists():
        if (f_dir / in_json.name).exists():
            in_json = f_dir / in_json.name

    with open(in_json, "r", encoding="utf-8") as f:
        tasks = json.load(f)

    if company_filter:
        filters = [c.strip().lower() for c in company_filter.split(",") if c.strip()]
        tasks = [
            t for t in tasks
            if any(f in t.get("data", {}).get("company_name", "").lower() for f in filters)
        ]
        print(f"Filtered to {len(tasks)} tasks matching '{company_filter}'.")

    if limit and limit > 0:
        tasks = tasks[:limit]
        print(f"Limited execution to first {len(tasks)} tasks.")

    endpoint = f"http://{remote_ip}:{remote_port}/v1/chat/completions"
    extractor = FilingContextExtractor()
    client = RemoteLLMClient(
        endpoint_url=endpoint,
        model_name=model_name,
        extraction_prompt=extraction_prompt,
        timeout=timeout,
        max_retries=max_retries,
        retry_delay=retry_delay,
        num_ctx=num_ctx,
    )

    print(f"\n====================================================================")
    print(f"Starting Qwen extraction: {len(tasks)} filing(s)")
    print(f"Endpoint: {endpoint} | Model: {model_name} (Version Tag: {tagged_model_version})")
    print(f"Prompt: {p_path} (Tag: {round_tag})")
    print(f"Settings: num_ctx={num_ctx}, timeout={timeout}s, max_retries={max_retries}")
    print(f"Filings Dir: {f_dir} | Output: {out_dir}")
    print(f"====================================================================\n", flush=True)

    updated_tasks: list[dict[str, Any]] = []

    for idx, task in enumerate(tasks, start=1):
        company_name = task.get("data", {}).get("company_name", "UNKNOWN")
        txt_path = resolve_local_txt_path(task, f_dir)
        if not txt_path or not txt_path.exists():
            print(f"[{idx}/{len(tasks)}] WARNING: Local .txt file not found for {company_name}", flush=True)
            updated_tasks.append(task)
            continue

        per_company_file = out_dir / f"{txt_path.stem}.json"
        if resume and per_company_file.exists():
            print(f"[{idx}/{len(tasks)}] [RESUME] Skipping already processed {company_name} ({per_company_file.name})", flush=True)
            with open(per_company_file, "r", encoding="utf-8") as pf:
                cached = json.load(pf)
                updated_tasks.extend(cached if isinstance(cached, list) else [cached])
            continue

        full_text = txt_path.read_bytes().decode("utf-8", errors="ignore")
        windows = extractor.get_candidate_windows_with_offsets(full_text)
        print(f"[{idx}/{len(tasks)}] Processing {company_name} ({len(windows)} candidate windows)...", flush=True)

        filing_results: list[dict[str, Any]] = []

        for w_idx, (hint_start, w_text) in enumerate(windows, start=1):
            print(f"       Window {w_idx}/{len(windows)}...", end="\r", flush=True)
            res = client.extract_claims_from_chunk(
                w_text,
                full_text,
                hint_start=hint_start,
                file_label=txt_path.name,
                window_idx=w_idx,
            )
            filing_results.extend(res)

        print(" " * 40, end="\r", flush=True)

        task_copy = json.loads(json.dumps(task))
        task_copy["predictions"] = [
            {
                "model_version": tagged_model_version,
                "score": 1.0,
                "result": filing_results,
            }
        ]
        task_copy["annotations"] = [{"result": filing_results}]

        # Count regions and relations for display
        num_labels = sum(1 for r in filing_results if r.get("type") == "labels")
        num_rels = sum(1 for r in filing_results if r.get("type") == "relation")
        print(f"       -> Extracted {num_labels} quote span(s), {num_rels} continuation relation(s). Saved to {per_company_file.name}", flush=True)

        with open(per_company_file, "w", encoding="utf-8") as pf:
            json.dump([task_copy], pf, indent=2)

        updated_tasks.append(task_copy)

    combined_out = out_dir / "label_studio_annotated_all.json"
    if combined_out.exists():
        try:
            with open(combined_out, "r", encoding="utf-8") as cf:
                existing_combined = json.load(cf)
            combined_dict = {}
            for t in existing_combined:
                combined_dict[_task_merge_key(t)] = t
            for t in updated_tasks:
                combined_dict[_task_merge_key(t)] = t
            final_combined = list(combined_dict.values())
        except Exception as e:
            logger.warning("Could not merge into existing combined file (%s), using updated tasks: %s", combined_out, e)
            final_combined = updated_tasks
    else:
        final_combined = updated_tasks

    with open(combined_out, "w", encoding="utf-8") as cf:
        json.dump(final_combined, cf, indent=2)
    print(f"\nSuccessfully wrote {len(final_combined)} tasks (merged) to {combined_out.resolve()}", flush=True)

def main():
    parser = argparse.ArgumentParser(description="Label Studio URL-Mode Climate Claims Extractor")
    parser.add_argument("--import_json", type=str, default="label_studio_import.json", help="Path to label_studio_import.json")
    parser.add_argument("--filings_dir", type=str, required=True, help="Path to seed_set directory containing .txt files")
    parser.add_argument("--output_dir", type=str, default=None, help="Output directory (defaults to seed_set_annotations_<round_tag>)")
    parser.add_argument("--extraction_prompt_path", type=str, default=str(DEFAULT_PROMPT_PATH), help="Path to extraction prompt text")
    parser.add_argument("--host", type=str, default="192.168.1.239", help="Remote GPU host IP")
    parser.add_argument("--port", type=int, default=11434, help="Remote server port")
    parser.add_argument("--model", type=str, default=DEFAULT_MODEL_NAME, help="Model name")
    parser.add_argument("--limit", type=int, default=None, help="Limit to first N filings")
    parser.add_argument("--company", type=str, default="", help="Filter tasks by company name substring")
    parser.add_argument("--resume", action="store_true", help="Skip already processed per-company files")
    parser.add_argument("--sync_offsets", type=str, default="", help="Path to pre-annotated JSON to snap offsets against local .txt files")
    parser.add_argument("--timeout", type=int, default=300, help="HTTP request timeout in seconds (default: 300)")
    parser.add_argument("--retries", type=int, default=3, help="Max retry attempts per window on failure/timeout (default: 3)")
    parser.add_argument("--retry_delay", type=float, default=5.0, help="Initial delay in seconds between retries (default: 5.0)")
    parser.add_argument("--num_ctx", type=int, default=8192, help="Ollama context window size (default: 8192)")

    args = parser.parse_args()
    if args.sync_offsets:
        target_out = args.output_dir or "seed_set_annotations_synced"
        sync_offsets_in_json(
            annotated_json_path=args.sync_offsets,
            filings_dir=args.filings_dir,
            output_json_path=Path(target_out) / "label_studio_synced_import.json",
        )
    else:
        run_url_mode_batch(
            import_json_path=args.import_json,
            filings_dir=args.filings_dir,
            output_dir=args.output_dir,
            extraction_prompt_path=args.extraction_prompt_path,
            remote_ip=args.host,
            remote_port=args.port,
            model_name=args.model,
            limit=args.limit,
            company_filter=args.company,
            resume=args.resume,
            timeout=args.timeout,
            max_retries=args.retries,
            retry_delay=args.retry_delay,
            num_ctx=args.num_ctx,
        )

if __name__ == "__main__":
    main()