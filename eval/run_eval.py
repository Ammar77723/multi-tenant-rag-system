#!/usr/bin/env python3
"""
Evaluation harness for the RAG system.
Loads per-tenant evaluation questions and checks for citation correctness.
"""
import os
import json
import argparse
import subprocess
import sys
import re
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

def extract_citations(text: str) -> list:
    """Extract citation doc_ids from output text"""
    # Pattern: [n] ... (doc=DOC_ID, tenant=Ux, vis=public|private)
    pattern = r'\(doc=([^,]+),\s*tenant=([^,]+),\s*vis=([^)]+)\)'
    matches = re.findall(pattern, text)
    return [{"doc_id": m[0], "tenant": m[1], "visibility": m[2]} for m in matches]

def is_refusal(text: str) -> bool:
    """Check if output is a refusal"""
    return text.strip().startswith("Refusal:")

def main():
    parser = argparse.ArgumentParser(description="Run evaluation harness")
    parser.add_argument("--config", default="config.yaml", help="Config file")
    parser.add_argument("--eval-dir", default="eval", help="Directory with evaluation files")
    parser.add_argument("--out", default="eval/results.json", help="Output results file")
    args = parser.parse_args()

    project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    eval_dir = os.path.join(project_root, args.eval_dir)
    
    # Load evaluation questions for each tenant
    tenants = ["U1", "U2", "U3", "U4"]
    all_results = []
    
    for tenant in tenants:
        eval_file = os.path.join(eval_dir, f"{tenant}.json")
        if not os.path.exists(eval_file):
            print(f"Warning: {eval_file} not found, skipping {tenant}")
            continue
        
        with open(eval_file, "r", encoding="utf-8") as f:
            questions = json.load(f)
        
        print(f"\nEvaluating {tenant}: {len(questions)} questions")
        
        for i, q in enumerate(questions):
            query = q.get("query") or q.get("q")
            expected_allowed = q.get("expected_allowed") or q.get("allowed", True)
            expected_docs = q.get("expected_docs", [])
            expected_contains = q.get("a_contains", [])
            
            # Run the CLI
            cmd = [
                sys.executable, "-m", "app.main",
                "--tenant", tenant,
                "--query", query,
                "--config", args.config
            ]
            
            env = os.environ.copy()
            env.setdefault("GROQ_DISABLE_TELEMETRY", "1")
            env.setdefault("CHROMADB_ALLOW_TELEMETRY", "false")
            env.setdefault("CHROMA_TELEMETRY_DISABLED", "1")
            env["PYTHONPATH"] = project_root + (os.pathsep + env.get("PYTHONPATH", "") if env.get("PYTHONPATH") else "")
            
            try:
                output = subprocess.check_output(cmd, stderr=subprocess.STDOUT, text=True, env=env, timeout=60)
            except subprocess.CalledProcessError as e:
                output = e.output or str(e)
            except subprocess.TimeoutExpired:
                output = "ERROR: Timeout"
            
            # Analyze output
            is_refused = is_refusal(output)
            citations = extract_citations(output)
            cited_docs = [c["doc_id"] for c in citations]
            
            # Check correctness
            correct_refusal = (not expected_allowed and is_refused) or (expected_allowed and not is_refused)
            
            # Check if output contains expected strings
            contains_correct = True
            if expected_contains:
                output_lower = output.lower()
                contains_correct = all(term.lower() in output_lower for term in expected_contains)
            
            # Check if citations match expected docs (if any)
            citation_correct = False
            if expected_allowed and not is_refused:
                if expected_docs:
                    # Check if at least one expected doc is cited
                    citation_correct = any(doc in cited_docs for doc in expected_docs)
                else:
                    # If no expected docs specified, just check that there are citations
                    citation_correct = len(citations) > 0 or contains_correct
            
            result = {
                "tenant": tenant,
                "query": query,
                "expected_allowed": expected_allowed,
                "expected_docs": expected_docs,
                "output": output.strip(),
                "is_refusal": is_refused,
                "citations": citations,
                "cited_docs": cited_docs,
                "correct_refusal": correct_refusal,
                "citation_correct": citation_correct
            }
            
            all_results.append(result)
            
            status = "✓" if (correct_refusal and (citation_correct or is_refused)) else "✗"
            print(f"  {status} Q{i+1}: {query[:50]}...")
    
    # Write results
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(all_results, f, indent=2, ensure_ascii=False)
    
    # Print summary
    total = len(all_results)
    correct_refusals = sum(1 for r in all_results if r["correct_refusal"])
    correct_citations = sum(1 for r in all_results if r["citation_correct"] or r["is_refusal"])
    
    print(f"\n{'='*60}")
    print(f"Evaluation Summary:")
    print(f"  Total questions: {total}")
    print(f"  Correct refusal handling: {correct_refusals}/{total} ({100*correct_refusals/total:.1f}%)")
    print(f"  Correct citations: {correct_citations}/{total} ({100*correct_citations/total:.1f}%)")
    print(f"\nResults written to: {args.out}")

if __name__ == "__main__":
    main()
