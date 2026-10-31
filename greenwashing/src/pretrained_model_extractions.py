"""Batch extraction pipeline for SEC Form 10-K / 10-Q climate and greenwashing claims.

This module scans cleaned Form 10-K / 10-Q filings, identifies relevant candidate
passages referencing climate risk, emissions, and sustainability disclosures,
and queries a remote local LLM endpoint (Qwen 2.5 7B Instruct) over LAN to
extract structured empirical claims and greenwashing indicators directly in
Label Studio JSON prediction format.
"""

import argparse
import json
import logging
import re
import uuid
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import requests

from logging_config import setup_logging

logger = logging.getLogger("climate_ingest")

# Default network configuration for remote GPU host
DEFAULT_LLM_URL = "http://192.168.1.239:11434/v1/chat/completions"  # Adjust IP/Port as needed
DEFAULT_MODEL_NAME = "qwen2.5:7b-instruct"

# Target extraction keywords for pre-filtering context windows
# Expanded regex covering inflections, scopes, extreme weather, and EPA/environmental liabilities
CLIMATE_REGEX = re.compile(
    r"\b(climate|greenhouse|ghg|carbon|emissions?|decarboni[sz]ation|renewable|"
    r"sustainab(?:le|ility)|esg|energy transition|pfas|extreme weather|"
    r"flood(?:s|ing|wall)?|droughts?|wildfires?|hurricanes?|net[- ]zero|"
    r"scope\s+[123]|clean air act|epa|lead[- ]sheathed|solar|wind)\b",
    re.IGNORECASE,
)


# Label Studio XML project configuration template
DEFAULT_LABEL_STUDIO_CONFIG = """<View>
  <Header value="SEC Filing Excerpt" />
  <View style="display: flex; gap: 16px; margin-bottom: 8px; font-weight: bold;">
    <Text name="company_name" value="Company: $company_name" />
    <Text name="cik" value="CIK: $cik" />
    <Text name="filing_period" value="Period: $filing_period" />
  </View>
  
  <Text name="text" value="$text" valueType="url"/>
  
  <Header value="Climate / Greenwashing Claims" />
  <Labels name="claim_type" toName="text">
    <Label value="Decarbonization" background="#27ae60"/>
    <Label value="Transition Risk" background="#e67e22"/>
    <Label value="Physical Risk" background="#e74c3c"/>
    <Label value="Green Financing" background="#2980b9"/>
    <Label value="Governance" background="#8e44ad"/>
    <Label value="Regulatory Risk" background="#d35400"/>
  </Labels>

  <Relations>
    <Relation value="continuation_of" />
  </Relations>

  <Header value="Claim Annotation Details" />
  <TextArea name="source_section" toName="text" perRegion="true" placeholder="Filing Item / Section..." />
  <TextArea name="metrics" toName="text" perRegion="true" placeholder="Quantitative metrics / targets..." />
  <TextArea name="greenwashing_flags" toName="text" perRegion="true" placeholder="Greenwashing flags / caveats..." />
</View>
"""


@dataclass
class ClimateClaim:
    """Structured representation of an extracted corporate climate claim.

    Attributes:
        company_name: Conformed registrant name.
        cik: Central Index Key.
        filing_period: Reporting period end date.
        source_section: Document section or item where disclosure appears.
        claim_type: Category (e.g., Target, Physical Risk, Transition Risk, Financing, Governance).
        raw_text: Verbatim excerpt from the filing.
        metrics: Quantitative data or milestones stated (if any).
        greenwashing_flags: Specific vagueness, lack of assurance, or timeline hedging noted.
    """

    company_name: str
    cik: str
    filing_period: str
    source_section: str
    claim_type: str
    raw_text: str
    metrics: str
    greenwashing_flags: str


def find_span_offsets(passage: str, quote: str) -> tuple[int, int]:
    """Finds exact start and end character offsets of quote within passage."""
    if not quote or not passage:
        return 0, 0

    clean_quote = quote.strip()

    # 1. Exact match
    idx = passage.find(clean_quote)
    if idx != -1:
        return idx, idx + len(clean_quote)

    # 1b. Exact match with CRLF / LF line endings swapped
    quote_crlf = clean_quote.replace("\r\n", "\n").replace("\n", "\r\n")
    idx = passage.find(quote_crlf)
    if idx != -1:
        return idx, idx + len(quote_crlf)

    # 2. Normalized quotes, apostrophes, and dashes (1-to-1 character replacement)
    def normalize_str(s: str) -> str:
        s = s.replace("“", '"').replace("”", '"').replace("’", "'").replace("‘", "'")
        s = s.replace("–", "-").replace("—", "-").replace("\u00a0", " ")
        return s

    norm_passage = normalize_str(passage)
    norm_quote = normalize_str(clean_quote)
    idx = norm_passage.find(norm_quote)
    if idx != -1:
        return idx, idx + len(clean_quote)

    # 3. Whitespace/newline-agnostic regex match on normalized strings
    tokens = norm_quote.split()
    if tokens:
        pattern = r"\s+".join(map(re.escape, tokens))
        match = re.search(pattern, norm_passage, flags=re.IGNORECASE)
        if match:
            return match.start(), match.end()

    # 4. Partial prefix and suffix match on normalized strings (only if BOTH match)
    if len(tokens) >= 8:
        prefix_pat = r"\s+".join(map(re.escape, tokens[:5]))
        suffix_pat = r"\s+".join(map(re.escape, tokens[-5:]))
        p_match = re.search(prefix_pat, norm_passage, flags=re.IGNORECASE)
        if p_match:
            s_match = re.search(suffix_pat, norm_passage[p_match.start() : p_match.start() + 5000], flags=re.IGNORECASE)
            if s_match:
                return p_match.start(), p_match.start() + s_match.end()

    return 0, 0

class FilingContextExtractor:
    """Extracts candidate climate-relevant context windows from cleaned filings."""

    def __init__(self, window_size: int = 800, window_overlap: int = 150) -> None:
        """Initializes the context extractor.

        Args:
            window_size: Approximate token/word count for context chunk.
            window_overlap: Word overlap between consecutive windows.
        """
        self.window_size = window_size
        self.window_overlap = window_overlap

    def parse_metadata(self, text: str) -> dict[str, str]:
        """Extracts the provenance header metadata block from the filing text.

        Args:
            text: Full raw text of the cleaned filing.

        Returns:
            Dict containing name, cik, form, and period_end.
        """
        meta = {"name": "UNKNOWN", "cik": "UNKNOWN", "form": "UNKNOWN", "period_end": "UNKNOWN"}
        header_match = re.search(
            r"={20,}\r?\n"
            r"SEC FILING METADATA\r?\n"
            r"Registrant Name :\s*(?P<name>.*?)\r?\n"
            r"CIK             :\s*(?P<cik>.*?)\r?\n"
            r"Form Type       :\s*(?P<form>.*?)\r?\n"
            r"Period End Date :\s*(?P<period_end>.*?)\r?\n",
            text,
        )
        if header_match:
            meta.update(header_match.groupdict())
            logger.debug("Parsed filing header provenance: %s", meta)
        return meta

    def get_candidate_windows(self, text: str) -> list[str]:
        """Splits filing text into overlapping windows containing climate terms."""
        paragraphs = [p.strip() for p in re.split(r"(?:\r?\n){2,}", text) if p.strip()]
        windows = []
        current_window: list[str] = []
        current_len = 0

        for p in paragraphs:
            p_len = len(p.split())
            if current_window and current_len + p_len > self.window_size:
                chunk = "\n\n".join(current_window)
                if CLIMATE_REGEX.search(chunk):
                    windows.append(chunk)
                # Trim from the front until word count is within window_overlap
                while current_window and current_len > self.window_overlap:
                    removed = current_window.pop(0)
                    current_len -= len(removed.split())

            current_window.append(p)
            current_len += p_len

        if current_window:
            chunk = "\n\n".join(current_window)
            if CLIMATE_REGEX.search(chunk):
                windows.append(chunk)

        logger.debug("Identified %d candidate climate passage window(s)", len(windows))
        return windows

class RemoteLLMClient:
    """Client for dispatching inference tasks to remote LAN GPU server."""

    def __init__(self, endpoint_url: str, model_name: str, timeout: int = 300) -> None:
        """Initializes the remote LLM client.

        Args:
            endpoint_url: Fully qualified URL to the /v1/chat/completions endpoint.
            model_name: Exact model identifier on the remote server.
            timeout: HTTP request timeout in seconds.
        """
        self.endpoint_url = endpoint_url
        self.model_name = model_name
        self.timeout = timeout

    def extract_claims_from_chunk(self, passage: str) -> list[dict[str, Any]]:
        """Sends passage to Qwen 2.5 7B Instruct to extract structured claims in Label Studio format.

        Args:
            passage: Raw text window from the SEC filing.

        Returns:
            List of Label Studio result dictionaries for the passage.
        """
        system_prompt = (
            "You are an expert financial research analyst examining SEC Form 10-K corporate filings.\n"
            "Your objective is to identify and extract all distinct corporate climate, environmental, "
            "and sustainability claims, risks, and greenwashing indicators.\n\n"
            "TAXONOMY:\n"
            "- Decarbonization: Emissions targets (Scope 1/2/3), Net Zero goals, renewable energy sourcing.\n"
            "- Transition Risk: Market risks, carbon pricing, stranded assets, shifting consumer demand.\n"
            "- Physical Risk: Severe weather, flooding, hurricanes, droughts, wildfires impacting facilities.\n"
            "- Green Financing: Green bonds, sustainability-linked loans, ESG capex commitments.\n"
            "- Governance: Board/committee oversight of climate, executive compensation tied to ESG.\n"
            "- Regulatory Risk: Compliance with SEC rules, Clean Air Act, EPA guidelines, PFAS regulations.\n\n"
            "CRITICAL REQUIREMENT FOR QUOTES:\n"
            "Each quote in 'quotes' MUST be a continuous, verbatim substring from the passage.\n"
            "DO NOT use ellipses ('...') or omit words in a quote.\n"
            "If the claim text is interrupted or discontinuous in the original passage, split it into separate "
            "sequential elements in the 'quotes' list.\n"
            "The first element is the primary claim; subsequent elements are continuations that will be linked "
            "via continuation_of relations.\n\n"
            "Return ONLY a JSON object with this exact schema:\n"
            "{\n"
            '  "claims": [\n'
            "    {\n"
            '      "claim_type": "Decarbonization | Transition Risk | Physical Risk | Green Financing | Governance | Regulatory Risk",\n'
            '      "quotes": [\n'
            '        "First verbatim continuous clause",\n'
            '        "Second verbatim continuous clause (continuation, if applicable)"\n'
            "      ],\n"
            '      "source_section": "Item or Note name where this disclosure appears",\n'
            '      "metrics": "Specific metrics, dollar figures, or GW/MW targets mentioned (or None)",\n'
            '      "greenwashing_flags": "Specific analysis of ambiguity, hedging, lack of assurance, or caveats (or None)"\n'
            "    }\n"
            "  ]\n"
            "}\n\n"
            'If no distinct environmental or climate claims exist in the passage, return: {"claims": []}'
        )

        payload = {
            "model": self.model_name,
            "keep_alive": "2h",
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": f"Analyze this SEC filing passage:\n\n{passage}"},
            ],
            "temperature": 0.0,
            "response_format": {"type": "json_object"},
            "stream": False,
            "options": {
                "num_ctx": 32768,
                "num_predict": 2048,
                "temperature": 0.0,
                "top_p": 0.1,
                "stop": [
                    "<|im_end|>",
                    "<|endoftext|>",
                    "\n\n\n",
                ],
            },
        }

        logger.debug("POST request sent to remote LLM endpoint: %s", self.endpoint_url)
        try:
            response = requests.post(self.endpoint_url, json=payload, timeout=self.timeout)
            response.raise_for_status()
            res_json = response.json()
            raw_content = res_json["choices"][0]["message"]["content"]

            logger.debug("Received raw response from GPU server: %d characters", len(raw_content))
            data = json.loads(raw_content)

            return self._parse_and_enrich_results(data, passage)

        except requests.exceptions.RequestException as req_err:
            logger.error("Network failure contacting remote LLM host: %s", req_err)
            return []
        except json.JSONDecodeError as json_err:
            logger.error("Failed to parse JSON response from LLM: %s", json_err)
            logger.debug("Faulty payload: %s", raw_content)
            return []

    def _parse_and_enrich_results(self, data: Any, passage: str) -> list[dict[str, Any]]:
        """Parses model output and enriches it with exact character offsets, supporting multi-span linked relations."""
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
                    s, e = find_span_offsets(passage, clean_q)
                    if s == 0 and e == 0 and clean_q not in passage:
                        continue

                    exact_text = passage[s:e] if e > s else clean_q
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

                # Attach metadata textareas to the primary head region
                sec = claim.get("source_section")
                if sec and str(sec).lower() != "none":
                    enriched_results.append({
                        "id": primary_id,
                        "from_name": "source_section",
                        "to_name": "text",
                        "type": "textarea",
                        "value": {"start": p_start, "end": p_end, "text": [str(sec)]},
                    })

                met = claim.get("metrics")
                if met and str(met).lower() != "none":
                    enriched_results.append({
                        "id": primary_id,
                        "from_name": "metrics",
                        "to_name": "text",
                        "type": "textarea",
                        "value": {"start": p_start, "end": p_end, "text": [str(met)]},
                    })

                flags = claim.get("greenwashing_flags")
                if flags and str(flags).lower() != "none":
                    enriched_results.append({
                        "id": primary_id,
                        "from_name": "greenwashing_flags",
                        "to_name": "text",
                        "type": "textarea",
                        "value": {"start": p_start, "end": p_end, "text": [str(flags)]},
                    })

            return enriched_results

        # 2. Fallback: Old predictions/result format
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

        if not raw_items:
            return []

        if any("raw_text" in item or "claim_type" in item for item in raw_items if isinstance(item, dict)):
            return self._convert_legacy_items_to_ls(raw_items, passage)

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
                start, end = find_span_offsets(passage, quote)
                exact_text = passage[start:end] if end > start else quote
                current_span = (start, end, exact_text)

                raw_labels = val.get("labels", ["General"])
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
                    labels = ["General"]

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

        return enriched_results

    def _convert_legacy_items_to_ls(self, items: list[dict[str, Any]], passage: str) -> list[dict[str, Any]]:
        """Converts legacy claim objects ({claim_type, raw_text, ...}) to Label Studio results."""
        results: list[dict[str, Any]] = []
        for c in items:
            if not isinstance(c, dict):
                continue
            quote = c.get("raw_text") or c.get("text", "")
            if not quote or str(quote).lower() == "none":
                continue
            claim_id = uuid.uuid4().hex[:8]
            start, end = find_span_offsets(passage, quote)

            raw_claim_type = c.get("claim_type", "General")
            labels = [ct.strip() for ct in raw_claim_type.split("|")] if isinstance(raw_claim_type, str) else [str(raw_claim_type)]

            results.append({
                "id": claim_id,
                "from_name": "claim_type",
                "to_name": "text",
                "type": "labels",
                "value": {
                    "start": start,
                    "end": end,
                    "text": quote,
                    "labels": labels,
                },
            })

            sec = c.get("source_section")
            if sec and str(sec).lower() != "none":
                results.append({
                    "id": claim_id,
                    "from_name": "source_section",
                    "to_name": "text",
                    "type": "textarea",
                    "value": {"start": start, "end": end, "text": [str(sec)]},
                })

            met = c.get("metrics")
            if met and str(met).lower() != "none":
                results.append({
                    "id": claim_id,
                    "from_name": "metrics",
                    "to_name": "text",
                    "type": "textarea",
                    "value": {"start": start, "end": end, "text": [str(met)]},
                })

            flags = c.get("greenwashing_flags")
            if flags and str(flags).lower() != "none":
                results.append({
                    "id": claim_id,
                    "from_name": "greenwashing_flags",
                    "to_name": "text",
                    "type": "textarea",
                    "value": {"start": start, "end": end, "text": [str(flags)]},
                })
        return results


def process_filing(
    file_path: Path,
    extractor: FilingContextExtractor,
    llm_client: RemoteLLMClient,
    output_dir: Path,
) -> list[dict[str, Any]]:
    """Runs end-to-end extraction on a single filing and writes results to Label Studio JSON.

    Args:
        file_path: Path to cleaned .txt filing.
        extractor: Initialized FilingContextExtractor instance.
        llm_client: Initialized RemoteLLMClient instance.
        output_dir: Target directory for Label Studio extraction JSON files.

    Returns:
        List of Label Studio task dictionaries for this filing.
    """
    logger.info("Starting processing for filing: %s", file_path.name)
    raw_text = file_path.read_bytes().decode("utf-8", errors="ignore")

    meta = extractor.parse_metadata(raw_text)
    candidate_windows = extractor.get_candidate_windows(raw_text)
    logger.info("Found %d candidate climate passages in %s", len(candidate_windows), file_path.name)

    ls_tasks: list[dict[str, Any]] = []

    for idx, window in enumerate(candidate_windows, start=1):
        logger.debug("Dispatching window %d/%d for %s", idx, len(candidate_windows), meta["name"])
        results = llm_client.extract_claims_from_chunk(window)

        if not results:
            continue

        task_id = f"{file_path.stem}_w{idx:03d}"
        task = {
            "id": task_id,
            "data": {
                "text": window,
                "company_name": meta.get("name", "UNKNOWN"),
                "cik": meta.get("cik", "UNKNOWN"),
                "filing_period": meta.get("period_end", "UNKNOWN"),
                "form_type": meta.get("form", "UNKNOWN"),
                "source_file": file_path.name,
                "window_index": idx,
            },
            "predictions": [
                {
                    "model_version": llm_client.model_name,
                    "score": 1.0,
                    "result": results,
                }
            ],
        }
        ls_tasks.append(task)

    out_file = output_dir / f"{file_path.stem}.json"
    logger.debug("Writing %d Label Studio task(s) to %s", len(ls_tasks), out_file)
    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(ls_tasks, f, indent=2)

    total_claims = sum(
        sum(1 for r in t.get("predictions", [{}])[0].get("result", []) if r.get("type") == "labels")
        for t in ls_tasks
    )
    logger.info(
        "Successfully extracted %d claims across %d passage task(s) for %s -> %s",
        total_claims,
        len(ls_tasks),
        meta["name"],
        out_file.name,
    )
    return ls_tasks


def convert_legacy_claims_dir(
    claims_dir: str | Path,
    filings_dir: str | Path,
    output_file: str | Path = "label_studio_converted_claims.json",
) -> None:
    """Converts existing flat claims JSON files into unified Label Studio JSON format.

    Args:
        claims_dir: Path to directory containing *_claims.json files.
        filings_dir: Path to directory containing source .txt filings.
        output_file: Destination path for consolidated Label Studio JSON.
    """
    c_path = Path(claims_dir)
    f_path = Path(filings_dir)
    out_file = Path(output_file)

    claim_files = list(c_path.glob("*_claims.json"))
    logger.info("Found %d legacy claims file(s) to convert", len(claim_files))

    all_tasks = []
    client = RemoteLLMClient(endpoint_url=DEFAULT_LLM_URL, model_name=DEFAULT_MODEL_NAME)

    for cf in claim_files:
        try:
            with open(cf, "r", encoding="utf-8") as fp:
                data = json.load(fp)
            if not isinstance(data, list) or not data:
                continue

            # If already in Label Studio format (has 'predictions' in tasks), preserve as-is
            if isinstance(data[0], dict) and "predictions" in data[0] and "data" in data[0]:
                all_tasks.extend(data)
                continue

            # Read source filing for text context if available
            base_stem = cf.stem.replace("_claims", "")
            filing_candidates = list(f_path.glob(f"{base_stem}*.txt"))
            filing_text = filing_candidates[0].read_text(encoding="utf-8", errors="ignore") if filing_candidates else ""

            meta = data[0] if data else {}
            for idx, c in enumerate(data, start=1):
                quote = c.get("raw_text", "")
                if not quote:
                    continue
                # If filing text is available, locate quote context or use quote itself as task text
                passage = quote
                if filing_text and quote in filing_text:
                    q_idx = filing_text.find(quote)
                    start_ctx = max(0, q_idx - 300)
                    end_ctx = min(len(filing_text), q_idx + len(quote) + 300)
                    passage = filing_text[start_ctx:end_ctx]

                ls_results = client._convert_legacy_items_to_ls([c], passage)
                task = {
                    "id": f"{cf.stem}_{idx:03d}",
                    "data": {
                        "text": passage,
                        "company_name": c.get("company_name", meta.get("company_name", "UNKNOWN")),
                        "cik": c.get("cik", meta.get("cik", "UNKNOWN")),
                        "filing_period": c.get("filing_period", meta.get("filing_period", "UNKNOWN")),
                        "source_file": cf.name,
                    },
                    "predictions": [
                        {
                            "model_version": DEFAULT_MODEL_NAME,
                            "score": 1.0,
                            "result": ls_results,
                        }
                    ],
                }
                all_tasks.append(task)
        except Exception as e:
            logger.error("Error converting %s: %s", cf.name, e)

    with open(out_file, "w", encoding="utf-8") as fp:
        json.dump(all_tasks, fp, indent=2)

    logger.info("Successfully converted %d tasks to %s", len(all_tasks), out_file.resolve())


def run_batch_test(
    filings_dir: str | Path,
    output_dir: str | Path = "extracted_claims",
    remote_ip: str = "192.168.1.239",
    remote_port: int = 11434,
    model_name: str = DEFAULT_MODEL_NAME,
) -> None:
    """Executes extraction across all filings in the target directory and outputs Label Studio tasks.

    Args:
        filings_dir: Directory containing cleaned .txt SEC filings.
        output_dir: Directory to save extraction JSON files.
        remote_ip: Local network IP of the GPU host machine.
        remote_port: Port exposed by Ollama / vLLM / llama-server.
        model_name: Model identifier.
    """
    setup_logging(log_file="batch_ingestion.log")

    in_path = Path(filings_dir)
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    # Save Label Studio XML configuration for easy project creation
    config_file = out_path / "label_studio_config.xml"
    config_file.write_text(DEFAULT_LABEL_STUDIO_CONFIG, encoding="utf-8")
    logger.info("Saved Label Studio XML config template to %s", config_file)

    endpoint = f"http://{remote_ip}:{remote_port}/v1/chat/completions"
    logger.info("Initializing connection to remote LLM node at %s", endpoint)

    extractor = FilingContextExtractor()
    client = RemoteLLMClient(endpoint_url=endpoint, model_name=model_name)

    txt_files = list(in_path.glob("*.txt"))
    logger.info("Found %d filing(s) to process in %s", len(txt_files), in_path)

    all_tasks: list[dict[str, Any]] = []

    for file_path in txt_files:
        try:
            tasks = process_filing(file_path, extractor, client, out_path)
            all_tasks.extend(tasks)
        except Exception as exc:
            logger.error("Failed processing file %s: %s", file_path.name, exc, exc_info=True)

    # Write unified export file for 1-click import into Label Studio
    if all_tasks:
        combined_file = out_path / "label_studio_all_tasks.json"
        with open(combined_file, "w", encoding="utf-8") as f:
            json.dump(all_tasks, f, indent=2)
        logger.info(
            "Wrote %d combined Label Studio task(s) to %s",
            len(all_tasks),
            combined_file.resolve(),
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="SEC Climate Claims Ingestion for Label Studio")
    parser.add_argument("--filings_dir", type=str, required=True, help="Path to cleaned SEC .txt filings")
    parser.add_argument("--output_dir", type=str, default="extracted_claims", help="Output JSON path")
    parser.add_argument("--host", type=str, default="192.168.1.239", help="Remote GPU host IP")
    parser.add_argument("--port", type=int, default=11434, help="Remote server port (11434 for Ollama, 8000 for vLLM)")
    parser.add_argument("--model", type=str, default=DEFAULT_MODEL_NAME, help="Model name")
    parser.add_argument("--convert_legacy", action="store_true", help="Convert existing claims to Label Studio JSON")

    args = parser.parse_args()

    if args.convert_legacy:
        convert_legacy_claims_dir(
            claims_dir=args.output_dir,
            filings_dir=args.filings_dir,
            output_file=Path(args.output_dir) / "label_studio_converted_claims.json",
        )
    else:
        run_batch_test(
            filings_dir=args.filings_dir,
            output_dir=args.output_dir,
            remote_ip=args.host,
            remote_port=args.port,
            model_name=args.model,
        )
