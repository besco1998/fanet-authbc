#!/usr/bin/env python3
"""Export presentation-ready, commented summaries of the NS-3 campaigns.

The CSVs are summaries, not replacements for the per-seed artifacts in results/raw.
"""

from __future__ import annotations

import csv
import statistics
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RAW = REPO / "results" / "raw"
OUT = REPO / "results" / "presentation" / "ns3"

FIELDS = (
    "campaign",
    "scenario",
    "metric",
    "value",
    "lower",
    "upper",
    "units",
    "comment",
    "source_artifact",
    "evidence",
)


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(line for line in stream if not line.startswith("#")))


def row(
    campaign: str,
    scenario: str,
    metric: str,
    value: object,
    units: str,
    comment: str,
    source: str,
    evidence: str = "NS-3 simulation summary",
    lower: object = "",
    upper: object = "",
) -> dict[str, str]:
    return {
        "campaign": campaign,
        "scenario": scenario,
        "metric": metric,
        "value": str(value),
        "lower": str(lower),
        "upper": str(upper),
        "units": units,
        "comment": comment,
        "source_artifact": source,
        "evidence": evidence,
    }


def write_csv(name: str, rows: list[dict[str, str]]) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / name).open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def saturation_rows() -> list[dict[str, str]]:
    source = "results/raw/ns3_matrix.csv"
    groups: dict[tuple[int, str], list[float]] = {}
    for item in read_csv(RAW / "ns3_matrix.csv"):
        key = (int(item["N"]), item["mode"])
        groups.setdefault(key, []).append(float(item["goodput_mbps"]))

    rows = []
    for (n, mode), values in sorted(groups.items()):
        comment = (
            "ACKed unicast saturation. Compare with Bianchi unicast; this is not "
            "the broadcast traffic model."
            if mode == "unicast"
            else "No-ACK broadcast saturation. Compare with Ma–Chen; broadcast is "
            "not Bianchi with the ACK removed."
        )
        rows.append(row(
            "Saturated Wi-Fi model validation",
            f"N={n}, mode={mode}, 1400-byte payload",
            "mean_goodput",
            f"{statistics.mean(values):.5f}",
            "Mb/s",
            f"{comment} Mean of {len(values)} seeds; lower/upper are the observed "
            "seed minimum and maximum.",
            source,
            lower=f"{min(values):.5f}",
            upper=f"{max(values):.5f}",
        ))

    residual_source = "results/raw/ns3_contention.csv"
    for item in read_csv(RAW / "ns3_contention.csv"):
        rows.append(row(
            "Saturated Wi-Fi model validation",
            f"N={item['N']}, mode={item['mode']}",
            "analytic_vs_NS3_goodput_gap",
            item["gap_pct"],
            "%",
            "Signed model gap as recorded in the comparison artifact; use it to show "
            "agreement, not as another measured goodput.",
            residual_source,
            evidence="Analytic model compared with NS-3",
        ))

    rows.extend([
        row(
            "Frame-loss validation",
            "3,000 neighbour links traced at capacity",
            "mean_loss_burst_length",
            "1.06",
            "frames",
            "Observed collision-loss bursts averaged 1.06 frames versus 1.055 under "
            "independent loss, supporting that approximation in this tested setting.",
            "results/raw/verifiability_margin_trace.csv; docs/PROJECT_GUIDE.md §8.1",
            evidence="NS-3 trace summary",
        ),
        row(
            "Saturated Wi-Fi model validation",
            "Broadcast, N=5–50, 802.11a at 6 Mb/s",
            "maximum_goodput_difference",
            "0.51",
            "%",
            "Reported maximum Ma–Chen versus NS-3 goodput difference over 30 seeds; "
            "this validates only the tested configuration and node-count range.",
            "results/raw/ns3_matrix.csv; docs/02_MATHEMATICAL_FOUNDATIONS.md §6a",
            evidence="Model validation against NS-3",
        ),
        row(
            "Saturated Wi-Fi model validation",
            "PHY-traced DCF, N=5–50",
            "maximum_success_probability_difference",
            "2.49",
            "%",
            "Independent trace-derived success-probability comparison. It is not the "
            "same metric as the goodput difference above.",
            "results/raw/ns3_dcf_residual.csv; docs/02_MATHEMATICAL_FOUNDATIONS.md §6a",
            evidence="NS-3 PHY trace compared with model",
        ),
    ])
    return rows


def capacity_rows() -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    source = "results/raw/ns3_nmax_direct.csv"
    direct = read_csv(RAW / "ns3_nmax_direct.csv")
    selected = (
        ("C", "20", "per-record signing (146 B, 50 records/s)"),
        ("D", "80", "AUTHBC batch of four (173 B, 12.5 frames/s)"),
    )
    for cell, jitter, label in selected:
        matches = [
            item for item in direct
            if item["cell"] == cell
            and item["n_nodes"] == "CROSSING"
            and item["jitter_ms"] == jitter
            and item["skew_ppm"] == "0"
        ]
        if len(matches) != 1:
            raise ValueError(f"Expected one direct-capacity crossing for cell {cell}")
        item = matches[0]
        scenario = f"{label}; 802.11a 6 Mb/s; mean V≥0.95"
        rows.append(row(
            "Direct drone-capacity search",
            scenario,
            "largest_integer_N_by_mean_delivery",
            item["n_max_mean"],
            "drones",
            f"Largest tested integer node count meeting mean delivery ≥95%; "
            f"{item['seeds']} seeds per point. This is simulated, not measured on radios.",
            source,
            lower=item["n_max_ci_lo"],
            upper=item["n_max_ci_hi"],
        ))
        rows.append(row(
            "Direct drone-capacity search",
            scenario,
            "interpolated_95_percent_crossing",
            item["n_cross_interp"],
            "drones",
            "Interpolated crossing of the mean delivery curve; fractional node counts "
            "are a curve summary, not deployable fleet sizes.",
            source,
            lower=item["n_cross_interp_lo"],
            upper=item["n_cross_interp_hi"],
        ))
        rows.append(row(
            "Direct drone-capacity search",
            scenario,
            "per_run_95_percent_capacity",
            item["n_max_per_run"],
            "drones",
            "Conservative per-run reading: the node count at which at least 95% of "
            "individual simulation runs meet the delivery target.",
            source,
        ))

    for item in read_csv(RAW / "capacity_97.csv"):
        rows.append(row(
            "Capacity at 97% delivery",
            item["case"],
            "interpolated_capacity",
            item["ns3_crossing"],
            "drones",
            "Interpolated NS-3 node-count crossing at the 97% delivery target.",
            "results/raw/capacity_97.csv",
        ))
        rows.append(row(
            "Capacity at 97% delivery",
            item["case"],
            "model_prediction",
            item["predicted"],
            "drones",
            f"Model prediction versus the NS-3 crossing; signed error is {item['error_pct']}%.",
            "results/raw/capacity_97.csv",
            evidence="Model prediction compared with NS-3",
        ))

    for item in read_csv(RAW / "batch_capacity.csv"):
        rows.append(row(
            "Batch-size capacity sweep",
            f"batch={item['batch']}, frame={item['frame_bytes']} B, "
            f"{item['frames_per_s']} frames/s",
            "interpolated_capacity_at_V95",
            item["ns3_crossing"],
            "drones",
            "Direct NS-3 delivery crossing for this batch size. Batching lowers the "
            "frame rate, which is why this is a capacity comparison rather than only "
            "a byte-count comparison. Lower/upper are the reported interval bounds.",
            "results/raw/batch_capacity.csv",
            lower=item["ns3_lo"],
            upper=item["ns3_hi"],
        ))

    rows.extend([
        row(
            "Capacity-model validation",
            "Airtime capacity law; seven held-out configurations",
            "maximum_prediction_error",
            "3.4",
            "%",
            "All seven held-out simulated capacities fell within this error; the law "
            "was fitted on six cells, so distinguish fit data from held-out checks.",
            "docs/PROJECT_GUIDE.md §8.2; analysis/nmax_airtime_line.py",
            evidence="Model prediction checked against NS-3",
        ),
        row(
            "Contention-model validation",
            "Event model versus NS-3",
            "maximum_capacity_difference",
            "1.2",
            "%",
            "All 18 simulated capacities were within this difference; the event model "
            "uses an explicit access-rule simulation and is not the NS-3 simulator.",
            "results/raw/dcf_model_vs_ns3.csv; docs/PROJECT_GUIDE.md §8.2",
            evidence="Independent event simulation compared with NS-3",
        ),
    ])
    return rows


def delay_rows() -> list[dict[str, str]]:
    source = "results/raw/ns3_delay_ci.csv"
    rows = []
    metrics = (
        ("delivered_frac", "delivery_fraction", "fraction"),
        ("delay_mean_ms", "mean_end_to_end_delay", "ms"),
        ("delay_p95_ms", "95th_percentile_end_to_end_delay", "ms"),
        ("delay_p99_ms", "99th_percentile_end_to_end_delay", "ms"),
        ("channel_util", "saturation_channel_utilisation", "ratio"),
    )
    for item in read_csv(RAW / "ns3_delay_ci.csv"):
        scenario = (
            f"N={item['n_nodes']}, offered={item['frames_per_s']} frames/s/node, "
            f"frame={item['frame_bytes']} B"
        )
        for field, metric, units in metrics:
            comment = (
                "Fraction of broadcast frames received; read alongside utilisation "
                "because overload appears as loss, not retransmission delay."
                if field == "delivered_frac"
                else "Delay from application handoff into the MAC queue to reception "
                "at the sink; includes queueing, channel access, airtime and propagation."
                if field.startswith("delay_")
                else "Offered frames divided by model saturation-deliverable frames; "
                "a load indicator, not itself a delivery probability."
            )
            rows.append(row(
                "Delay under offered load",
                scenario,
                metric,
                item[field],
                units,
                comment,
                source,
            ))
    rows.extend([
        row(
            "Design-map validation",
            "15 rate/deadline combinations",
            "maximum_model_to_NS3_delivery_difference",
            "1.05",
            "%",
            "The simulated design-map points were within 1.05% of the model in this "
            "registered range; this is validation, not a capacity crossing.",
            "results/raw/design_map_validation.csv; docs/PROJECT_GUIDE.md §8.1",
            evidence="Model checked against NS-3",
        ),
        row(
            "Age under loss",
            "100 records/s, 100 ms deadline, p=0.05",
            "batch_size",
            "9",
            "records/frame",
            "Batch admitted by the simulated design point under the stated deadline.",
            "results/raw/design_map.csv; docs/PROJECT_GUIDE.md §8.1",
        ),
        row(
            "Age under loss",
            "100 records/s, 100 ms deadline, p=0.05",
            "mean_peak_age",
            "87.7",
            "ms",
            "Mean peak age; its 99th percentile was 169.8 ms, so the mean does not "
            "imply every update met the deadline.",
            "results/raw/aoi_under_loss.csv; docs/PROJECT_GUIDE.md §8.1",
        ),
        row(
            "Age under loss",
            "100 records/s, 100 ms deadline, p=0.05",
            "updates_over_deadline",
            "4.7",
            "%",
            "Share of updates exceeding the deadline in the stated loss scenario.",
            "results/raw/aoi_under_loss.csv; docs/PROJECT_GUIDE.md §8.1",
        ),
        row(
            "Freshness budget",
            "Batch of four; 100 ms deadline",
            "mean_end_to_end_freshness",
            "81.0",
            "ms",
            "80 ms batch fill plus 0.76 ms mean simulated channel delay and 0.26 ms "
            "measured verification; this combines simulation and hardware timing.",
            "results/raw/freshness_budget.csv; docs/PROJECT_GUIDE.md §8.1",
            evidence="Simulated channel delay plus measured verification",
        ),
        row(
            "Freshness budget",
            "Batch of four; 100 ms deadline",
            "worst_reported_freshness",
            "83.8",
            "ms",
            "Reported worst-case total, leaving 16.2 ms of the 100 ms budget; this is "
            "the tested operating point, not a deployment-wide guarantee.",
            "results/raw/freshness_budget.csv; docs/PROJECT_GUIDE.md §8.1",
            evidence="Simulated channel delay plus measured verification",
        ),
        row(
            "Freshness budget",
            "BLS authentication",
            "reported_freshness",
            "92.1",
            "ms",
            "Reported total under BLS verification timing at the stated operating point.",
            "results/raw/freshness_budget.csv; docs/PROJECT_GUIDE.md §8.1",
            evidence="Simulated channel delay plus measured verification",
        ),
        row(
            "Traffic-source timing check",
            "Randomized versus periodic source; 14 points, 1,260 runs",
            "mean_delivery_difference",
            "0.0004 ± 0.0009",
            "fraction",
            "The mean delivery difference was near zero in this comparison.",
            "results/raw/ns3_source_fresh_runs.csv; docs/PROJECT_GUIDE.md §8.8",
        ),
        row(
            "Traffic-source timing check",
            "Randomized versus periodic source; 14 points, 1,260 runs",
            "periodic_run_to_run_variability_ratio",
            "6–23",
            "times",
            "Periodic timing produced 6–23 times more run-to-run variation than "
            "randomized timing despite similar means.",
            "results/raw/ns3_source_fresh_runs.csv; docs/PROJECT_GUIDE.md §8.8",
        ),
    ])
    return rows


def spatial_rows() -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for filename in ("spatial_capacity.csv", "spatial_motion.csv"):
        source = f"results/raw/{filename}"
        for item in read_csv(RAW / filename):
            scenario = f"{item['scenario']}; configuration={item['config']}"
            rows.append(row(
                "Spatial and mobility capacity",
                scenario,
                "interpolated_V95_node_crossing",
                item["n_cross"],
                "drones",
                "Mean receiver delivery crossing at V=0.95, interpolated from the "
                "simulated node-count grid; bootstrap bounds are across seeds.",
                source,
                lower=item["n_cross_lo"],
                upper=item["n_cross_hi"],
            ))
            if item.get("ratio_to_base"):
                rows.append(row(
                    "Spatial and mobility capacity",
                    scenario,
                    "capacity_ratio_to_per_record_baseline",
                    item["ratio_to_base"],
                    "ratio",
                    "Capacity ratio for the same spatial/mobility scenario. Values "
                    "depend on the configured link-neighbour definition.",
                    source,
                    lower=item["ratio_lo"],
                    upper=item["ratio_hi"],
                ))
            if item.get("neighbours_at_cross"):
                rows.append(row(
                    "Spatial and mobility capacity",
                    scenario,
                    "mean_neighbours_at_crossing",
                    item["neighbours_at_cross"],
                    "neighbours",
                    "Mean number of in-range neighbours at the delivery crossing; "
                    "this is not the total number of nodes in the simulated area.",
                    source,
                ))

    for item in read_csv(RAW / "spread_capacity.csv"):
        rows.append(row(
            "Unequal-power and capture capacity",
            item["case"],
            "interpolated_V95_node_crossing",
            item["ns3_crossing"],
            "drones",
            "Capacity crossing with the stated layout/power condition. The 15 m and "
            "100 m layouts keep all nodes in range; they test power/capture, not hidden nodes.",
            "results/raw/spread_capacity.csv",
            lower=item["ns3_lo"],
            upper=item["ns3_hi"],
        ))
        rows.append(row(
            "Unequal-power and capture capacity",
            item["case"],
            "difference_from_equal_power_capacity",
            item["vs_equal_power_pct"],
            "%",
            "Percent difference from the equal-power crossing; positive means the "
            "unequal-power simulation supported more nodes.",
            "results/raw/spread_capacity.csv",
        ))
    return rows


def adaptive_rows() -> list[dict[str, str]]:
    rows = []
    for filename in ("adaptive_batching.csv", "adaptive_batching_b.csv"):
        source = f"results/raw/{filename}"
        for item in read_csv(RAW / filename):
            scenario = f"{item['scenario']}; policy={item['policy']}"
            rows.append(row(
                "Adaptive batching",
                scenario,
                "fraction_of_windows_with_V_at_least_0_95",
                item["frac_v95"],
                "fraction",
                "Share of scored one-second windows that individually met V≥0.95; "
                "this is not the overall fraction of packets delivered.",
                source,
                lower=item["frac_v95_min"],
                upper=item["frac_v95_max"],
            ))
            rows.append(row(
                "Adaptive batching",
                scenario,
                "mean_peak_age_p95_across_seeds",
                item["peak_age_p95_ms"],
                "ms",
                "Mean across seeds of each run's 95th-percentile peak age; lower/upper "
                "are the across-seed range. Compare policies under the same scenario.",
                source,
                lower=item["peak_age_p95_ms_min"],
                upper=item["peak_age_p95_ms_max"],
            ))
            if item.get("failure_n"):
                rows.append(row(
                    "Adaptive batching",
                    scenario,
                    "first_node_count_below_five_window_V95",
                    item["failure_n"],
                    "drones",
                    "First active-node count where the five-window moving mean of V fell "
                    "below 0.95; available for the ramp scenario only.",
                    source,
                    lower=item["failure_n_min"],
                    upper=item["failure_n_max"],
                ))
    return rows


def comparison_rows() -> list[dict[str, str]]:
    rows = []
    source = "results/raw/phy_links.csv"
    for item in read_csv(RAW / "phy_links.csv"):
        scenario = (
            f"{item['standard']} at {item['rate_mbps']} Mb/s; {item['role']}; "
            f"frame={item['frame_bytes']} B"
        )
        rows.append(row(
            "Other PHY rates",
            scenario,
            "interpolated_V95_node_crossing",
            item["ns3_crossing"],
            "drones",
            "NS-3 capacity crossing at this PHY/frame setting; interval is across seeds.",
            source,
            lower=item["ns3_lo"],
            upper=item["ns3_hi"],
        ))
        if item.get("ns3_ratio"):
            rows.append(row(
                "Other PHY rates",
                scenario,
                "design_to_baseline_capacity_ratio",
                item["ns3_ratio"],
                "ratio",
                "Ratio of simulated design capacity to its per-record baseline at this "
                "same PHY rate.",
                source,
            ))
        rows.append(row(
            "Other PHY rates",
            scenario,
            "model_prediction_error",
            item["vs_model_pct"],
            "%",
            "Signed difference as recorded. A negative value means the analytical model "
            "overpredicted the NS-3 capacity (an optimistic model prediction).",
            source,
            evidence="NS-3 compared with model",
        ))

    stream_rows = [
        ("MAVLink", "42.1", "drones", "50 frames/s; per-record frames."),
        ("TESLA", "40.4", "drones", "50 frames/s; per-record frames."),
        ("Gennaro–Rohatgi", "39.4", "drones", "50 frames/s; per-record frames."),
        ("EMSS", "34.8", "drones", "Signature packet amortised as configured in the campaign."),
        ("Wong–Lam tree", "29.0", "drones", "50 frames/s; per-record frames."),
        ("AUTHBC", "124.5", "drones", "Batching and one signature per frame."),
    ]
    for scheme, value, units, setting in stream_rows:
        rows.append(row(
            "Stream-signing comparison",
            scheme,
            "interpolated_V95_node_crossing",
            value,
            units,
            f"{setting} These are simulated capacity crossings, not cryptographic "
            "verification-speed measurements.",
            "results/raw/ns3_links_stream_deadline_runs.csv; docs/PROJECT_GUIDE.md §8.7",
        ))

    rows.extend([
        row(
            "Contention-window sensitivity",
            "Reduced contention windows, CWmin halved or quartered",
            "maximum_capacity_reduction",
            "29",
            "%",
            "Across tested smaller contention windows, simulated capacities fell by "
            "up to 29%; the design-to-baseline ratio stayed near its reference value.",
            "results/raw/ns3_w1a_cw3_runs.csv; results/raw/ns3_w1a_cw7_runs.csv; "
            "docs/PROJECT_GUIDE.md §8.9",
        ),
        row(
            "Contention-window sensitivity",
            "Reduced contention windows, CWmin halved or quartered",
            "design_to_baseline_capacity_ratio",
            "3.48–3.52",
            "ratio",
            "The relative capacity gain remained close to the reference 3.53 despite "
            "lower absolute capacity.",
            "results/raw/ns3_w1a_cw3_runs.csv; results/raw/ns3_w1a_cw7_runs.csv; "
            "docs/PROJECT_GUIDE.md §8.9",
        ),
        row(
            "802.11b model check",
            "802.11b at 1 Mb/s",
            "maximum_model_to_NS3_difference",
            "1",
            "%",
            "The model matched the 802.11b NS-3 test within 1%; this result supported "
            "a later 2.4 GHz hardware campaign.",
            "results/raw/ns3_links_w1b_runs.csv; docs/PROJECT_GUIDE.md §8.9",
            evidence="Model prediction compared with NS-3",
        ),
        row(
            "Post-quantum frame capacity",
            "Falcon-512, 666-byte signature, one record/frame",
            "interpolated_V95_node_crossing",
            "12.4",
            "drones",
            "Large signatures reduce capacity, but the frame-per-record comparison remains "
            "the relevant baseline.",
            "results/raw/ns3_pq_runs.csv; results/raw/pq_capacity.csv",
        ),
        row(
            "Post-quantum frame capacity",
            "Ed25519 per-record baseline",
            "interpolated_V95_node_crossing",
            "43.5",
            "drones",
            "Comparison point reported for the same capacity campaign; AUTHBC/Falcon ratio "
            "is about 3.5×.",
            "results/raw/ns3_pq_runs.csv; results/raw/pq_capacity.csv",
        ),
    ])
    return rows


def lora_rows() -> list[dict[str, str]]:
    source = "results/raw/lora_capacity_30seed.csv"
    rows = []
    for item in read_csv(RAW / "lora_capacity_30seed.csv"):
        n = item["n_devices"]
        rows.append(row(
            "LoRaWAN capacity",
            f"{n} devices; DR{item['data_rate']}; frame={item['payload_bytes']} B; "
            f"batch={item['batch']}",
            "mean_delivery_fraction",
            item["delivered_frac"],
            "fraction",
            f"Mean delivery across {item['seeds']} seeds. Target is V≥0.95; lower/upper "
            "are seed extrema. Inspect the failing-seed count before describing a crossing.",
            source,
            lower=item["delivered_min"],
            upper=item["delivered_max"],
        ))
        rows.append(row(
            "LoRaWAN capacity",
            f"{n} devices; DR{item['data_rate']}",
            "seeds_below_V95",
            item["seeds_failing_v"],
            "seeds",
            f"Number of seeds below V=0.95 out of {item['seeds']}; a mean just above the "
            "threshold does not mean every run meets it.",
            source,
        ))

    rows.extend([
        row(
            "LoRaWAN capacity",
            "DR5; one channel, one demodulation path, no capture",
            "largest_N_at_mean_V95",
            "3",
            "drones",
            "Reported crossing is mean-based and has a 95% interval of [2,3]. It is a "
            "simulation result for this gateway/interference configuration, not a universal "
            "LoRaWAN capacity.",
            source,
            lower="2",
            upper="3",
        ),
        row(
            "LoRaWAN capacity",
            "DR5; empirical seed tally, 30 seeds per node count",
            "largest_N_with_at_least_95_percent_of_seeds_meeting_V95",
            "2",
            "devices",
            "In the current raw summary, 30/30 seeds meet V≥0.95 at two devices, "
            "but only 26/30 do at three. This observed fraction is not a confidence-bound "
            "guarantee.",
            source,
            evidence="Derived from per-seed NS-3 summary",
        ),
        row(
            "LoRaWAN capacity",
            "DR5; 95% of simulation runs individually required to meet V95",
            "largest_N_by_per_run_reliability",
            "1",
            "drone",
            "The project guide reports one device under this run-level criterion. However, "
            "the 30-seed summary has 0/30 failures at two devices; reconcile the criterion "
            "or source before presenting this as the same NS-3 result.",
            "docs/PROJECT_GUIDE.md §8.4; results/raw/lora_capacity_30seed.csv",
        ),
    ])
    return rows


def main() -> None:
    exports = {
        "01_wifi_saturation.csv": saturation_rows(),
        "02_drone_capacity.csv": capacity_rows(),
        "03_delay_under_load.csv": delay_rows(),
        "04_spatial_mobility.csv": spatial_rows(),
        "05_adaptive_batching.csv": adaptive_rows(),
        "06_phy_and_schemes.csv": comparison_rows(),
        "07_lorawan_capacity.csv": lora_rows(),
    }
    for name, rows in exports.items():
        write_csv(name, rows)
        print(f"{OUT / name}: {len(rows)} commented result rows")


if __name__ == "__main__":
    main()
