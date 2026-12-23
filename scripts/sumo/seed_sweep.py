#!/usr/bin/env python3
"""Run the twelve committed scenarios for several random seeds, one simulation at a time.

The committed rerun (`results/reproduction-2026-09-12/`) uses one seed, 42. This
script repeats the same scenarios, at the same thresholds and horizon and on the
same SUMO version, for seeds 42 and 1-5, and writes into `--output`:

* `seed_sweep.csv`: one row per seed, period and strategy, with the difference
  against the do-nothing run of the same seed and period;
* `summary.md`: the per-seed differences as tables, and how many seeds agree on
  the sign;
* `sweep_manifest.json`: simulator version, parameters, input and code hashes.

    pip install eclipse-sumo==1.24.0 traci==1.24.0      # and set SUMO_HOME
    python scripts/sumo/seed_sweep.py                    # 72 runs, about 20 s each
    python scripts/sumo/seed_sweep.py --check            # ~0 s, no SUMO needed

Raw outputs stay under `--work` (git-ignored). A run that already finished there
is reused, so the sweep can be stopped and resumed, or split with `--seeds`; the
tables are written once all seeds are present.
"""
import argparse
import csv
from dataclasses import asdict
import hashlib
import io
import json
from pathlib import Path
import shutil

from control import Parameters, SCENARIOS
from run_scenarios import resolve_sumo, run_one

ROOT = Path(__file__).resolve().parents[2]
REFERENCE = ROOT / "results" / "reproduction-2026-09-12" / "summary.csv"
OUTPUT = ROOT / "results" / "seed-sweep-2026-12-23"
SUMO_VERSION = "SUMO 1.24.0"
SEEDS = (42, 1, 2, 3, 4, 5)
PERIODS = ("peak", "offpeak")
STRATEGIES = tuple(s for s in SCENARIOS if s != "base")
EDGE = "net_total_timeloss_veh_s"
ENTRY = "tripinfo_completed_depart_delay_s"
# Copied unchanged from each run's metrics.json.
MEASURED = (EDGE, ENTRY, "departed", "arrived", "remaining_expected", "simulation_end_s",
            "teleport_starts", "collision_vehicle_events", "vsl_activation_count",
            "rm_activation_count")
HASHED = ("scripts/sumo/run_scenarios.py", "scripts/sumo/control.py", "scripts/sumo/metrics.py",
          "sumo/peak/aye_bottleneck_net.xml", "sumo/peak/peak_demand_rou.xml",
          "sumo/offpeak/aye_bottleneck_net.xml", "sumo/offpeak/offpeak_demand_rou.xml")


def simulate(work, seed, period, scenario, binary, home):
    """Run one scenario, or reuse a finished run with the same parameters."""
    params = asdict(Parameters(seed=seed))
    folder = Path(work) / f"seed-{seed}" / f"{period}_{scenario}"
    if not (folder / "provenance.json").exists():
        if folder.exists():
            shutil.rmtree(folder)  # left behind by an interrupted run
        run_one((period, scenario, str(folder.parent), binary, home, params, True))
    provenance = json.loads((folder / "provenance.json").read_text(encoding="utf-8"))
    if provenance["parameters"] != params:
        raise RuntimeError(f"{folder} was run with other parameters; use a new --work directory")
    if provenance["sumo_version"] != SUMO_VERSION:
        raise RuntimeError(f"{folder} was run on {provenance['sumo_version']}, not {SUMO_VERSION}")
    return json.loads((folder / "metrics.json").read_text(encoding="utf-8"))


def derive(measured):
    """Differences against the same seed's do-nothing run. `measured` maps (seed, period, scenario)."""
    rows = []
    for seed in SEEDS:
        for period in PERIODS:
            edge = {s: float(measured[seed, period, s][EDGE]) for s in SCENARIOS}
            both = {s: round(edge[s] + float(measured[seed, period, s][ENTRY]), 2) for s in SCENARIOS}
            for s in SCENARIOS:
                rows.append({
                    "seed": seed, "period": period, "scenario": s,
                    **{k: measured[seed, period, s][k] for k in MEASURED},
                    "edge_plus_entry_veh_s": both[s],
                    "edge_vs_base_veh_s": round(edge[s] - edge["base"], 1),
                    "edge_vs_base_pct": round(100 * (edge[s] / edge["base"] - 1), 2),
                    "edge_plus_entry_vs_base_veh_s": round(both[s] - both["base"], 2),
                    "edge_plus_entry_vs_base_pct": round(100 * (both[s] / both["base"] - 1), 2),
                })
    return rows


def csv_text(rows):
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buffer.getvalue()


def differences(rows, period, scenario, measure):
    """Percent against do-nothing, one unrounded value per seed, in the order of SEEDS."""
    column = {"edge": EDGE, "edge_plus_entry": "edge_plus_entry_veh_s"}[measure]
    total = {(int(r["seed"]), r["scenario"]): float(r[column]) for r in rows if r["period"] == period}
    return [100 * (total[seed, scenario] / total[seed, "base"] - 1) for seed in SEEDS]


def verdict(values):
    below, above = sum(v < 0 for v in values), sum(v > 0 for v in values)
    if below == len(values):
        return f"lower in all {len(values)}"
    if above == len(values):
        return f"higher in all {len(values)}"
    return f"mixed: lower in {below}, higher in {above}"


def lowest(rows, period, seed, column):
    mine = [r for r in rows if r["period"] == period and int(r["seed"]) == seed]
    return min(mine, key=lambda r: float(r[column]))["scenario"]


MEASURES = (("edge", EDGE, "Edge time loss"),
            ("edge_plus_entry", "edge_plus_entry_veh_s", "Edge time loss plus entry delay"))


def summary_text(rows):
    n = len(SEEDS)
    lines = [
        "# Seed sweep: which differences against do-nothing hold", "",
        f"The twelve committed scenarios, rerun for seeds {', '.join(map(str, SEEDS))} on {SUMO_VERSION} at the "
        "original thresholds and the full horizon. Network, demand and scheduled departures are the same in "
        "every run; the seed only changes SUMO's random draws, such as each driver's speed factor. Each percentage compares a strategy with the "
        "`base` (do-nothing) run of the same seed and period; negative means less delay than doing nothing.", "",
        f"With {n} seeds this shows whether a sign repeats. It is not a significance test, and the spread over "
        "seeds says nothing about errors in the demand counts or the calibration.", "",
        "## Sign and range over the seeds", "",
        "| Period | Measure | Strategy | Against `base` | Lowest | Highest |", "|---|---|---|---|---:|---:|"]
    for period in PERIODS:
        for measure, _, title in MEASURES:
            for s in STRATEGIES:
                values = differences(rows, period, s, measure)
                lines.append(f"| {period} | {title} | `{s}` | {verdict(values)} | "
                             f"{min(values):+.2f}% | {max(values):+.2f}% |")
    for measure, column, title in MEASURES:
        lines += ["", f"## {title}, per seed", "",
                  "| Period | Seed | `base` (veh-s) | " + " | ".join(f"`{s}`" for s in STRATEGIES)
                  + " | Lowest of the six |", "|---|---:|---:|" + "---:|" * len(STRATEGIES) + "---|"]
        for period in PERIODS:
            per_strategy = {s: differences(rows, period, s, measure) for s in STRATEGIES}
            for i, seed in enumerate(SEEDS):
                base = next(r for r in rows if r["period"] == period and int(r["seed"]) == seed
                            and r["scenario"] == "base")
                lines.append(f"| {period} | {seed} | {float(base[column]):,.1f} | "
                             + " | ".join(f"{per_strategy[s][i]:+.2f}%" for s in STRATEGIES)
                             + f" | `{lowest(rows, period, seed, column)}` |")
    lines += ["", "Generated from `seed_sweep.csv` by `scripts/sumo/seed_sweep.py`; do not edit by hand. The raw "
              "XML of seeds 1-5 is not committed. The seed 42 rows equal "
              "`../reproduction-2026-09-12/summary.csv`, whose raw XML is.", ""]
    return "\n".join(lines)


def text_sha256(path):
    """Hash with LF line endings, so a CRLF checkout of the same file gives the same digest."""
    return hashlib.sha256(Path(path).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def manifest_value():
    return {"sumo_version": SUMO_VERSION, "seeds": list(SEEDS),
            "parameters_except_seed": {k: v for k, v in asdict(Parameters()).items() if k != "seed"},
            "sha256_lf": {name: text_sha256(ROOT / name) for name in HASHED}}


def read_csv(path):
    with Path(path).open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def check(output=OUTPUT, reference=REFERENCE):
    """Problems with the committed sweep; an empty list means PASS. Needs no simulator."""
    output = Path(output)
    rows = read_csv(output / "seed_sweep.csv")
    keys = [(int(r["seed"]), r["period"], r["scenario"]) for r in rows]
    if keys != [(seed, p, s) for seed in SEEDS for p in PERIODS for s in SCENARIOS]:
        return ["seed_sweep.csv does not hold exactly one row per seed, period and strategy, in order"]
    problems = []
    measured = dict(zip(keys, rows))
    if csv_text(derive(measured)) != (output / "seed_sweep.csv").read_text(encoding="utf-8"):
        problems.append("the difference columns of seed_sweep.csv do not follow from its measured columns")
    committed = {(r["period"], r["scenario"]): r for r in read_csv(reference)}
    for (seed, period, s), row in measured.items():
        if int(row["remaining_expected"]) or row["departed"] != row["arrived"]:
            problems.append(f"seed {seed} {period}_{s}: demand did not clear, so its totals are truncated")
        if seed == 42:
            problems += [f"seed 42 {period}_{s}: {k} is {row[k]}, the committed run has {committed[period, s][k]}"
                         for k in MEASURED if row[k] != committed[period, s][k]]
    if summary_text(rows) != (output / "summary.md").read_text(encoding="utf-8"):
        problems.append("summary.md does not follow from seed_sweep.csv")
    recorded = json.loads((output / "sweep_manifest.json").read_text(encoding="utf-8"))
    if recorded != manifest_value():
        problems.append("the runner, controls, metrics, inputs or parameters changed since the sweep; run it again")
    return problems


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true", help="verify the committed tables; no simulation")
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--work", type=Path, default=ROOT / "runs" / "seed-sweep")
    parser.add_argument("--seeds", type=int, nargs="+", choices=SEEDS, default=SEEDS,
                        help="simulate only these seeds now; the tables wait until all are present")
    parser.add_argument("--sumo-binary")
    parser.add_argument("--sumo-home")
    args = parser.parse_args(argv)
    if not args.check:
        binary, home = resolve_sumo(args.sumo_binary, args.sumo_home)
        measured = {}
        for seed in args.seeds:
            for period in PERIODS:
                for s in SCENARIOS:
                    m = measured[seed, period, s] = simulate(args.work.resolve(), seed, period, s, binary, home)
                    print(f"seed {seed} {period}_{s}: edge {m[EDGE]:,.1f}, entry {m[ENTRY]:,.1f} veh-s", flush=True)
        if set(args.seeds) != set(SEEDS):
            print("Tables not written: run again without --seeds to collect all seeds")
            return 0
        rows = derive(measured)
        args.output.mkdir(parents=True, exist_ok=True)
        for name, text in (("seed_sweep.csv", csv_text(rows)), ("summary.md", summary_text(rows)),
                           ("sweep_manifest.json", json.dumps(manifest_value(), indent=2) + "\n")):
            (args.output / name).write_text(text, encoding="utf-8", newline="\n")
    problems = check(args.output)
    if problems:
        print("FAIL:\n  " + "\n  ".join(problems))
        return 1
    print(f"PASS: {args.output.name}: {len(SEEDS)} seeds x 12 scenarios, tables follow from the CSV, "
          "seed 42 equals the committed run")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
