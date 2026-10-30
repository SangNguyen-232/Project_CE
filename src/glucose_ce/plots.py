"""Static scientific figures with labeled units and data provenance."""
from __future__ import annotations

import os
from pathlib import Path
os.environ.setdefault("MPLCONFIGDIR", "/tmp/project-ce-mpl")
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

CAPTION = "Source: Fuglerud, DataverseNO V2.1 · external spectrometer · not Proposal hardware"


def figures(out: Path, comparison, y, prediction, baseline, selected, groups, quantization):
    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
    fig, ax = plt.subplots(figsize=(8, 4.8), layout="constrained")
    names = [r["algorithm"] for r in comparison]
    ix = np.arange(len(names))
    for offset, key, label in ((-.23, "rmse_mg_dl", "RMSE"), (0, "mae_mg_dl", "MAE"), (.23, "score_mg_dl", "Composite Q")):
        ax.bar(ix + offset, [r[key] for r in comparison], width=.22, label=label)
    ax.set(xticks=ix, xticklabels=names, xlabel="Candidate algorithm (best parameters on tuning split)", ylabel="Error / Q (mg/dL)", title="Algorithm comparison on held-out tuning compositions")
    ax.legend(); fig.supxlabel(CAPTION, fontsize=8)
    fig.savefig(out / "comparison.png", dpi=180); plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.8), layout="constrained")
    axes[0].scatter(y, prediction, s=20, alpha=.7, label=selected)
    limits = [min(0, y.min(), prediction.min()), max(y.max(), prediction.max())]
    axes[0].plot(limits, limits, color="black", linestyle="--", label="Prediction = reference")
    axes[0].axhline(baseline, color="gray", linestyle=":", label="Fit-mean baseline")
    axes[0].set(xlabel="Reference glucose (mg/dL)", ylabel="Estimated glucose (mg/dL)", title="Independent test day: estimated versus reference")
    axes[0].legend(fontsize=8)
    residual = prediction - y
    axes[1].scatter(y, residual, s=20, alpha=.7, label="Signed residual")
    axes[1].axhline(0, color="black", linestyle="--", label="Zero error")
    axes[1].axhline(np.mean(residual), color="gray", linestyle=":", label="Mean bias")
    axes[1].set(xlabel="Reference glucose (mg/dL)", ylabel="Estimate − reference (mg/dL)", title="Residual trend; negative predictions retained")
    axes[1].legend(fontsize=8); fig.supxlabel(CAPTION, fontsize=8)
    fig.savefig(out / "glucose_test.png", dpi=180); plt.close(fig)

    fig, ax = plt.subplots(figsize=(8, 4.5), layout="constrained")
    ax.plot([r["assumed_voltage_v"] for r in quantization], [r["median_sigma_glucose_mg_dl"] for r in quantization], marker="o", label="Median over test-input Jacobians")
    ax.plot([r["assumed_voltage_v"] for r in quantization], [r["max_sigma_glucose_mg_dl"] for r in quantization], marker="s", label="Maximum over test-input Jacobians")
    ax.set(xlabel="Assumed equal sample and blank net voltage (V)", ylabel="Conditional quantization-only σ(glucose) (mg/dL)", title="Analytical ADS1115 sensitivity scenario (decadic absorbance)")
    ax.legend(fontsize=8)
    fig.supxlabel("Source: ADS1115 ±2.048 V, q=62.5 µV; assumed log10 ratio; source log base unverified", fontsize=8)
    fig.savefig(out / "quantization_scenario.png", dpi=180); plt.close(fig)
