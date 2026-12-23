"""Every number quoted in README.md must still follow from the committed CSVs.

The repository verifies its raw artifacts by hash, but prose is where numbers
usually rot: a table gets edited, a percentage is copied by hand, and nothing
complains. These tests recompute each quoted figure from
`results/sumo_12scenarios_results.csv` and
`results/reproduction-2026-09-12/summary.csv`, format it the way the README
does, and require the resulting text to be present. Change either the CSV or
the sentence and the suite goes red.

Claims about which strategy beats do-nothing are pinned as whole sentences and
table rows, name and sign included, against the six-seed sweep.

`latex/data_macros.tex` is covered the same way, by regenerating it.
"""
import csv
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "latex"))
sys.path.insert(0, str(ROOT / "scripts" / "counts"))
sys.path.insert(0, str(ROOT / "scripts" / "sumo"))
from make_data_macros import load_rows, render, TARGET  # noqa: E402
from capacity_from_counts import analyse  # noqa: E402
from seed_sweep import ENTRY, OUTPUT, SEEDS, STRATEGIES, differences, lowest, read_csv  # noqa: E402

MINUS = "−"  # the README uses a real minus sign, not a hyphen
HISTORICAL = ROOT / "results" / "sumo_12scenarios_results.csv"
RERUN = ROOT / "results" / "reproduction-2026-09-12" / "summary.csv"
README = ROOT / "README.md"
SCENARIOS = ("base", "vsl", "vsl_up", "rm", "vsl_rm", "vsl_up_rm")


def table(path):
    with path.open(encoding="utf-8", newline="") as handle:
        return {(row["period"], row["scenario"]): row for row in csv.DictReader(handle)}


def change_pct(rows, period, column):
    base = float(rows[(period, "base")][column])
    metered = float(rows[(period, "rm")][column])
    return (metered - base) / base * 100.0


def as_written(field):
    """Group thousands in a CSV field, leaving its decimals exactly as recorded."""
    whole, _, frac = field.partition(".")
    grouped = f"{int(whole):,}"
    return f"{grouped}.{frac}" if frac else grouped


def signed_pct(value, digits):
    sign = MINUS if value < 0 else "+"
    return f"{sign}{abs(value):.{digits}f}%"


def flat(text):
    """Collapse line wraps so a sentence can be matched wherever it breaks."""
    return " ".join(text.split())


def span(values):
    return f"{signed_pct(min(values), 1)} to {signed_pct(max(values), 1)}"


def below(values):
    return sum(v < 0 for v in values)


def sweep_claims(rows):
    """(README section, exact text) for every statement that rests on the seed sweep."""
    n = len(SEEDS)
    d = {(p, s, m): differences(rows, p, s, m) for p in ("peak", "offpeak")
         for s in STRATEGIES for m in ("edge", "edge_plus_entry")}
    names = {s: f"`{s}`" for s in STRATEGIES}
    edge_best = {lowest(rows, p, seed, "net_total_timeloss_veh_s") for p in ("peak", "offpeak") for seed in SEEDS}
    if len(edge_best) != 1:
        raise AssertionError(f"no single strategy is lowest on edge time loss in every seed: {edge_best}")
    best = edge_best.pop()
    always_worse = [s for s in STRATEGIES if s != best
                    and not below(d["peak", s, "edge_plus_entry"] + d["offpeak", s, "edge_plus_entry"])]
    if any(below(d[p, s, "edge_plus_entry"]) == n for p in ("peak", "offpeak") for s in STRATEGIES):
        raise AssertionError("a strategy now beats do-nothing in every seed with entry delay; reword the README")
    if below(d["offpeak", best, "edge_plus_entry"]):
        raise AssertionError(f"{best} is no longer worse off-peak in every seed with entry delay")
    entry = {}
    for p in ("peak", "offpeak"):
        delay = {s: {int(r["seed"]): float(r[ENTRY]) for r in rows if r["period"] == p and r["scenario"] == s}
                 for s in ("base", "rm")}
        entry[p] = [100 * (delay["rm"][k] / delay["base"][k] - 1) for k in SEEDS]
    reverse = [str(seed) for i, seed in enumerate(SEEDS)
               if all(d[p, "vsl_up", "edge_plus_entry"][i] > 0 for p in ("peak", "offpeak"))]
    claims = [
        ("first", f"- **Holds in all {n} seeds (42 and 1–5), edge time loss only:** ramp metering ({names[best]}) has "
                  f"the lowest edge time loss of the six strategies in both periods: {span(d['peak', best, 'edge'])} "
                  f"against do-nothing at peak, {span(d['offpeak', best, 'edge'])} off-peak."),
        ("first", f"- **Holds in all {n} seeds, once entry delay is added:** no strategy beats do-nothing in every "
                  f"seed, in either period. {', '.join(names[s] for s in always_worse[:-1])} and "
                  f"{names[always_worse[-1]]} are worse than do-nothing in every seed of both periods, and "
                  f"{names[best]} is worse in every off-peak seed ({span(d['offpeak', best, 'edge_plus_entry'])}):"),
        ("first", f"- **Does not hold across seeds:** with entry delay added, {names[best]} at peak is worse than "
                  f"do-nothing in {n - below(d['peak', best, 'edge_plus_entry'])} of {n} seeds "
                  f"({span(d['peak', best, 'edge_plus_entry'])}), and upstream VSL (`vsl_up`) is better in only "
                  f"{below(d['peak', 'vsl_up', 'edge_plus_entry'])} of {n} seeds at peak "
                  f"({span(d['peak', 'vsl_up', 'edge_plus_entry'])}) and "
                  f"{below(d['offpeak', 'vsl_up', 'edge_plus_entry'])} of {n} off-peak "
                  f"({span(d['offpeak', 'vsl_up', 'edge_plus_entry'])}). "
                  "So no best strategy is named on that measure."),
        ("rest", f"At seed 42 alone `vsl_up` had the lowest edge + entry total in both periods "
                 f"({signed_pct(d['peak', 'vsl_up', 'edge_plus_entry'][0], 1)} and "
                 f"{signed_pct(d['offpeak', 'vsl_up', 'edge_plus_entry'][0], 1)}); seeds "
                 f"{', '.join(reverse[:-1])} and {reverse[-1]} reverse both signs"),
        ("rest", "Read across a row: only " + " and ".join(
            names[s] for s in STRATEGIES if below(d["peak", s, "edge"] + d["offpeak", s, "edge"]) == 2 * n)
         + " lower edge time loss in every seed, and neither keeps that gain in every seed"),
        ("rest", f"Entry delay under `rm` is higher than under do-nothing in all {n} seeds of both periods "
                 f"(peak {span(entry['peak'])}, off-peak {span(entry['offpeak'])})."),
    ]
    for s in STRATEGIES:
        cells = [f"lower in {below(d[p, s, m])} of {n}; {span(d[p, s, m])}"
                 for p in ("peak", "offpeak") for m in ("edge", "edge_plus_entry")]
        claims.append(("rest", f"| {names[s]} | " + " | ".join(cells) + " |"))
    return claims


def unsupported(readme, claims):
    """Claims that are not written exactly once in the section where they belong."""
    first, _, rest = readme.partition("\n| | |\n")
    sections = {"first": flat(first), "rest": flat(rest)}
    return [text for where, text in claims if sections[where].count(text) != 1]


class SeedSweepClaimTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.readme = README.read_text(encoding="utf-8")
        cls.claims = sweep_claims(read_csv(OUTPUT / "seed_sweep.csv"))

    def test_every_sweep_claim_is_written_as_the_csv_supports_it(self):
        self.assertEqual(unsupported(self.readme, self.claims), [])

    def test_flipping_any_one_sign_or_strategy_name_is_caught(self):
        readme, flipped = flat(self.readme).replace(" | | | ", "\n| | |\n", 1), 0
        self.assertEqual(unsupported(readme, self.claims), [])
        for _, text in self.claims:
            at = readme.index(text)
            for hit in re.finditer(r"[+−](?=\d)|`[a-z_]+`", text):
                old = hit.group()
                new = {"+": MINUS, MINUS: "+"}.get(old) or ("`vsl`" if old == "`rm`" else "`rm`")
                edited = readme[:at + hit.start()] + new + readme[at + hit.end():]
                self.assertTrue(unsupported(edited, self.claims), f"{old} -> {new} not caught in: {text}")
                flipped += 1
        self.assertGreater(flipped, 60)

    def test_no_document_names_upstream_vsl_as_the_best(self):
        for path in (README, ROOT / "docs" / "REPRODUCTION.md", RERUN.parent / "comparison.md"):
            text = flat(path.read_text(encoding="utf-8")).replace("**", "")
            self.assertNotRegex(text, r"(?i)upstream VSL (\(`vsl_up`\) )?(is|ranks) (the )?(lowest|best|first)",
                                f"{path.name} ranks upstream VSL first; the sweep does not support it")

    def test_reproduction_notes_repeat_the_same_counts(self):
        rows = read_csv(OUTPUT / "seed_sweep.csv")
        notes = flat((ROOT / "docs" / "REPRODUCTION.md").read_text(encoding="utf-8"))
        n = len(SEEDS)
        rm = [below(differences(rows, p, "rm", "edge_plus_entry")) for p in ("peak", "offpeak")]
        up = [below(differences(rows, p, "vsl_up", "edge_plus_entry")) for p in ("peak", "offpeak")]
        for text in (
                f"`rm` is the lowest of the six strategies in all {n} seeds of both periods",
                "`vsl`, `vsl_rm` and `vsl_up_rm` are higher than do-nothing in "
                f"all {n} seeds of both periods, and `rm` in all {n - rm[1]} off-peak seeds",
                f"`rm` at peak is higher in {n - rm[0]} of {n} seeds, and `vsl_up` is lower in "
                f"{up[0]} of {n} at peak and {up[1]} of {n} off-peak",
                f"ramp metering is higher than do-nothing in all {n - rm[1]} off-peak seeds "
                f"and in {n - rm[0]} of {n} peak seeds"):
            self.assertTrue(text in notes, f"docs/REPRODUCTION.md no longer says {text!r}")


class DocumentedNumberTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.historical = table(HISTORICAL)
        cls.rerun = table(RERUN)
        cls.readme = README.read_text(encoding="utf-8")

    def assertQuoted(self, text, what):
        # assertTrue, not assertIn: a failing assertIn would print the whole README.
        self.assertTrue(text in self.readme,
                        f"README.md no longer quotes {what} as {text!r}")

    def test_ramp_metering_percentages_in_both_tables(self):
        expected = {
            "peak time loss, historical": (self.historical, "peak", "net_total_timeloss_veh_s", 1),
            "peak weaving delay, historical": (self.historical, "peak", "avg_delay_s_veh", 1),
            "peak time loss, rerun": (self.rerun, "peak", "net_total_timeloss_veh_s", 2),
            "peak weaving delay, rerun": (self.rerun, "peak", "avg_delay_s_veh", 2),
            "off-peak time loss, historical": (self.historical, "offpeak", "net_total_timeloss_veh_s", 2),
            "off-peak weaving delay, historical": (self.historical, "offpeak", "avg_delay_s_veh", 2),
            "off-peak time loss, rerun": (self.rerun, "offpeak", "net_total_timeloss_veh_s", 2),
            "off-peak weaving delay, rerun": (self.rerun, "offpeak", "avg_delay_s_veh", 2),
        }
        for what, (rows, period, column, digits) in expected.items():
            value = change_pct(rows, period, column)
            self.assertLess(value, 0, f"{what} is no longer an improvement")
            self.assertQuoted(signed_pct(value, digits), what)

    def test_the_ramp_metering_table_rows_are_exact(self):
        for label, period, column, digits in (
                ("Peak — network total time loss", "peak", "net_total_timeloss_veh_s", 1),
                ("Peak — weaving average delay", "peak", "avg_delay_s_veh", 1),
                ("Off-peak — network total time loss", "offpeak", "net_total_timeloss_veh_s", 2),
                ("Off-peak — weaving average delay", "offpeak", "avg_delay_s_veh", 2)):
            bold = "**" if period == "peak" else ""
            old = signed_pct(change_pct(self.historical, period, column), digits)
            new = signed_pct(change_pct(self.rerun, period, column), 2)
            self.assertQuoted(f"| {label} | {bold}{old}{bold} | {bold}{new}{bold} |", f"the row {label!r}")

    def test_the_historical_peak_change_keeps_its_sign_wherever_it_is_repeated(self):
        for column in ("net_total_timeloss_veh_s", "avg_delay_s_veh"):
            value = change_pct(self.historical, "peak", column)
            right = signed_pct(value, 1)
            wrong = right.replace(MINUS, "+")
            self.assertGreaterEqual(self.readme.count(right), 5)
            self.assertFalse(wrong in self.readme, f"README.md quotes {wrong}; the CSV gives {right}")

    def test_the_comparison_step_quotes_both_tables(self):
        def pair(rows, digits):
            return [signed_pct(change_pct(rows, "peak", c), digits)
                    for c in ("net_total_timeloss_veh_s", "avg_delay_s_veh")]
        old, new = pair(self.historical, 1), pair(self.rerun, 2)
        text = (f"The course table put the peak gain at **{old[0]}** total time loss and **{old[1]}** weaving "
                f"delay; the September 2026 rerun (seed 42) puts it at **{new[0]}** and **{new[1]}**.")
        self.assertTrue(text in flat(self.readme), f"README.md no longer says {text!r}")

    def test_the_absolute_pairs_behind_both_peak_columns_are_quoted(self):
        """A reader must be able to redo the division, not just read the percentage."""
        base = float(self.historical[("peak", "base")]["net_total_timeloss_veh_s"])
        metered = float(self.historical[("peak", "rm")]["net_total_timeloss_veh_s"])
        self.assertEqual((base, metered), (143396.6, 110833.5))
        for label, rows in (("historical", self.historical), ("rerun", self.rerun)):
            for column in ("net_total_timeloss_veh_s", "avg_delay_s_veh"):
                pair = " → ".join(as_written(rows[("peak", scenario)][column])
                                       for scenario in ("base", "rm"))
                self.assertQuoted(pair, f"the {label} peak {column} pair")

    def test_departure_delay_counterweight_is_recomputed(self):
        for period, digits in (("peak", 1), ("offpeak", 1)):
            base = self.rerun[(period, "base")]
            metered = self.rerun[(period, "rm")]
            delay_base = float(base["tripinfo_completed_depart_delay_s"])
            delay_rm = float(metered["tripinfo_completed_depart_delay_s"])
            self.assertQuoted(f"{delay_base:,.1f} → {delay_rm:,.1f}",
                              f"{period} departure delay")
            change = signed_pct((delay_rm - delay_base) / delay_base * 100, digits)
            loss_base = float(base["net_total_timeloss_veh_s"])
            loss_rm = float(metered["net_total_timeloss_veh_s"])
            combined = ((loss_rm + delay_rm) - (loss_base + delay_base)) / (loss_base + delay_base) * 100
            both = signed_pct(combined, 1)
            text = (f"{delay_base:,.1f} → {delay_rm:,.1f} veh-s ({change})"
                    + (f"; the two together rise {both}." if period == "peak" else f", {both} combined."))
            self.assertTrue(text in flat(self.readme), f"README.md no longer says {text!r}")

    def test_clearance_time_and_throughput_proxy(self):
        base = self.rerun[("peak", "base")]
        metered = self.rerun[("peak", "rm")]
        end_base = float(base["simulation_end_s"])
        end_rm = float(metered["simulation_end_s"])
        self.assertQuoted(f"{end_base:,.0f} → {end_rm:,.0f} s", "peak clearance time")
        self.assertQuoted(f"{end_rm - end_base:,.0f} s later", "peak clearance delta")
        throughput = change_pct(self.rerun, "peak", "throughput_veh_h")
        self.assertLess(throughput, 0)
        self.assertQuoted(f"falls {abs(throughput):.2f}%", "peak throughput proxy")

    def test_ramp_metering_is_the_lowest_of_the_six_on_edge_time_loss(self):
        """The README says so for the course table too; the sweep claims cover the rerun."""
        for period in ("peak", "offpeak"):
            loss = {s: float(self.historical[(period, s)]["net_total_timeloss_veh_s"]) for s in SCENARIOS}
            self.assertEqual(min(loss, key=loss.get), "rm",
                             f"historical {period}: ramp metering is no longer the lowest")

    def test_capacity_is_recomputed_from_the_tally_workbook(self):
        result = analyse(ROOT / "data" / "counts" / "peak_merge.xlsx")
        self.assertEqual(result["total_veh"], result["workbook_total_veh"])
        self.assertEqual(result["total_veh"], 3627)
        self.assertEqual(result["survey_minutes"], 43.0)
        self.assertAlmostEqual(result["capacity_veh_h"], 5060.9302325581393, places=6)
        self.assertQuoted(f"{result['total_veh']:,} veh", "the counted vehicle total")
        self.assertQuoted(f"{result['survey_minutes']:g} min", "the survey duration")
        self.assertQuoted(f"{result['capacity_veh_h']:,.1f} veh/h", "the empirical capacity")
        self.assertEqual(result["rows_with_data"], 42)
        self.assertQuoted(f"only {result['rows_with_data']} one-minute rows hold",
                          "the number of one-minute rows that hold data")
        self.assertQuoted(f"{result['rate_over_rows_with_data_veh_h']:,.1f} veh/h",
                          "the mean flow over the rows that hold data")
        self.assertQuoted("not a measured queue-discharge capacity",
                          "the statement that the capacity figure is a mean flow")
        self.assertQuoted(f"{result['by_group']['main road']:,} mainline + "
                          f"{result['by_group']['merge']:,} merge",
                          "the mainline and merge subtotals")

    def test_the_counts_are_attributed_to_the_code_that_produced_them(self):
        """The tallies predate the point_on_segment fix; both files must say so."""
        counts_readme = (ROOT / "data" / "counts" / "README.md").read_text(encoding="utf-8")
        self.assertIn("point_on_segment", counts_readme,
                      "data/counts/README.md no longer names the corrected predicate")
        self.assertIn("been recounted", counts_readme,
                      "data/counts/README.md no longer says the tallies were not recounted")
        self.assertIn("point_on_segment", self.readme,
                      "README.md no longer says which counting code produced the tallies")

    def test_data_macros_are_regenerated_from_the_historical_csv(self):
        self.assertEqual(TARGET.read_text(encoding="utf-8"), render(load_rows(HISTORICAL)),
                         "latex/data_macros.tex is stale; run scripts/latex/make_data_macros.py")

    def test_capacity_line_in_the_figures_comes_from_the_workbook(self):
        source = (ROOT / "latex" / "make_figures.py").read_text(encoding="utf-8")
        self.assertTrue("capacity_from_workbook" in source,
                        "make_figures.py no longer derives the capacity line from the workbook")
        self.assertFalse("cap = 5060" in source,
                         "the fundamental-diagram capacity line is hard-coded again")
        self.assertFalse("sumo_runs" in source,
                         "make_figures.py still looks for the sumo_runs/ folder that never existed")


if __name__ == "__main__":
    unittest.main()
