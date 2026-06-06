"use client";
import React from "react";
import { AlertTriangle, CheckCircle, Leaf, Shield } from "lucide-react";
import { DiseaseResult } from "@/types";
import { clsx } from "clsx";

interface Props {
  result: DiseaseResult;
}

const URGENCY_CONFIG = {
  CRITICAL: { color: "border-red-500 bg-red-50", badge: "bg-red-600 text-white", icon: AlertTriangle },
  HIGH: { color: "border-orange-400 bg-orange-50", badge: "bg-orange-500 text-white", icon: AlertTriangle },
  MEDIUM: { color: "border-yellow-400 bg-yellow-50", badge: "bg-yellow-500 text-white", icon: AlertTriangle },
  LOW: { color: "border-green-400 bg-green-50", badge: "bg-green-600 text-white", icon: CheckCircle },
};

export default function DiseaseCard({ result }: Props) {
  const config = URGENCY_CONFIG[result.urgency] ?? URGENCY_CONFIG.LOW;
  const Icon = result.healthy ? CheckCircle : config.icon;

  return (
    <div className={clsx("rounded-2xl border-2 p-4 space-y-3 shadow-sm animate-slide-up", config.color)}>
      {/* Header */}
      <div className="flex items-start justify-between gap-2">
        <div className="flex items-center gap-2">
          <Leaf size={20} className="text-agri-600 flex-shrink-0" />
          <div>
            <p className="font-semibold text-gray-900 capitalize">{result.crop}</p>
            <p className="text-sm text-gray-600">{result.disease}</p>
          </div>
        </div>
        <span className={clsx("text-xs font-bold px-2 py-1 rounded-full flex-shrink-0", config.badge)}>
          {result.urgency}
        </span>
      </div>

      {/* Confidence */}
      <div className="flex items-center gap-2 text-sm">
        <Icon size={14} className={result.healthy ? "text-green-600" : "text-orange-500"} />
        <span className="text-gray-600">Confidence: <strong>{result.confidence}</strong></span>
      </div>

      {/* Description */}
      <p className="text-sm text-gray-700">{result.description}</p>

      {/* Treatment */}
      <div className="bg-white rounded-xl p-3 border border-current/20">
        <p className="text-xs font-semibold text-gray-500 uppercase tracking-wide mb-1">Treatment</p>
        <p className="text-sm text-gray-800">{result.treatment}</p>
      </div>

      {/* Prevention */}
      {result.prevention?.length > 0 && (
        <div>
          <div className="flex items-center gap-1 mb-1">
            <Shield size={13} className="text-agri-600" />
            <p className="text-xs font-semibold text-gray-500 uppercase tracking-wide">Prevention</p>
          </div>
          <ul className="space-y-0.5">
            {result.prevention.map((p, i) => (
              <li key={i} className="text-sm text-gray-700 flex gap-1.5">
                <span className="text-agri-500 mt-0.5">•</span>
                {p}
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
