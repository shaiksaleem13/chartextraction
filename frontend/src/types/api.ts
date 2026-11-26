export type PointStatus = 'reported' | 'withheld';
export type ScaleType = 'linear' | 'logarithmic' | 'categorical';
export type CalibrationStatus = 'OK' | 'WARN' | 'FAILED';

export interface PointData {
  id: number;
  label: string | null;
  x: number | null;
  y: number | null;
  pixel_x: number;
  pixel_y: number;
  confidence: number;
  status: PointStatus;
  abstained: boolean;
  withhold_reason: string | null;
}

export interface AxisInfo {
  x_scale: ScaleType;
  y_scale: ScaleType;
  status: CalibrationStatus;
  residual: number;
  x_label: string | null;
  y_label: string | null;
  message: string | null;
}

export interface Counts {
  detected: number;
  reported: number;
  withheld: number;
  mean_confidence: number;
}

export interface AnalysisResult {
  chart_type: string;
  type_confidence: number;
  axis_info: AxisInfo;
  points: PointData[];
  counts: Counts;
  accessible_summary: string;
  annotated_image: string | null;
  threshold_applied: number;
}

export interface SampleChartItem {
  id: string;
  name: string;
  chart_type: string;
  filename: string;
  description: string;
  expected_detected: number;
  expected_reported: number;
  expected_withheld: number;
}

export interface HealthResponse {
  status: string;
  app_name: string;
  project_code: string;
  tesseract_available: boolean;
  tesseract_version: string | null;
}
