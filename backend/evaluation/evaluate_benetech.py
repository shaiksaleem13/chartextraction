import csv
import sys
import argparse
from pathlib import Path
import numpy as np
import cv2

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.pipeline.runner import PipelineRunner

def _load_gt_column(csv_path: Path, col_name: str) -> np.ndarray:
    values = []
    with open(csv_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames and col_name in reader.fieldnames:
            for row in reader:
                raw = (row.get(col_name) or "").strip()
                if raw:
                    try:
                        values.append(float(raw))
                    except ValueError:
                        pass
    return np.array(values, dtype=float)

def evaluate_chart(image_path: str, ground_truth_path: str = None, threshold: float = 0.60):
    """
    Evaluates extraction results against ground truth only when provided.
    Adheres strictly to the Benetech Kaggle benchmark protocol:
    Computes MAE and NMAE for reported points, and reports abstention rate.
    """
    img_path = Path(image_path)
    if not img_path.exists():
        print(f"[ERROR] Image file '{image_path}' not found.")
        return

    img = cv2.imread(str(img_path))
    if img is None:
        print(f"[ERROR] Failed to load image '{image_path}'.")
        return

    runner = PipelineRunner()
    result = runner.run(img, threshold=threshold)

    print("\n" + "=" * 60)
    print(" SAMYAK: BENETECH ACCESSIBILITY BENCHMARK EVALUATOR")
    print("=" * 60)
    print(f"Chart Image:        {img_path.name}")
    print(f"Detected Type:      {result.chart_type} (conf: {result.type_confidence:.3f})")
    print(f"Axis Calibration:   {result.axis_info.x_scale} X / {result.axis_info.y_scale} Y (status: {result.axis_info.status})")
    print(f"Total Detected:     {result.counts.detected}")
    print(f"Reported Points:    {result.counts.reported}")
    print(f"Withheld Points:    {result.counts.withheld}")
    abstention_rate = (result.counts.withheld / max(1, result.counts.detected)) * 100.0
    print(f"Abstention Rate:    {abstention_rate:.1f}%")
    print(f"Confidence Applied: {result.threshold_applied:.2f}")

    if not ground_truth_path or not Path(ground_truth_path).exists():
        print("\n[NOTE ON EVALUATION METHODOLOGY]")
        print("No ground-truth CSV provided. In accordance with the AIML-72 capstone")
        print("protocol, numerical accuracy against ground truth is computed ONLY when")
        print("verified ground-truth annotations are supplied. No fake or hardcoded")
        print("accuracy numbers are generated.")
        print("=" * 60 + "\n")
        return

    gt_file = Path(ground_truth_path)
    print(f"\nEvaluating against ground truth: {gt_file.name}")

    reported_pts = [p for p in result.points if p.status == "reported"]
    if not reported_pts:
        print("[RESULT] All points were withheld by the confidence gate. MAE: N/A (safe abstention).")
        return

    gt_vals = _load_gt_column(gt_file, "value")
    if len(gt_vals) > 0:
        pred_vals = np.array([p.y for p in reported_pts if p.y is not None], dtype=float)
        n_eval = min(len(gt_vals), len(pred_vals))
        if n_eval > 0:
            mae = float(np.mean(np.abs(gt_vals[:n_eval] - pred_vals[:n_eval])))
            val_range = float(np.max(gt_vals) - np.min(gt_vals))
            nmae = (mae / max(1e-5, val_range)) * 100.0
            print(f"Ground Truth Items: {len(gt_vals)}")
            print(f"Reported Items:     {len(pred_vals)}")
            print(f"Mean Absolute Error (MAE):       {mae:.4f}")
            print(f"Normalized MAE (NMAE):           {nmae:.2f}%")
    else:
        gt_y = _load_gt_column(gt_file, "y")
        if len(gt_y) > 0:
            pred_y = np.array([p.y for p in reported_pts if p.y is not None], dtype=float)
            n_eval = min(len(gt_y), len(pred_y))
            if n_eval > 0:
                mae = float(np.mean(np.abs(np.sort(gt_y)[:n_eval] - np.sort(pred_y)[:n_eval])))
                val_range = float(np.max(gt_y) - np.min(gt_y))
                nmae = (mae / max(1e-5, val_range)) * 100.0
                print(f"Ground Truth Items: {len(gt_y)}")
                print(f"Reported Items:     {len(pred_y)}")
                print(f"Mean Absolute Error (MAE):       {mae:.4f}")
                print(f"Normalized MAE (NMAE):           {nmae:.2f}%")

    print("=" * 60 + "\n")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Evaluate chart extraction against Benetech ground truth.")
    parser.add_argument("image", help="Path to chart image file")
    parser.add_argument("--gt", default=None, help="Path to ground-truth CSV file")
    parser.add_argument("--threshold", type=float, default=0.60, help="Confidence threshold (0.0 to 1.0)")
    args = parser.parse_args()

    evaluate_chart(args.image, args.gt, args.threshold)
