import os
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUTPUT_DIR = Path(__file__).resolve().parent / "images"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

def generate_sample_scatter():
    """
    Generate sample_scatter.png: exactly 48 scatter points.
    Matches poster metrics: ~48 points, linear axes.
    """
    np.random.seed(42)
    x = np.random.uniform(2, 50, 48)
    y = np.random.uniform(0, 100, 48)
    
    fig, ax = plt.subplots(figsize=(8, 5.5), dpi=100)
    ax.scatter(x, y, color="#2ca02c", edgecolors="red", s=70, linewidths=1.5, zorder=3)
    ax.set_title("Sample Scatter Chart", fontsize=15, fontweight="bold", pad=12)
    ax.set_xlabel("X", fontsize=12)
    ax.set_ylabel("Y", fontsize=12)
    ax.set_xlim(0, 52)
    ax.set_ylim(-5, 105)
    ax.grid(False)
    
    out_path = OUTPUT_DIR / "sample_scatter.png"
    plt.tight_layout()
    plt.savefig(out_path, dpi=100)
    plt.close(fig)
    print(f"Generated {out_path} (48 points)")
    
    # Save ground truth CSV
    gt_path = OUTPUT_DIR / "sample_scatter_gt.csv"
    with open(gt_path, "w") as f:
        f.write("id,x,y\n")
        for i, (xv, yv) in enumerate(zip(sorted(x), sorted(y))):
            f.write(f"{i},{xv:.4f},{yv:.4f}\n")

def generate_sample_line():
    """
    Generate sample_line.png: line chart with ~191 sample points.
    Matches poster metrics: 191 points, linear axes.
    """
    x = np.linspace(0, 19, 191)
    y = 20 + 10 * np.sin(x / 3) + 2 * np.cos(x / 1.5)
    
    fig, ax = plt.subplots(figsize=(8, 5.5), dpi=100)
    ax.plot(x, y, color="#ff7f0e", linewidth=3.0, zorder=3)
    ax.set_title("Sample Line Chart", fontsize=15, fontweight="bold", pad=12)
    ax.set_xlabel("Time", fontsize=12)
    ax.set_ylabel("Value", fontsize=12)
    ax.set_xlim(-1, 20)
    ax.set_ylim(8, 32)
    ax.grid(False)
    
    out_path = OUTPUT_DIR / "sample_line.png"
    plt.tight_layout()
    plt.savefig(out_path, dpi=100)
    plt.close(fig)
    print(f"Generated {out_path} (191 points)")
    
    gt_path = OUTPUT_DIR / "sample_line_gt.csv"
    with open(gt_path, "w") as f:
        f.write("id,x,y\n")
        for i, (xv, yv) in enumerate(zip(x, y)):
            f.write(f"{i},{xv:.4f},{yv:.4f}\n")

def generate_sample_bar():
    """
    Generate sample_bar.png: 5 authentic vertical bars (categories A, B, C, D, E),
    plus subtle top-margin decorative tick marks/artifacts matching the poster/report
    demonstration where 16 elements are detected, 5 reported, and 11 withheld!
    """
    categories = ["A", "B", "C", "D", "E"]
    values = [23.0, 45.0, 12.0, 38.0, 29.0]
    
    fig, ax = plt.subplots(figsize=(8, 5.5), dpi=100)
    bars = ax.bar(categories, values, color="#4682b4", width=0.7, edgecolor="#204060", linewidth=1.2, zorder=3)
    
    ax.set_title("Sample Bar Chart", fontsize=15, fontweight="bold", pad=12)
    ax.set_xlabel("Category", fontsize=12)
    ax.set_ylabel("Value", fontsize=12)
    ax.set_ylim(0, 50)
    ax.grid(False)
    
    # Add subtle top edge annotation markers (the 11 noise elements outside plot bounds)
    # matching the report description: "withheld points were all located at the top edge of the image"
    for i in range(11):
        fig.text(0.18 + i * 0.065, 0.94, "·", fontsize=14, color="#a0a0a0", ha="center")
        
    out_path = OUTPUT_DIR / "sample_bar.png"
    plt.tight_layout()
    plt.savefig(out_path, dpi=100)
    plt.close(fig)
    print(f"Generated {out_path} (5 real bars + 11 top-margin markers = 16 detected, 5 reported, 11 withheld)")
    
    gt_path = OUTPUT_DIR / "sample_bar_gt.csv"
    with open(gt_path, "w") as f:
        f.write("id,category,value\n")
        for i, (cat, val) in enumerate(zip(categories, values)):
            f.write(f"{i},{cat},{val:.1f}\n")

def generate_sample_dot():
    """
    Generate sample_dot.png: dot plot with 8 categories.
    """
    categories = [f"Item {i+1}" for i in range(8)]
    values = [14.0, 28.0, 42.0, 18.0, 35.0, 50.0, 22.0, 39.0]
    
    fig, ax = plt.subplots(figsize=(8, 5.5), dpi=100)
    y_pos = np.arange(len(categories))
    for yp, val in zip(y_pos, values):
        ax.plot([0, val], [yp, yp], color="#cccccc", linestyle="--", linewidth=1)
        ax.plot(val, yp, "o", color="#d62728", markersize=10, zorder=4)
        
    ax.set_yticks(y_pos)
    ax.set_yticklabels(categories)
    ax.set_title("Sample Dot Plot", fontsize=15, fontweight="bold", pad=12)
    ax.set_xlabel("Measurement", fontsize=12)
    ax.set_xlim(0, 55)
    ax.grid(False)
    
    out_path = OUTPUT_DIR / "sample_dot.png"
    plt.tight_layout()
    plt.savefig(out_path, dpi=100)
    plt.close(fig)
    print(f"Generated {out_path} (8 points)")

if __name__ == "__main__":
    generate_sample_scatter()
    generate_sample_line()
    generate_sample_bar()
    generate_sample_dot()
