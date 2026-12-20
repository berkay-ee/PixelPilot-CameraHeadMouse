import csv
import math
from collections import defaultdict
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

# Exact filenames from your workspace (add more entries here if you test a physical mouse later)
SYSTEM_FILES = {
    "Pixel Pilot": "PixerPilot_TestV1_summary.csv",   # Fallback: PixelPilot_TestV1.csv
    "eViacam": "eViaCam_TestV1_summary.csv",          # Fallback: eViaCam_TestV1.csv
    "Camera Mouse 2018": "Camera_Mouse2018_Test1.csv",
}

COLORS = {
    "Pixel Pilot": "#2563EB",       # Blue
    "eViacam": "#D97706",           # Amber
    "Camera Mouse 2018": "#059669", # Green
}

MARKERS = {
    "Pixel Pilot": "o",
    "eViacam": "s",
    "Camera Mouse 2018": "^",
}


def load_summary_blocks(filepath: Path) -> list[dict]:
    """Reads either a *_summary.csv directly or computes block summaries from a raw trials CSV."""
    with filepath.open("r", encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))

    if not rows:
        raise ValueError(f"CSV file is empty: {filepath}")

    # Case 1: Already a summary CSV
    if "TP_bps" in rows[0] and "IDe_bits" in rows[0]:
        return [
            {
                "block": int(float(r["block"])),
                "D_px": float(r["D_px"]),
                "W_px": float(r["W_px"]),
                "MT_s": float(r["MT_s"]),
                "SDx_px": float(r["SDx_px"]),
                "We_px": float(r["We_px"]),
                "IDe_bits": float(r["IDe_bits"]),
                "TP_bps": float(r["TP_bps"]),
                "Error_%": float(r["Error_%"]),
            }
            for r in rows
        ]

    # Case 2: Raw trials CSV -> compute ISO 9241-9 summary per block
    by_block = defaultdict(list)
    for r in rows:
        by_block[int(float(r["block"]))].append(r)

    summaries = []
    for blk in sorted(by_block.keys()):
        b_rows = by_block[blk]
        n = len(b_rows)
        mts = [float(r["MT_s"]) for r in b_rows]
        dxs = [float(r["dx_px"]) for r in b_rows]
        des = [float(r["De_px"]) for r in b_rows]
        errs = [int(float(r["error"])) for r in b_rows]

        mean_mt = sum(mts) / n
        mean_de = sum(des) / n
        mean_dx = sum(dxs) / n
        sd_x = math.sqrt(sum((x - mean_dx) ** 2 for x in dxs) / max(n - 1, 1))
        we = max(4.133 * sd_x, 1.0)
        ide = math.log2((max(mean_de, 1.0) / we) + 1.0)
        tp = ide / max(mean_mt, 1e-6)
        err_rate = 100.0 * sum(errs) / n

        summaries.append({
            "block": blk,
            "D_px": float(b_rows[0]["D_px"]),
            "W_px": float(b_rows[0]["W_px"]),
            "MT_s": mean_mt,
            "SDx_px": sd_x,
            "We_px": we,
            "IDe_bits": ide,
            "TP_bps": tp,
            "Error_%": err_rate,
        })
    return summaries


def plot_fitts_regression(data: dict[str, list[dict]], out_dir: Path) -> None:
    """Figure 1: Fitts's Law Linear Regression (Movement Time vs. Effective Index of Difficulty)."""
    fig, ax = plt.subplots(figsize=(7.5, 4.8), dpi=300)

    for name, blocks in data.items():
        ide = np.array([b["IDe_bits"] for b in blocks])
        mt = np.array([b["MT_s"] for b in blocks])
        color = COLORS.get(name, "#4B5563")
        marker = MARKERS.get(name, "o")

        ax.scatter(ide, mt, color=color, marker=marker, s=55, alpha=0.85, zorder=3)

        if len(ide) >= 2:
            slope, intercept = np.polyfit(ide, mt, 1)
            x_line = np.linspace(ide.min(), ide.max(), 100)
            y_line = intercept + slope * x_line
            y_pred = intercept + slope * ide
            ss_res = np.sum((mt - y_pred) ** 2)
            ss_tot = np.sum((mt - np.mean(mt)) ** 2)
            r2 = 1.0 - (ss_res / ss_tot) if ss_tot > 0 else 0.0

            label = f"{name} (MT = {intercept:.2f} + {slope:.2f}·IDe, R² = {r2:.2f})"
            ax.plot(x_line, y_line, color=color, linewidth=2.0, label=label, zorder=2)

    ax.set_title("ISO 9241-9 Fitts's Law Regression (MT vs. IDe)", fontsize=12, fontweight="bold")
    ax.set_xlabel("Effective Index of Difficulty, IDe (bits)", fontsize=10.5)
    ax.set_ylabel("Mean Movement Time, MT (s)", fontsize=10.5)
    ax.grid(True, linestyle="--", alpha=0.35)
    ax.legend(frameon=True, fontsize=8.8, loc="upper left")
    fig.tight_layout()

    fig.savefig(out_dir / "fig1_fitts_regression.png", dpi=300)
    fig.savefig(out_dir / "fig1_fitts_regression.pdf")
    plt.close(fig)


def plot_summary_bars(data: dict[str, list[dict]], out_dir: Path) -> None:
    """Figure 2: Side-by-side bar charts for Throughput, Movement Time, and Error Rate."""
    names = list(data.keys())
    colors = [COLORS.get(n, "#4B5563") for n in names]

    metrics = [
        ("TP_bps", "Throughput (bit/s)", "Higher is Better"),
        ("MT_s", "Movement Time (s)", "Lower is Better"),
        ("Error_%", "Error Rate (%)", "Lower is Better"),
    ]

    fig, axes = plt.subplots(1, 3, figsize=(12.5, 4.3), dpi=300)

    for ax, (key, ylabel, subtitle) in zip(axes, metrics):
        means = [np.mean([b[key] for b in data[n]]) for n in names]
        stds = [np.std([b[key] for b in data[n]], ddof=1) if len(data[n]) > 1 else 0.0 for n in names]

        x = np.arange(len(names))
        bars = ax.bar(x, means, yerr=stds, capsize=5, width=0.55, color=colors, edgecolor="#111827", alpha=0.9)

        ax.set_title(f"{ylabel}\n({subtitle})", fontsize=10.5, fontweight="bold")
        ax.set_xticks(x)
        ax.set_xticklabels(names, rotation=15, ha="right", fontsize=9.5)
        ax.grid(axis="y", linestyle="--", alpha=0.35)
        ax.set_ylim(0, max(m + s for m, s in zip(means, stds)) * 1.25 + 0.1)

        for bar, mean in zip(bars, means):
            ax.text(
                bar.get_x() + bar.get_width() / 2.0,
                bar.get_height() + (ax.get_ylim()[1] * 0.03),
                f"{mean:.2f}",
                ha="center",
                va="bottom",
                fontsize=9.5,
                fontweight="bold",
            )

    fig.suptitle("Head-Mouse Performance Comparison (ISO 9241-9)", fontsize=13, fontweight="bold")
    fig.tight_layout()

    fig.savefig(out_dir / "fig2_performance_comparison.png", dpi=300)
    fig.savefig(out_dir / "fig2_performance_comparison.pdf")
    plt.close(fig)


def plot_precision_by_target_size(data: dict[str, list[dict]], out_dir: Path) -> None:
    """Figure 3: Small-scale pointing accuracy (Throughput & SDx across target widths W)."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.3), dpi=300)

    for name, blocks in data.items():
        color = COLORS.get(name, "#4B5563")
        marker = MARKERS.get(name, "o")

        by_w = defaultdict(list)
        for b in blocks:
            by_w[b["W_px"]].append(b)

        widths = sorted(by_w.keys())
        tp_by_w = [np.mean([b["TP_bps"] for b in by_w[w]]) for w in widths]
        sdx_by_w = [np.mean([b["SDx_px"] for b in by_w[w]]) for w in widths]

        ax1.plot(widths, tp_by_w, marker=marker, linewidth=2.0, color=color, label=name)
        ax2.plot(widths, sdx_by_w, marker=marker, linewidth=2.0, color=color, label=name)

    ax1.set_title("Throughput vs. Target Size", fontsize=11, fontweight="bold")
    ax1.set_xlabel("Target Width, W (px)", fontsize=10)
    ax1.set_ylabel("Throughput, TP (bit/s)", fontsize=10)
    ax1.grid(True, linestyle="--", alpha=0.35)
    ax1.legend(fontsize=9)

    ax2.set_title("Click Spread (SDx) vs. Target Size", fontsize=11, fontweight="bold")
    ax2.set_xlabel("Target Width, W (px)", fontsize=10)
    ax2.set_ylabel("Movement-Axis Spread, SDx (px)", fontsize=10)
    ax2.grid(True, linestyle="--", alpha=0.35)
    ax2.legend(fontsize=9)

    fig.tight_layout()
    fig.savefig(out_dir / "fig3_target_size_precision.png", dpi=300)
    fig.savefig(out_dir / "fig3_target_size_precision.pdf")
    plt.close(fig)


def print_summary_table(data: dict[str, list[dict]]) -> None:
    print("\n=== ISO 9241-9 Comparison Summary ===")
    print(f"{'System':<20} | {'TP (bit/s)':>10} | {'MT (s)':>8} | {'SDx (px)':>9} | {'We (px)':>8} | {'Error (%)':>9}")
    print("-" * 78)
    for name, blocks in data.items():
        tp = np.mean([b["TP_bps"] for b in blocks])
        mt = np.mean([b["MT_s"] for b in blocks])
        sdx = np.mean([b["SDx_px"] for b in blocks])
        we = np.mean([b["We_px"] for b in blocks])
        err = np.mean([b["Error_%"] for b in blocks])
        print(f"{name:<20} | {tp:>10.3f} | {mt:>8.3f} | {sdx:>9.2f} | {we:>8.2f} | {err:>8.1f}%")


def main() -> None:
    base_dir = Path(__file__).resolve().parent
    out_dir = base_dir / "fitts_plots"
    out_dir.mkdir(exist_ok=True)

    loaded_data: dict[str, list[dict]] = {}
    for label, filename in SYSTEM_FILES.items():
        path = base_dir / filename
        if not path.exists():
            print(f"[WARN] File not found, skipping: {path.name}")
            continue
        loaded_data[label] = load_summary_blocks(path)

    if not loaded_data:
        print("[ERR] No CSV files were loaded. Check filenames in SYSTEM_FILES.")
        return

    print_summary_table(loaded_data)
    plot_fitts_regression(loaded_data, out_dir)
    plot_summary_bars(loaded_data, out_dir)
    plot_precision_by_target_size(loaded_data, out_dir)
    print(f"\nSaved 3 publication-ready figures (.png and .pdf) to: {out_dir}")


if __name__ == "__main__":
    main()
