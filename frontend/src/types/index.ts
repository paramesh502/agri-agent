export interface Message {
  id: string;
  role: "user" | "assistant";
  content: string;
  toolCalls?: ToolCall[];
  timestamp: Date;
  imagePreview?: string;
}

export interface ToolCall {
  tool: string;
  args: Record<string, unknown>;
}

export interface FarmProfile {
  crop: string;
  area_acres?: number;
  soil_type?: string;
  irrigation?: string;
}

export interface FarmerContext {
  farmer_name?: string;
  location?: string;
  state?: string;
  crops: FarmProfile[];
}

export interface DiseaseResult {
  crop: string;
  disease: string;
  healthy: boolean;
  confidence: "High" | "Medium" | "Low";
  description: string;
  treatment: string;
  prevention: string[];
  urgency: "CRITICAL" | "HIGH" | "MEDIUM" | "LOW";
  additional_notes?: string;
  error?: string;
}
