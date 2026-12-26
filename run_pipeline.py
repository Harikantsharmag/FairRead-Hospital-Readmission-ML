"""
FairRead - run the full pipeline with one command.

    python run_pipeline.py                      # everything, full settings
    python run_pipeline.py --quick              # fast check run (few tuning trials, smaller models)
    python run_pipeline.py --stages fairness    # re-run one stage (earlier stages must exist)
    python run_pipeline.py --from-stage evaluate
    python run_pipeline.py --skip-tuning        # use default parameters from config.yaml

Stages, in order: data, tune, train, evaluate, fairness, ablation, errors, shap, report
Extra stage, only run when asked for: stability (repeats training with 10 seeds)

A --quick run saves to results/quick/ and models/quick/, so it never overwrites the full results.
Owner: Harikant Sharma
"""
import argparse
import sys
import time

from src.pipeline_stages import STAGE_FUNCS, STAGES
from src.utils.config import load_config
from src.utils.logger import get_logger
from src.utils.seed import set_seed


def main() -> None:
    ap = argparse.ArgumentParser(description="Run the FairRead pipeline")
    ap.add_argument("--config", default="configs/config.yaml")
    ap.add_argument("--quick", action="store_true", help="fast check run")
    ap.add_argument("--stages", default=None, help="comma-separated list, e.g. 'fairness,shap'")
    ap.add_argument("--from-stage", default=None, choices=STAGES, help="run this stage and every stage after it")
    ap.add_argument("--skip-tuning", action="store_true", help="use default parameters")
    args = ap.parse_args()

    cfg = load_config(args.config, quick=args.quick)
    if args.skip_tuning:
        cfg["tuning"]["enabled"] = False
    set_seed(cfg["project"]["random_seed"])
    log = get_logger("pipeline", cfg["paths"]["logs"])

    if args.stages:
        stages = [s.strip() for s in args.stages.split(",")]
    elif args.from_stage:
        stages = STAGES[STAGES.index(args.from_stage):]
    else:
        stages = STAGES
    unknown = [s for s in stages if s not in STAGE_FUNCS]
    if unknown:
        sys.exit(f"Unknown stage(s): {unknown}. Choose from {list(STAGE_FUNCS)}")

    log.info("FairRead pipeline started | stages=%s | quick=%s", stages, args.quick)
    t_all = time.time()
    for s in stages:
        t0 = time.time()
        log.info("===== Stage: %s =====", s)
        STAGE_FUNCS[s](cfg)
        log.info("Stage %s finished in %.0fs", s, time.time() - t0)
    log.info("FairRead pipeline finished in %.1f minutes", (time.time() - t_all) / 60)


if __name__ == "__main__":
    main()
