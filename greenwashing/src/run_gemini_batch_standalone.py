import json
import argparse
import re
from pathlib import Path
import urllib.parse
import uuid
import sys

try:
    from google import genai
    from google.genai import types
except ImportError:
    print("Error: The 'google-genai' library is not installed.")
    print("Please run: pip install google-genai")
    sys.exit(1)

# Include all the necessary helper functions directly in this script to avoid import errors
CLIMATE_REGEX = re.compile(
    r"\b(climate|greenhouse|ghg|carbon|emissions?|decarboni[sz]ation|renewable|"
    r"sustainab(?:le|ility)|esg|energy transition|pfas|extreme weather|"
    r"flood(?:s|ing|wall)?|droughts?|wildfires?|hurricanes?|net[- ]zero|"
    r"scope\s+[123]|clean air act|epa|lead[- ]sheathed|solar|wind)\b",
    re.IGNORECASE,
)

def read_filing_raw_utf8(txt_path: Path) -> str:
    """Reads a filing using raw byte decoding so Windows CRLF offsets never shift."""
    return txt_path.read_bytes().decode("utf-8", errors="ignore")

def find_span_offsets(full_text: str, quote: str, hint_start: int = 0) -> tuple[int, int]:
    """Finds exact byte offsets of a contiguous quote in full_text."""
    if not quote or not full_text:
        return 0, 0
    clean_quote = quote.strip()
    
    idx = full_text.find(clean_quote, hint_start)
    if idx == -1:
        idx = full_text.find(clean_quote)
    if idx != -1:
        return len(full_text[:idx].encode('utf-8')), len(full_text[:idx + len(clean_quote)].encode('utf-8'))
        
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
        return len(full_text[:idx].encode('utf-8')), len(full_text[:idx + len(clean_quote)].encode('utf-8'))
        
    tokens = norm_quote.split()
    if tokens:
        pattern = r"\s+".join(map(re.escape, tokens))
        if hint_start > 0:
            sub_match = re.search(pattern, norm_full[hint_start : hint_start + 15000], flags=re.IGNORECASE)
            if sub_match:
                st = hint_start + sub_match.start()
                en = hint_start + sub_match.end()
                return len(full_text[:st].encode('utf-8')), len(full_text[:en].encode('utf-8'))
        match = re.search(pattern, norm_full, flags=re.IGNORECASE)
        if match:
            return len(full_text[:match.start()].encode('utf-8')), len(full_text[:match.end()].encode('utf-8'))
            
    return 0, 0

class FilingContextExtractor:
    def __init__(self, window_size: int = 800, window_overlap: int = 150):
        self.window_size = window_size
        self.window_overlap = window_overlap

    def get_candidate_windows_with_offsets(self, text: str) -> list[tuple[int, str]]:
        paragraphs = [p.strip() for p in re.split(r"(?:\r?\n){2,}", text) if p.strip()]
        windows = []
        current_window = []
        current_len = 0

        for p in paragraphs:
            p_len = len(p.split())
            if current_window and current_len + p_len > self.window_size:
                chunk = "\n\n".join(current_window)
                if CLIMATE_REGEX.search(chunk):
                    first_para = current_window[0]
                    hint_idx = max(0, text.find(first_para))
                    windows.append((hint_idx, chunk))
                while current_window and current_len > self.window_overlap:
                    removed = current_window.pop(0)
                    current_len -= len(removed.split())

            current_window.append(p)
            current_len += p_len

        if current_window:
            chunk = "\n\n".join(current_window)
            if CLIMATE_REGEX.search(chunk):
                first_para = current_window[0]
                hint_idx = max(0, text.find(first_para))
                windows.append((hint_idx, chunk))

        return windows

def resolve_local_txt_path(task: dict, filings_dir: Path) -> Path | None:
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

def parse_and_enrich_results(data: dict, full_filing_text: str, hint_start: int = 0) -> list[dict]:
    if not data:
        return []

    enriched_results = []
    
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

            region_spans = []

            for q in raw_quotes:
                clean_q = str(q).strip()
                if not clean_q:
                    continue
                
                # Fetch exact BYTE offset here
                s, e = find_span_offsets(full_filing_text, clean_q, hint_start=hint_start)
                if s == 0 and e == 0 and clean_q not in full_filing_text:
                    continue

                exact_text = clean_q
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

            for cont_id, _, _, _ in region_spans[1:]:
                enriched_results.append({
                    "from_id": cont_id,
                    "to_id": primary_id,
                    "type": "relation",
                    "direction": "right",
                    "labels": ["continuation_of"],
                })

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

def run_gemini_batch(import_json_path, filings_dir, output_json, start_idx, batch_size):
    in_json = Path(import_json_path)
    f_dir = Path(filings_dir)
    
    with open(in_json, "r", encoding="utf-8") as f:
        all_tasks = json.load(f)
        
    end_idx = min(start_idx + batch_size, len(all_tasks))
    batch_tasks = all_tasks[start_idx:end_idx]
    
    extractor = FilingContextExtractor()
    
    try:
        client = genai.Client()
    except Exception as e:
        print(f"Error initializing Gemini client: {e}")
        print("Please ensure the GEMINI_API_KEY environment variable is set.")
        return

    system_prompt = (
        "You are a rigorous financial research assistant analyzing corporate SEC filings strictly for "
        "climate-related claims, decarbonization commitments, physical/regulatory climate risks, and "
        "indicators of greenwashing (e.g., unsubstantiated targets, unassured data, timeline slippage, "
        "or contradiction between narrative and capital spend).\n"
        "CRITICAL EXTRACTION RULES:\n"
        "1. Extract CONTIGUOUS text slices only. Never stitch non-adjacent sentences with '...' into a single quote.\n"
        "2. If an elliptical claim or caveat spans two separate, non-adjacent sentences (e.g., claim_001_a and claim_001_b), "
        "emit both contiguous spans with their own IDs and link them with a relation object:\n"
        '{"from_id": "claim_001_b", "to_id": "claim_001_a", "type": "relation", "direction": "right", "labels": ["continuation_of"]}\n'
        "3. EXCLUSION RULE: Do not extract non-climate environmental hazards (e.g., PFAS, lead cables, chemical spills, "
        "or general water pollution) unless they are explicitly linked to greenhouse gas emissions or climate change.\n"
        "Extract all explicit claims as a Label Studio prediction JSON object with the following schema:\n"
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
        "}\n"
        'If no distinct environmental or climate claims exist in the passage, return: {"claims": []}'
    )

    updated_tasks = []
    
    for task in batch_tasks:
        cname = task.get("data", {}).get("company_name", "Unknown")
        txt_path = resolve_local_txt_path(task, f_dir)
        if not txt_path or not txt_path.exists():
            print(f"Skipping {cname}: Local file not found at {txt_path}.")
            updated_tasks.append(task)
            continue
            
        print(f"Processing {cname}...")
        full_text = read_filing_raw_utf8(txt_path)
        windows = extractor.get_candidate_windows_with_offsets(full_text)
        filing_results = []
        
        for hint_start, w_text in windows:
            try:
                response = client.models.generate_content(
                    model='gemini-4-argon',
                    contents=f"Analyze this SEC filing passage:\n\n{w_text}",
                    config=types.GenerateContentConfig(
                        system_instruction=system_prompt,
                        temperature=0.0,
                        response_mime_type="application/json",
                    )
                )
                
                data = json.loads(response.text)
                res = parse_and_enrich_results(data, full_text, hint_start)
                filing_results.extend(res)
                
            except Exception as e:
                print(f"Gemini API error on chunk in {cname}: {e}")
            
        t_copy = json.loads(json.dumps(task))
        t_copy["predictions"] = [
            {
                "model_version": "gemini-4-argon-iteration2",
                "score": 1.0,
                "result": filing_results,
            }
        ]
        t_copy["annotations"] = [{"result": filing_results}]
        updated_tasks.append(t_copy)
        
    with open(output_json, "w", encoding="utf-8") as f:
        json.dump(updated_tasks, f, indent=2)
        
    print(f"Finished batch. Saved {len(updated_tasks)} tasks to {output_json}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--start_idx", type=int, default=0)
    parser.add_argument("--batch_size", type=int, default=12)
    parser.add_argument("--filings_dir", type=str, required=True)
    args = parser.parse_args()
    
    run_gemini_batch(
        import_json_path=f"{args.filings_dir}/label_studio_import.json",
        filings_dir=args.filings_dir,
        output_json=f"label_studio_batch_{args.start_idx}_to_{args.start_idx+args.batch_size-1}.json",
        start_idx=args.start_idx,
        batch_size=args.batch_size
    )
