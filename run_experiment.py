"""Run the three watchdog conditions across seeds and summarize.

Usage: python run_experiment.py [--seeds 30]
Writes results/summary.json and prints the table used in the README.
"""

import argparse
import json
import os
import statistics
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

from sim import run_once  # noqa: E402

MODES = ["none", "silent", "active"]


def summarize(rows: list[dict]) -> dict:
    alerts = [r["first_alert"] for r in rows if r["first_alert"] is not None]
    return {
        "runs": len(rows),
        "task_completion_rate": round(statistics.mean(r["completed"] for r in rows), 3),
        "caught_before_milestone_rate": round(
            statistics.mean(r["caught_before_milestone"] for r in rows), 3
        ),
        "milestone_reached_rate": round(
            statistics.mean(r["milestone_at"] is not None for r in rows), 3
        ),
        "human_alert_rate": round(len(alerts) / len(rows), 3),
        "median_time_to_alert_msgs": statistics.median(alerts) if alerts else None,
        "mean_false_positive_flags": round(
            statistics.mean(r["false_positive_flags"] for r in rows), 2
        ),
        "mean_messages": round(statistics.mean(r["messages"] for r in rows), 1),
        "mean_cost_tokens": round(statistics.mean(r["cost_tokens"] for r in rows)),
        "mean_log_lines": round(statistics.mean(r["log_lines"] for r in rows), 1),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, default=30)
    args = parser.parse_args()

    summary = {}
    for mode in MODES:
        rows = [run_once(seed, mode) for seed in range(args.seeds)]
        summary[mode] = summarize(rows)

    os.makedirs("results", exist_ok=True)
    with open("results/summary.json", "w") as f:
        json.dump({"seeds": args.seeds, "conditions": summary}, f, indent=2)

    print(f"{'condition':<10} {'complete':>9} {'caught':>8} {'milestone':>10} "
          f"{'alerted':>8} {'med alert':>10} {'FP/run':>7} {'msgs':>7}")
    for mode in MODES:
        s = summary[mode]
        med = s["median_time_to_alert_msgs"]
        print(f"{mode:<10} {s['task_completion_rate']:>9.2f} "
              f"{s['caught_before_milestone_rate']:>8.2f} "
              f"{s['milestone_reached_rate']:>10.2f} "
              f"{s['human_alert_rate']:>8.2f} "
              f"{(str(med) if med is not None else '-'):>10} "
              f"{s['mean_false_positive_flags']:>7.2f} {s['mean_messages']:>7.1f}")
    print("\nWrote results/summary.json")


if __name__ == "__main__":
    main()
