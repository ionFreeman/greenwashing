"""Utility to push annotations/predictions to existing Label Studio tasks without duplicating tasks.

Why UI Import Doubles Tasks:
In Label Studio Community Edition, clicking 'Import' in the Web UI always creates new tasks
(appending 100 new rows). To update existing tasks in-place as batches are annotated, this
script queries the project's existing tasks via the Label Studio REST API, matches each task
by `cik` or `company_name`, snaps character offsets to the local `.txt` file, and POSTs the
annotations/predictions directly onto the existing Task ID.

It also includes a `--deduplicate` flag to automatically remove duplicate tasks if a project
was accidentally imported twice.
"""

import argparse
import base64
import json
import urllib.parse
from pathlib import Path
from typing import Any

import requests

from pretrained_model_extractions_url_mode import find_span_offsets, resolve_local_txt_path


def resolve_api_key(api_key: str, ls_url: str = "http://localhost:8080") -> str:
    """Normalizes the API key, exchanges JWT refresh tokens if necessary, and formats the header."""
    token = api_key.strip()
    if token.startswith("Token ") or token.startswith("Bearer "):
        scheme, token_body = token.split(" ", 1)
    else:
        scheme, token_body = None, token

    if token_body.startswith("eyJ"):
        # Decode unverified JWT payload to inspect token type
        parts = token_body.split(".")
        if len(parts) >= 2:
            padding = "=" * (4 - len(parts[1]) % 4)
            try:
                payload = json.loads(base64.urlsafe_b64decode(parts[1] + padding))
                if payload.get("token_type") == "refresh":
                    print("Detected JWT refresh token. Exchanging for active access token...")
                    refresh_url = f"{ls_url.rstrip('/')}/api/token/refresh/"
                    resp = requests.post(refresh_url, json={"refresh": token_body}, timeout=15)
                    if resp.status_code == 200:
                        token_body = resp.json().get("access", token_body)
                        print("Successfully obtained access token.")
                    else:
                        print(f"Warning: Failed to refresh token ({resp.status_code}): {resp.text}")
            except Exception as e:
                print(f"Warning: Could not parse JWT payload: {e}")
        return f"Bearer {token_body}"

    return token if scheme else f"Token {token_body}"


def get_headers(api_key: str) -> dict[str, str]:
    """Builds authorization headers for Label Studio API (supports Token or Bearer)."""
    token = api_key.strip()
    if token.startswith("Token ") or token.startswith("Bearer "):
        return {"Authorization": token, "Content-Type": "application/json"}
    if token.startswith("eyJ"):
        return {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    return {"Authorization": f"Token {token}", "Content-Type": "application/json"}


def fetch_project_tasks(ls_url: str, project_id: int, api_key: str) -> list[dict[str, Any]]:
    """Retrieves all existing tasks in a Label Studio project."""
    url = f"{ls_url.rstrip('/')}/api/tasks"
    params = {"project": project_id, "page_size": 1000}
    resp = requests.get(url, headers=get_headers(api_key), params=params, timeout=30)
    resp.raise_for_status()
    data = resp.json()
    if isinstance(data, dict) and "tasks" in data:
        return data["tasks"]
    if isinstance(data, list):
        return data
    return []


def deduplicate_project_tasks(ls_url: str, project_id: int, api_key: str) -> None:
    """Removes duplicate tasks (by CIK / company_name), keeping the earliest task ID."""
    tasks = fetch_project_tasks(ls_url, project_id, api_key)
    seen_keys: dict[str, int] = {}
    to_delete: list[int] = []

    for t in sorted(tasks, key=lambda x: x["id"]):
        d = t.get("data", {})
        key = f"{d.get('cik', '')}_{d.get('company_name', '')}"
        if key in seen_keys:
            to_delete.append(t["id"])
        else:
            seen_keys[key] = t["id"]

    for tid in to_delete:
        del_url = f"{ls_url.rstrip('/')}/api/tasks/{tid}/"
        r = requests.delete(del_url, headers=get_headers(api_key), timeout=15)
        if r.status_code in (200, 204):
            print(f"Deleted duplicate task ID {tid}")
    print(f"Deduplication complete. Removed {len(to_delete)} duplicate task(s); {len(seen_keys)} unique tasks remain.")


def push_annotations_to_existing_tasks(
    ls_url: str,
    project_id: int,
    api_key: str,
    annotated_json_path: str | Path,
    filings_dir: str | Path | None = None,
    replace_existing: bool = True,
    as_predictions: bool = False,
    model_version: str = "qwen2.5:7b-instruct",
) -> None:
    """Matches annotated JSON items to existing Label Studio tasks by CIK/name and pushes annotations or predictions."""
    existing_tasks = fetch_project_tasks(ls_url, project_id, api_key)
    task_by_cik: dict[str, dict[str, Any]] = {}
    task_by_name: dict[str, dict[str, Any]] = {}

    for t in existing_tasks:
        cik = str(t.get("data", {}).get("cik", "")).zfill(10)
        cname = str(t.get("data", {}).get("company_name", "")).strip().lower()
        if cik and cik not in task_by_cik:
            task_by_cik[cik] = t
        if cname and cname not in task_by_name:
            task_by_name[cname] = t

    with open(annotated_json_path, "r", encoding="utf-8") as f:
        incoming_tasks = json.load(f)

    f_dir = Path(filings_dir) if filings_dir else None
    updated_count = 0

    for item in incoming_tasks:
        annotations = item.get("annotations", [])
        predictions = item.get("predictions", [])
        if not annotations and not predictions:
            continue

        cik = str(item.get("data", {}).get("cik", "")).zfill(10)
        cname_raw = item.get("data", {}).get("company_name", "")
        cname_clean = str(cname_raw).strip().lower()

        target_task = task_by_cik.get(cik) or task_by_name.get(cname_clean)
        if not target_task:
            print(f"Warning: No existing task found in project {project_id} for CIK {cik} / '{cname_raw}'")
            continue

        task_id = target_task["id"]
        results = (
            annotations[0].get("result", [])
            if annotations
            else predictions[0].get("result", [])
        )
        if not results:
            continue

        # Optionally snap offsets against the local .txt file using raw string (preserving CRLF)
        if f_dir and f_dir.exists():
            txt_path = resolve_local_txt_path(item, f_dir)
            if txt_path and txt_path.exists():
                full_text = txt_path.read_bytes().decode("utf-8", errors="ignore")
                span_map: dict[str, tuple[int, int, str]] = {}
                for r in results:
                    if r.get("type") == "labels":
                        rid = r.get("id", "")
                        quote = r.get("value", {}).get("text", "")
                        # Try exact match in raw string first (matches browser CRLF indexing)
                        pos = full_text.find(quote)
                        if pos != -1:
                            s, e = pos, pos + len(quote)
                        else:
                            quote_crlf = quote.replace("\r\n", "\n").replace("\n", "\r\n")
                            pos_crlf = full_text.find(quote_crlf)
                            if pos_crlf != -1:
                                s, e = pos_crlf, pos_crlf + len(quote_crlf)
                            else:
                                s, e = find_span_offsets(full_text, quote)
                        exact_slice = full_text[s:e] if e > s else quote
                        r["value"]["start"] = s
                        r["value"]["end"] = e
                        r["value"]["text"] = exact_slice
                        span_map[rid] = (s, e, exact_slice)
                for r in results:
                    if r.get("type") == "textarea":
                        rid = r.get("id", "")
                        if rid in span_map:
                            r["value"]["start"] = span_map[rid][0]
                            r["value"]["end"] = span_map[rid][1]

        # Delete existing annotations on this task if replace_existing is True and not pushing predictions
        if replace_existing and not as_predictions:
            task_resp = requests.get(f"{ls_url.rstrip('/')}/api/tasks/{task_id}/", headers=get_headers(api_key), timeout=15)
            if task_resp.status_code == 200:
                for existing_ann in task_resp.json().get("annotations", []):
                    ann_id = existing_ann.get("id")
                    if ann_id:
                        requests.delete(
                            f"{ls_url.rstrip('/')}/api/annotations/{ann_id}/",
                            headers=get_headers(api_key),
                            timeout=15,
                        )

        # POST the new annotation or prediction onto the existing task ID
        cname_disp = cname_raw or cik
        if as_predictions:
            post_url = f"{ls_url.rstrip('/')}/api/predictions/"
            resp = requests.post(
                post_url,
                headers=get_headers(api_key),
                json={"task": task_id, "result": results, "score": 1.0, "model_version": model_version},
                timeout=30,
            )
            resp.raise_for_status()
            print(f"Pushed Prediction to Task ID {task_id} ({cname_disp}) with {len(results) // 4} claim(s)")
        else:
            post_url = f"{ls_url.rstrip('/')}/api/tasks/{task_id}/annotations/"
            resp = requests.post(
                post_url,
                headers=get_headers(api_key),
                json={"result": results},
                timeout=30,
            )
            resp.raise_for_status()
            print(f"Updated Task ID {task_id} ({cname_disp}) with {len(results) // 4} annotation claim(s)")

        updated_count += 1

    mode_str = "prediction(s)" if as_predictions else "annotation(s)"
    print(f"Successfully pushed {mode_str} to {updated_count} existing task(s) in Project {project_id}.")


if __name__ == "__main__":
    import os

    parser = argparse.ArgumentParser(description="Update existing Label Studio tasks without doubling")
    parser.add_argument("--ls_url", type=str, default=os.environ.get("LABEL_STUDIO_URL", "http://localhost:8080"), help="Label Studio base URL")
    parser.add_argument("--project_id", type=int, required=True, help="Label Studio Project ID (from browser URL)")
    parser.add_argument("--api_key", type=str, default=os.environ.get("LABEL_STUDIO_API_KEY", ""), help="Label Studio API Token / JWT (or env LABEL_STUDIO_API_KEY)")
    parser.add_argument("--json_file", type=str, default="label_studio_annotated_seed_set.json", help="Annotated JSON file")
    parser.add_argument("--filings_dir", type=str, default="", help="Optional path to local seed_set .txt folder to sync offsets")
    parser.add_argument("--deduplicate", action="store_true", help="Remove duplicate tasks in the project first")
    parser.add_argument("--as_predictions", action="store_true", help="Push as Model Predictions instead of final Annotations")
    parser.add_argument("--append", action="store_true", help="Append without deleting existing annotations on the tasks")
    parser.add_argument("--model_version", type=str, default="qwen2.5:7b-instruct", help="Model version tag if pushing predictions")

    args = parser.parse_args()
    if not args.api_key:
        parser.error("--api_key is required (or set LABEL_STUDIO_API_KEY environment variable)")

    api_key = resolve_api_key(args.api_key, args.ls_url)
    if args.deduplicate:
        deduplicate_project_tasks(args.ls_url, args.project_id, api_key)
    push_annotations_to_existing_tasks(
        ls_url=args.ls_url,
        project_id=args.project_id,
        api_key=api_key,
        annotated_json_path=args.json_file,
        filings_dir=args.filings_dir or None,
        replace_existing=not args.append,
        as_predictions=args.as_predictions,
        model_version=args.model_version,
    )
