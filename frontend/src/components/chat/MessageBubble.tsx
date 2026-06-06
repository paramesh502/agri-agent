"use client";
import React from "react";
import ReactMarkdown from "react-markdown";
import { Leaf, User, Wrench } from "lucide-react";
import { Message } from "@/types";
import { clsx } from "clsx";

interface Props {
  message: Message;
}

const TOOL_LABELS: Record<string, string> = {
  weather_tool: "Weather",
  market_tool: "Market Prices",
  rag_tool: "Knowledge Base",
};

const URGENCY_COLORS: Record<string, string> = {
  CRITICAL: "bg-red-100 text-red-800 border-red-300",
  HIGH: "bg-orange-100 text-orange-800 border-orange-300",
  MEDIUM: "bg-yellow-100 text-yellow-800 border-yellow-300",
  LOW: "bg-green-100 text-green-800 border-green-300",
};

export default function MessageBubble({ message }: Props) {
  const isUser = message.role === "user";

  return (
    <div className={clsx("flex gap-3 animate-slide-up", isUser ? "flex-row-reverse" : "flex-row")}>
      {/* Avatar */}
      <div
        className={clsx(
          "flex-shrink-0 w-8 h-8 rounded-full flex items-center justify-center",
          isUser ? "bg-agri-600" : "bg-agri-700"
        )}
      >
        {isUser ? <User size={16} className="text-white" /> : <Leaf size={16} className="text-white" />}
      </div>

      <div className={clsx("max-w-[78%] flex flex-col gap-2", isUser ? "items-end" : "items-start")}>
        {/* Image preview */}
        {message.imagePreview && (
          <img
            src={message.imagePreview}
            alt="Crop upload"
            className="rounded-xl max-h-48 object-cover border-2 border-agri-200"
          />
        )}

        {/* Main bubble */}
        <div
          className={clsx(
            "rounded-2xl px-4 py-3 text-sm leading-relaxed shadow-sm",
            isUser
              ? "bg-agri-600 text-white rounded-tr-none"
              : "bg-white text-gray-800 border border-agri-100 rounded-tl-none"
          )}
        >
          {isUser ? (
            <p>{message.content}</p>
          ) : (
            <div className="prose prose-sm max-w-none">
              <ReactMarkdown>{message.content}</ReactMarkdown>
            </div>
          )}
        </div>

        {/* Tool calls badge */}
        {message.toolCalls && message.toolCalls.length > 0 && (
          <div className="flex flex-wrap gap-1">
            {message.toolCalls.map((tc, i) => (
              <span
                key={i}
                className="inline-flex items-center gap-1 text-xs bg-agri-50 border border-agri-200 text-agri-700 px-2 py-0.5 rounded-full"
              >
                <Wrench size={10} />
                {TOOL_LABELS[tc.tool] ?? tc.tool}
              </span>
            ))}
          </div>
        )}

        <span className="text-xs text-gray-400">
          {message.timestamp.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}
        </span>
      </div>
    </div>
  );
}
