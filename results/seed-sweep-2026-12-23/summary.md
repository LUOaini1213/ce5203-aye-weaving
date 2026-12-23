# Seed sweep: which differences against do-nothing hold

The twelve committed scenarios, rerun for seeds 42, 1, 2, 3, 4, 5 on SUMO 1.24.0 at the original thresholds and the full horizon. Network, demand and scheduled departures are the same in every run; the seed only changes SUMO's random draws, such as each driver's speed factor. Each percentage compares a strategy with the `base` (do-nothing) run of the same seed and period; negative means less delay than doing nothing.

With 6 seeds this shows whether a sign repeats. It is not a significance test, and the spread over seeds says nothing about errors in the demand counts or the calibration.

## Sign and range over the seeds

| Period | Measure | Strategy | Against `base` | Lowest | Highest |
|---|---|---|---|---:|---:|
| peak | Edge time loss | `vsl` | mixed: lower in 2, higher in 4 | -2.84% | +5.25% |
| peak | Edge time loss | `vsl_up` | mixed: lower in 2, higher in 4 | -3.21% | +11.15% |
| peak | Edge time loss | `rm` | lower in all 6 | -54.98% | -48.34% |
| peak | Edge time loss | `vsl_rm` | mixed: lower in 3, higher in 3 | -3.84% | +3.05% |
| peak | Edge time loss | `vsl_up_rm` | lower in all 6 | -51.27% | -36.50% |
| peak | Edge time loss plus entry delay | `vsl` | higher in all 6 | +65.67% | +96.61% |
| peak | Edge time loss plus entry delay | `vsl_up` | mixed: lower in 3, higher in 3 | -5.87% | +4.99% |
| peak | Edge time loss plus entry delay | `rm` | mixed: lower in 1, higher in 5 | -5.61% | +33.24% |
| peak | Edge time loss plus entry delay | `vsl_rm` | higher in all 6 | +66.94% | +100.36% |
| peak | Edge time loss plus entry delay | `vsl_up_rm` | higher in all 6 | +1.79% | +29.09% |
| offpeak | Edge time loss | `vsl` | higher in all 6 | +34.62% | +54.68% |
| offpeak | Edge time loss | `vsl_up` | mixed: lower in 2, higher in 4 | -6.15% | +32.31% |
| offpeak | Edge time loss | `rm` | lower in all 6 | -38.09% | -28.62% |
| offpeak | Edge time loss | `vsl_rm` | mixed: lower in 1, higher in 5 | -6.50% | +25.13% |
| offpeak | Edge time loss | `vsl_up_rm` | lower in all 6 | -20.43% | -7.36% |
| offpeak | Edge time loss plus entry delay | `vsl` | higher in all 6 | +229.14% | +386.29% |
| offpeak | Edge time loss plus entry delay | `vsl_up` | mixed: lower in 2, higher in 4 | -12.78% | +58.73% |
| offpeak | Edge time loss plus entry delay | `rm` | higher in all 6 | +61.63% | +169.90% |
| offpeak | Edge time loss plus entry delay | `vsl_rm` | higher in all 6 | +287.44% | +443.46% |
| offpeak | Edge time loss plus entry delay | `vsl_up_rm` | higher in all 6 | +180.80% | +296.39% |

## Edge time loss, per seed

| Period | Seed | `base` (veh-s) | `vsl` | `vsl_up` | `rm` | `vsl_rm` | `vsl_up_rm` | Lowest of the six |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| peak | 42 | 183,708.2 | +4.97% | +0.60% | -54.98% | +3.05% | -44.23% | `rm` |
| peak | 1 | 176,563.2 | +5.25% | +11.15% | -48.34% | -3.35% | -36.50% | `rm` |
| peak | 2 | 195,423.4 | -2.48% | -0.97% | -53.54% | -3.84% | -51.27% | `rm` |
| peak | 3 | 185,152.8 | +1.34% | -3.21% | -54.48% | -2.23% | -48.61% | `rm` |
| peak | 4 | 190,129.0 | +0.09% | +5.29% | -52.80% | +0.95% | -46.06% | `rm` |
| peak | 5 | 192,247.4 | -2.84% | +0.34% | -50.77% | +0.43% | -43.68% | `rm` |
| offpeak | 42 | 130,361.1 | +40.31% | -6.15% | -36.09% | -6.50% | -19.23% | `rm` |
| offpeak | 1 | 118,592.8 | +54.68% | +13.64% | -28.62% | +25.13% | -9.96% | `rm` |
| offpeak | 2 | 125,433.5 | +42.46% | +9.05% | -32.77% | +11.26% | -10.52% | `rm` |
| offpeak | 3 | 133,975.4 | +37.48% | -5.80% | -38.09% | +11.11% | -20.43% | `rm` |
| offpeak | 4 | 129,723.4 | +34.62% | +3.38% | -34.61% | +7.53% | -19.16% | `rm` |
| offpeak | 5 | 120,672.9 | +47.40% | +32.31% | -29.79% | +14.90% | -7.36% | `rm` |

## Edge time loss plus entry delay, per seed

| Period | Seed | `base` (veh-s) | `vsl` | `vsl_up` | `rm` | `vsl_rm` | `vsl_up_rm` | Lowest of the six |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| peak | 42 | 829,343.9 | +84.41% | -5.87% | +14.64% | +90.57% | +12.39% | `vsl_up` |
| peak | 1 | 800,826.9 | +88.44% | +4.65% | +25.76% | +86.69% | +16.57% | `base` |
| peak | 2 | 930,772.6 | +65.67% | -1.64% | +11.81% | +66.94% | +6.07% | `vsl_up` |
| peak | 3 | 776,946.0 | +96.61% | -5.50% | +33.24% | +100.36% | +29.09% | `vsl_up` |
| peak | 4 | 902,965.2 | +75.43% | +4.30% | -5.61% | +74.18% | +8.08% | `rm` |
| peak | 5 | 847,444.6 | +83.24% | +4.99% | +3.74% | +89.39% | +1.79% | `base` |
| offpeak | 42 | 216,563.5 | +302.41% | -12.78% | +141.23% | +443.46% | +277.10% | `vsl_up` |
| offpeak | 1 | 223,729.2 | +270.40% | +6.39% | +139.14% | +361.26% | +232.49% | `base` |
| offpeak | 2 | 185,450.4 | +386.29% | +23.30% | +169.90% | +422.91% | +296.39% | `base` |
| offpeak | 3 | 228,780.8 | +229.14% | -2.92% | +61.63% | +287.44% | +188.14% | `vsl_up` |
| offpeak | 4 | 220,652.8 | +269.59% | +14.88% | +119.52% | +337.65% | +180.80% | `base` |
| offpeak | 5 | 195,577.8 | +308.23% | +58.73% | +154.30% | +408.93% | +231.59% | `base` |

Generated from `seed_sweep.csv` by `scripts/sumo/seed_sweep.py`; do not edit by hand. The raw XML of seeds 1-5 is not committed. The seed 42 rows equal `../reproduction-2026-09-12/summary.csv`, whose raw XML is.
