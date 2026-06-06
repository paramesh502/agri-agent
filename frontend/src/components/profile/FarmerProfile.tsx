"use client";
import React, { useState } from "react";
import { MapPin, Leaf, User, ChevronDown, ChevronUp } from "lucide-react";
import { FarmerContext } from "@/types";
import { clsx } from "clsx";

interface Props {
  context: FarmerContext;
  onUpdate?: (name: string, location: string) => void;
}

export default function FarmerProfile({ context, onUpdate }: Props) {
  const [expanded, setExpanded] = useState(false);
  const hasCrops = context.crops && context.crops.length > 0;
  const hasInfo = context.farmer_name || context.location || hasCrops;

  if (!hasInfo) {
    return (
      <div className="px-4 py-2 bg-soil-50 border-b border-agri-100 text-xs text-gray-500">
        Tell me about your farm to get personalized advice
      </div>
    );
  }

  return (
    <div className="bg-soil-50 border-b border-agri-100">
      <button
        onClick={() => setExpanded(!expanded)}
        className="w-full flex items-center justify-between px-4 py-2 text-left hover:bg-soil-100 transition-colors"
      >
        <div className="flex items-center gap-3 text-sm">
          <div className="w-7 h-7 rounded-full bg-agri-700 flex items-center justify-center">
            <User size={14} className="text-white" />
          </div>
          <div className="flex items-center gap-2 text-gray-700">
            {context.farmer_name && <span className="font-medium">{context.farmer_name}</span>}
            {context.location && (
              <span className="flex items-center gap-0.5 text-gray-500">
                <MapPin size={11} />
                {context.location}
              </span>
            )}
            {hasCrops && (
              <span className="flex items-center gap-0.5 text-agri-700">
                <Leaf size={11} />
                {context.crops.map((c) => c.crop).join(", ")}
              </span>
            )}
          </div>
        </div>
        {expanded ? <ChevronUp size={14} className="text-gray-400" /> : <ChevronDown size={14} className="text-gray-400" />}
      </button>

      {expanded && hasCrops && (
        <div className="px-4 pb-3 grid grid-cols-2 gap-2">
          {context.crops.map((crop, i) => (
            <div key={i} className="bg-white rounded-lg p-2 border border-agri-100 text-xs">
              <p className="font-semibold text-agri-700 capitalize">{crop.crop}</p>
              {crop.area_acres && <p className="text-gray-500">{crop.area_acres} acres</p>}
              {crop.soil_type && <p className="text-gray-500">Soil: {crop.soil_type}</p>}
              {crop.irrigation && <p className="text-gray-500">Irrigation: {crop.irrigation}</p>}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
