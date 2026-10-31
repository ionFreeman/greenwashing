import json
import argparse
from pathlib import Path
from pretrained_model_extractions_url_mode import FilingContextExtractor, RemoteLLMClient, resolve_local_txt_path, read_filing_raw_utf8

# For Gemini API, you need the google-genai library installed:
# pip install google-genai

from google import genai
from google.genai import types
import os

def run_gemini_batch(import_json_path, filings_dir, output_json, start_idx, batch_size):
    in_json = Path(import_json_path)
    f_dir = Path(filings_dir)
    
    with open(in_json, "r", encoding="utf-8") as f:
        all_tasks = json.load(f)
        
    end_idx = min(start_idx + batch_size, len(all_tasks))
    batch_tasks = all_tasks[start_idx:end_idx]
    
    extractor = FilingContextExtractor()
    
    # Initialize the new Google GenAI client
    # This requires setting the GEMINI_API_KEY environment variable beforehand
    try:
        client = genai.Client()
    except Exception as e:
        print(f"Error initializing Gemini client: {e}")
        print("Please ensure the GEMINI_API_KEY environment variable is set.")
        return

    # ---------------------------------------------------------
    # ITERATION 2 PROMPT (Strictly Climate / No PFAS)
    # ---------------------------------------------------------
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
        '  "predictions": [\n'
        "    {\n"
        '      "result": [\n'
        "        {\n"
        '          "id": "claim_001_a",\n'
        '          "from_name": "claim_type",\n'
        '          "to_name": "text",\n'
        '          "type": "labels",\n'
        '          "value": {\n'
        '            "text": "Exact contiguous verbatim quote from filing",\n'
        '            "labels": ["Decarbonization | Transition Risk | Physical Risk | Green Financing | Governance | Regulatory Risk"]\n'
        "          }\n"
        "        },\n"
        "        {\n"
        '          "id": "claim_001_a",\n'
        '          "from_name": "metrics",\n'
        '          "to_name": "text",\n'
        '          "type": "textarea",\n'
        '          "value": {\n'
        '            "text": ["Specific metrics, dollar figures, or GW/MW targets mentioned (or None)"]\n'
        "          }\n"
        "        },\n"
        "        {\n"
        '          "id": "claim_001_a",\n'
        '          "from_name": "greenwashing_flags",\n'
        '          "to_name": "text",\n'
        '          "type": "textarea",\n'
        '          "value": {\n'
        '            "text": ["Specific analysis of ambiguity, hedging, lack of assurance, or caveats (or None)"]\n'
        "          }\n"
        "        },\n"
        "        {\n"
        '          "id": "claim_001_a",\n'
        '          "from_name": "source_section",\n'
        '          "to_name": "text",\n'
        '          "type": "textarea",\n'
        '          "value": {\n'
        '            "text": ["Item or Note name where this disclosure appears"]\n'
        "          }\n"
        "        }\n"
        "      ]\n"
        "    }\n"
        "  ]\n"
        "}\n"
        'If no distinct environmental or climate claims exist in the passage, return: {"predictions": [{"result": []}]}'
    )
    
    # We use a dummy RemoteLLMClient instance just to inherit the _parse_and_enrich_results method 
    # to handle the bounding box math and UUID generation safely.
    enricher = RemoteLLMClient("dummy_url", "dummy_model")

    updated_tasks = []
    
    for task in batch_tasks:
        cname = task.get("data", {}).get("company_name", "Unknown")
        txt_path = resolve_local_txt_path(task, f_dir)
        if not txt_path or not txt_path.exists():
            print(f"Skipping {cname}: Local file not found.")
            updated_tasks.append(task)
            continue
            
        print(f"Processing {cname}...")
        full_text = read_filing_raw_utf8(txt_path)
        windows = extractor.get_candidate_windows_with_offsets(full_text)
        filing_results = []
        
        for hint_start, w_text in windows:
            # Query Gemini 2.5 Pro via the SDK using JSON Schema enforcement
            try:
                response = client.models.generate_content(
                    model='gemini-3.1-pro',
                    contents=f"Analyze this SEC filing passage:\n\n{w_text}",
                    config=types.GenerateContentConfig(
                        system_instruction=system_prompt,
                        temperature=0.0,
                        response_mime_type="application/json",
                    )
                )
                
                # Parse output and map to global file offsets
                data = json.loads(response.text)
                res = enricher._parse_and_enrich_results(data, full_text, hint_start)
                filing_results.extend(res)
                
            except Exception as e:
                print(f"Gemini API error on chunk in {cname}: {e}")
            
        t_copy = json.loads(json.dumps(task))
        t_copy["predictions"] = [
            {
                "model_version": "gemini-2.5-pro-iteration2",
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
        import_json_path="label_studio_import.json",
        filings_dir=args.filings_dir,
        output_json=f"label_studio_batch_{args.start_idx}_to_{args.start_idx+args.batch_size-1}.json",
        start_idx=args.start_idx,
        batch_size=args.batch_size
    )
