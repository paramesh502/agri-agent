"use client";
import React, { useRef, KeyboardEvent } from "react";
import { Send, ImagePlus, Loader2 } from "lucide-react";

interface Props {
  value: string;
  onChange: (v: string) => void;
  onSend: () => void;
  onImageUpload: (file: File) => void;
  loading: boolean;
}

const SUGGESTIONS = [
  "How do I control aphids on tomatoes?",
  "What fertilizer for rice?",
  "Can I spray pesticide tomorrow?",
  "What is today's tomato price?",
];

export default function ChatInput({ value, onChange, onSend, onImageUpload, loading }: Props) {
  const fileRef = useRef<HTMLInputElement>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  const handleKey = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      onSend();
    }
  };

  const handleFile = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) onImageUpload(file);
    e.target.value = "";
  };

  return (
    <div className="border-t border-agri-100 bg-white p-4 space-y-3">
      {/* Suggestion chips */}
      {!value && (
        <div className="flex flex-wrap gap-2">
          {SUGGESTIONS.map((s) => (
            <button
              key={s}
              onClick={() => onChange(s)}
              className="text-xs bg-agri-50 hover:bg-agri-100 border border-agri-200 text-agri-700 px-3 py-1.5 rounded-full transition-colors"
            >
              {s}
            </button>
          ))}
        </div>
      )}

      <div className="flex items-end gap-2">
        {/* Image upload */}
        <button
          onClick={() => fileRef.current?.click()}
          disabled={loading}
          className="flex-shrink-0 p-2.5 rounded-xl border border-agri-200 hover:bg-agri-50 text-agri-600 transition-colors disabled:opacity-50"
          title="Upload crop image for disease analysis"
        >
          <ImagePlus size={20} />
        </button>
        <input
          ref={fileRef}
          type="file"
          accept="image/jpeg,image/png,image/webp"
          onChange={handleFile}
          className="hidden"
        />

        {/* Textarea */}
        <textarea
          ref={textareaRef}
          value={value}
          onChange={(e) => onChange(e.target.value)}
          onKeyDown={handleKey}
          placeholder="Ask about your crops, weather, prices... (Enter to send)"
          rows={1}
          className="flex-1 resize-none rounded-xl border border-agri-200 px-4 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-agri-400 focus:border-transparent bg-agri-50 placeholder-gray-400"
          style={{ maxHeight: "120px", overflowY: "auto" }}
        />

        {/* Send */}
        <button
          onClick={onSend}
          disabled={loading || !value.trim()}
          className="flex-shrink-0 p-2.5 rounded-xl bg-agri-600 hover:bg-agri-700 text-white transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
        >
          {loading ? <Loader2 size={20} className="animate-spin" /> : <Send size={20} />}
        </button>
      </div>
    </div>
  );
}
