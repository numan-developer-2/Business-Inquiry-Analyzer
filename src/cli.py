import argparse
import csv
import json
import logging
import sys
from pathlib import Path

from .config import load_settings, PROJECT_ROOT
from .extractor import Extractor
from .pipeline import Pipeline

import utils.transport
import utils.session
logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger(__name__)

def main():
    parser = argparse.ArgumentParser(description="Business Inquiry Analyzer CLI")
    subparsers = parser.add_subparsers(dest="command", required=True)
    
    run_parser = subparsers.add_parser("run")
    run_parser.add_argument("--dataset", choices=["core", "extended", "both"], default="core")
    run_parser.add_argument("--mode", choices=["simple", "schema"], required=True)
    run_parser.add_argument("--split", choices=["dev", "eval", "all"], required=True)
    run_parser.add_argument("--out", type=Path, default=PROJECT_ROOT / "outputs")
    run_parser.add_argument("--input", type=Path)
    run_parser.add_argument("--verbose", action="store_true")
    run_parser.add_argument("--no-cache", action="store_true")

    args = parser.parse_args()

    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    try:
        settings = load_settings()
    except Exception as e:
        logger.error(f"Config error: {e}")
        sys.exit(1)

    extractor = Extractor(settings, args.out / "cache", no_cache=args.no_cache)
    pipeline = Pipeline(settings, extractor)

    datasets_to_process = []
    if args.input:
        datasets_to_process.append(("custom", args.input))
    else:
        if args.dataset in ["core", "both"]:
            datasets_to_process.append(("core", PROJECT_ROOT / "data" / "inquiries.csv"))
        if args.dataset in ["extended", "both"]:
            datasets_to_process.append(("extended", PROJECT_ROOT / "data" / "inquiries_extended.csv"))

    for ds_name, ds_path in datasets_to_process:
        logger.info(f"Processing {ds_name} dataset ({args.split} split) in {args.mode} mode...")
        results = pipeline.run(ds_path, args.mode, args.split)
        
        base_name = f"records_{ds_name}_{args.mode}_{args.split}"
        
        # Save CSV
        csv_out = args.out / f"{base_name}.csv"
        if results:
            with open(csv_out, "w", encoding="utf-8", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=results[0].keys())
                writer.writeheader()
                writer.writerows(results)
        
        # Save JSON
        json_out = args.out / f"{base_name}.json"
        with open(json_out, "w", encoding="utf-8") as f:
            json.dump(results, f, indent=2, default=str)
            
        if args.mode == "schema":
            schema_out = args.out / "records_schema.json"
            with open(schema_out, "w", encoding="utf-8") as f:
                json.dump(results, f, indent=2, default=str)

        logger.info(f"Results saved to {args.out}")

if __name__ == "__main__":
    main()
