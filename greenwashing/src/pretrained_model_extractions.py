"""Batch extraction pipeline for SEC Form 10-Q climate and greenwashing claims.

This module scans cleaned Form 10-Q filings, identifies relevant candidate
passages referencing climate risk, emissions, and sustainability disclosures,
and queries a remote local LLM endpoint (Qwen 2.5 7B Instruct) over LAN to
extract structured empirical claims and greenwashing indicators.
"""

import json
import logging
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import requests

from logging_config import setup_logging

logger = logging.getLogger("climate_ingest")

# Default network configuration for remote GPU host
DEFAULT_LLM_URL = "http://192.168.1.100:11434/v1/chat/completions"  # Adjust IP/Port as needed
DEFAULT_MODEL_NAME = "qwen2.5:7b-instruct"

# Target extraction keywords for pre-filtering context windows
CLIMATE_REGEX = re.compile(
    r"\b(climate|greenhouse|ghg|carbon|emissions|decarbonization|renewable|"
    r"sustainability|esg|energy transition|pfas|extreme weather|floodwall|drought)\b",
    re.IGNORECASE,
)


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
            r"====================================================================\n"
            r"SEC FILING METADATA\n"
            r"Registrant Name :\s*(?P<name>.*?)\n"
            r"CIK             :\s*(?P<cik>.*?)\n"
            r"Form Type       :\s*(?P<form>.*?)\n"
            r"Period End Date :\s*(?P<period_end>.*?)\n",
            text,
        )
        if header_match:
            meta.update(header_match.groupdict())
            logger.debug("Parsed filing header provenance: %s", meta)
        return meta

    def get_candidate_windows(self, text: str) -> list[str]:
        """Splits filing text into overlapping windows containing climate terms.

        Args:
            text: Cleaned filing body text.

        Returns:
            List of text windows containing matched keywords.
        """
        # Split on paragraph boundaries to keep semantic coherence
        paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
        windows = []
        current_window: list[str] = []
        current_len = 0

        for p in paragraphs:
            p_len = len(p.split())
            if current_len + p_len > self.window_size:
                chunk = "\n\n".join(current_window)
                if CLIMATE_REGEX.search(chunk):
                    windows.append(chunk)
                # Slide window
                current_window = current_window[-(self.window_overlap // 50) :]
                current_len = sum(len(x.split()) for x in current_window)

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
        """Sends passage to Qwen 2.5 7B Instruct to extract structured claims.

        Args:
            passage: Raw text window from the 10-Q filing.

        Returns:
            List of parsed dictionaries representing claims, or empty list.
        """
        system_prompt = (
            "You are a rigorous financial research assistant analyzing corporate SEC Form 10-Q filings "
            "for climate claims, environmental transition commitments, physical/regulatory risks, and "
            "indicators of greenwashing (e.g., unsubstantiated targets, unassured data, timeline slippage, "
            "or contradiction between narrative and capital spend).\n"
            "Extract all explicit claims as a JSON list of objects with the following schema:\n"
            "[\n"
            "  {\n"
            '    "source_section": "Item or Note name where this appears",\n'
            '    "claim_type": "Decarbonization | Transition Risk | Physical Risk | Green Financing | Governance",\n'
            '    "raw_text": "Exact or near-verbatim quote from filing",\n'
            '    "metrics": "Specific metrics, dollar figures, or GW/MW targets mentioned (or None)",\n'
            '    "greenwashing_flags": "Specific analysis of ambiguity, hedging, lack of assurance, or caveats (or None)"\n'
            "  }\n"
            "]\n"
            "If no distinct environmental or climate claims exist in the passage, return an empty list []."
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
                "num_predict": 1536,
                "temperature": 0.0,
                "top_p": 0.1,
                "stop": [
                    "<|im_end|>",
                    "<|endoftext|>",
                    "\n\n\n"
                ]
            }
        }

        logger.debug("POST request sent to remote LLM endpoint: %s", self.endpoint_url)
        try:
            response = requests.post(self.endpoint_url, json=payload, timeout=self.timeout)
            response.raise_for_status()
            res_json = response.json()
            raw_content = res_json["choices"][0]["message"]["content"]

            logger.debug("Received raw response from GPU server: %d characters", len(raw_content))

            # Attempt JSON decode
            data = json.loads(raw_content)
            if isinstance(data, dict):
                # Handle cases where model wraps output in a root key
                for val in data.values():
                    if isinstance(val, list):
                        return val
                return [data] if "claim_type" in data else []
            elif isinstance(data, list):
                return data
            return []

        except requests.exceptions.RequestException as req_err:
            logger.error("Network failure contacting remote LLM host: %s", req_err)
            return []
        except json.JSONDecodeError as json_err:
            logger.error("Failed to parse JSON response from LLM: %s", json_err)
            logger.debug("Faulty payload: %s", raw_content)
            return []


def process_filing(
    file_path: Path,
    extractor: FilingContextExtractor,
    llm_client: RemoteLLMClient,
    output_dir: Path,
) -> None:
    """Runs end-to-end extraction on a single filing and writes results to JSON.

    Args:
        file_path: Path to cleaned .txt filing.
        extractor: Initialized FilingContextExtractor instance.
        llm_client: Initialized RemoteLLMClient instance.
        output_dir: Target directory for structured extraction JSON files.
    """
    logger.info("Starting processing for filing: %s", file_path.name)
    raw_text = file_path.read_text(encoding="utf-8", errors="ignore")

    meta = extractor.parse_metadata(raw_text)
    candidate_windows = extractor.get_candidate_windows(raw_text)
    logger.info("Found %d candidate climate passages in %s", len(candidate_windows), file_path.name)

    all_claims: list[ClimateClaim] = []

    for idx, window in enumerate(candidate_windows, start=1):
        logger.debug("Dispatching window %d/%d for %s", idx, len(candidate_windows), meta["name"])
        results = llm_client.extract_claims_from_chunk(window)

        for item in results:
            if not isinstance(item, dict):
                continue
            claim = ClimateClaim(
                company_name=meta["name"],
                cik=meta["cik"],
                filing_period=meta["period_end"],
                source_section=item.get("source_section", "Unknown"),
                claim_type=item.get("claim_type", "General"),
                raw_text=item.get("raw_text", ""),
                metrics=item.get("metrics", "None"),
                greenwashing_flags=item.get("greenwashing_flags", "None"),
            )
            all_claims.append(claim)

    out_file = output_dir / f"{file_path.stem}_claims.json"
    logger.debug("Writing %d structured claim(s) to %s", len(all_claims), out_file)
    with open(out_file, "w", encoding="utf-8") as f:
        json.dump([asdict(c) for c in all_claims], f, indent=2)

    logger.info(
        "Successfully extracted %d claims for %s -> %s",
        len(all_claims),
        meta["name"],
        out_file.name,
    )


def run_batch_test(
    filings_dir: str | Path,
    output_dir: str | Path = "extracted_claims",
    remote_ip: str = "192.168.1.100",
    remote_port: int = 11434,
    model_name: str = DEFAULT_MODEL_NAME,
) -> None:
    """Executes extraction across all filings in the target directory.

    Args:
        filings_dir: Directory containing cleaned .txt SEC filings.
        output_dir: Directory to save extraction JSON files.
        remote_ip: Local network IP of the RTX 4060 host machine.
        remote_port: Port exposed by Ollama / vLLM / llama-server.
        model_name: Model identifier.
    """
    setup_logging(log_file="batch_ingestion.log")

    in_path = Path(filings_dir)
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    endpoint = f"http://{remote_ip}:{remote_port}/v1/chat/completions"
    logger.info("Initializing connection to remote LLM node at %s", endpoint)

    extractor = FilingContextExtractor()
    client = RemoteLLMClient(endpoint_url=endpoint, model_name=model_name)

    txt_files = list(in_path.glob("*.txt"))
    logger.info("Found %d filing(s) to process in %s", len(txt_files), in_path)

    for file_path in txt_files:
        try:
            process_filing(file_path, extractor, client, out_path)
        except Exception as exc:
            logger.error("Failed processing file %s: %s", file_path.name, exc, exc_info=True)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="SEC 10-Q Climate Claims Batch Ingestion")
    parser.add_argument("--filings_dir", type=str, required=True, help="Path to cleaned 10-Q text files")
    parser.add_argument("--output_dir", type=str, default="extracted_claims", help="Output JSON path")
    parser.add_argument("--host", type=str, default="192.168.1.100", help="Remote RTX 4060 host IP")
    parser.add_argument("--port", type=int, default=11434, help="Remote server port (11434 for Ollama, 8000 for vLLM)")
    parser.add_argument("--model", type=str, default=DEFAULT_MODEL_NAME, help="Model name")

    args = parser.parse_args()
    run_batch_test(
        filings_dir=args.filings_dir,
        output_dir=args.output_dir,
        remote_ip=args.host,
        remote_port=args.port,
        model_name=args.model,
    )