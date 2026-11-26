import { AnalysisResult, SampleChartItem, HealthResponse } from '../types/api';

const API_URL = import.meta.env.VITE_API_URL ?? 'http://localhost:8000';

async function safeFetch(input: RequestInfo | URL, init?: RequestInit): Promise<Response> {
  try {
    return await fetch(input, init);
  } catch {
    throw new Error(
      `Cannot connect to the backend API at ${API_URL}. Please ensure the backend server is running (uvicorn app.main:app --reload --port 8000).`
    );
  }
}

export const api = {
  async health(): Promise<HealthResponse> {
    const res = await safeFetch(`${API_URL}/api/health`);
    if (!res.ok) throw new Error('Backend unreachable');
    return res.json();
  },

  async listSamples(): Promise<SampleChartItem[]> {
    const res = await safeFetch(`${API_URL}/api/samples`);
    if (!res.ok) throw new Error('Failed to load samples');
    return res.json();
  },

  getSampleImageUrl(sampleId: string): string {
    return `${API_URL}/api/samples/${sampleId}/image`;
  },

  async analyze(file: File, threshold: number): Promise<AnalysisResult> {
    const form = new FormData();
    form.append('file', file);
    form.append('threshold', String(threshold));
    const res = await safeFetch(`${API_URL}/api/analyze`, { method: 'POST', body: form });
    if (!res.ok) {
      const err = await res.json().catch(() => ({ detail: 'Unknown server error' }));
      throw new Error(err.detail ?? 'Analysis failed');
    }
    return res.json();
  },

  async analyzeSample(sampleId: string, threshold: number): Promise<AnalysisResult> {
    const imgUrl = `${API_URL}/api/samples/${sampleId}/image`;
    const imgRes = await safeFetch(imgUrl);
    if (!imgRes.ok) throw new Error('Failed to fetch sample image');
    const blob = await imgRes.blob();
    const file = new File([blob], `${sampleId}.png`, { type: 'image/png' });
    return this.analyze(file, threshold);
  },
};
