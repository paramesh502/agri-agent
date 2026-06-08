"use client";
import React, { useState, useRef, useEffect, useCallback } from "react";
import { v4 as uuidv4 } from "uuid";
import { Leaf, ScanLine, Loader2 } from "lucide-react";
import MessageBubble from "@/components/chat/MessageBubble";
import ChatInput from "@/components/chat/ChatInput";
import DiseaseCard from "@/components/chat/DiseaseCard";
import FarmerProfile from "@/components/profile/FarmerProfile";
import { sendMessage, analyzeImage, getFarmerProfile } from "@/lib/api";
import { getSessionId } from "@/lib/session";
import type { Message, FarmerContext, DiseaseResult } from "@/types";

export default function HomePage() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [analyzing, setAnalyzing] = useState(false);
  const [farmerContext, setFarmerContext] = useState<FarmerContext>({ crops: [] });
  const [diseaseResult, setDiseaseResult] = useState<DiseaseResult | null>(null);
  const bottomRef = useRef<HTMLDivElement>(null);
  const sessionId = getSessionId();

  useEffect(() => {
    setMessages([
      {
        id: "welcome",
        role: "assistant",
        content:
          "Namaste! I'm AgriAgent, your AI farming assistant.\n\nI can help you with:\n- **Crop advice** from ICAR/KVK knowledge base\n- **Disease detection** — upload a leaf photo\n- **Weather & spray advisory** for your location\n- **Market prices** from Agmarknet\n\nTell me about your farm or ask any question!",
        timestamp: new Date(),
      },
    ]);
    refreshProfile();
  }, []);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, diseaseResult]);

  const refreshProfile = async () => {
    try {
      const data = await getFarmerProfile(sessionId);
      if (data.profile && Object.keys(data.profile).length > 0) {
        setFarmerContext(data.profile);
      }
    } catch {}
  };

  const handleSend = async () => {
    const text = input.trim();
    if (!text || loading) return;

    const userMsg: Message = {
      id: uuidv4(),
      role: "user",
      content: text,
      timestamp: new Date(),
    };
    setMessages((prev) => [...prev, userMsg]);
    setInput("");
    setLoading(true);
    setDiseaseResult(null);

    try {
      const data = await sendMessage(sessionId, text);
      const aiMsg: Message = {
        id: uuidv4(),
        role: "assistant",
        content: data.response,
        toolCalls: data.tool_calls,
        timestamp: new Date(),
      };
      setMessages((prev) => [...prev, aiMsg]);
      if (data.farmer_context) setFarmerContext(data.farmer_context);
    } catch (err: any) {
      const msg = err?.message?.includes("429") || err?.message?.includes("quota")
        ? "Gemini API rate limit reached. Please wait 1 minute and try again (free tier: 15 requests/min)."
        : "Sorry, I encountered an error. Please try again.";
      setMessages((prev) => [
        ...prev,
        { id: uuidv4(), role: "assistant", content: msg, timestamp: new Date() },
      ]);
    } finally {
      setLoading(false);
    }
  };

  const handleImageUpload = async (file: File) => {
    const preview = URL.createObjectURL(file);
    const userMsg: Message = {
      id: uuidv4(),
      role: "user",
      content: "Analyzing this crop image for disease...",
      imagePreview: preview,
      timestamp: new Date(),
    };
    setMessages((prev) => [...prev, userMsg]);
    setAnalyzing(true);
    setDiseaseResult(null);

    try {
      const result = await analyzeImage(file);
      setDiseaseResult(result);

      const summary = result.healthy
        ? `✅ Your ${result.crop} looks healthy! ${result.description}`
        : `🔍 Detected: **${result.disease}** on ${result.crop} (${result.confidence} confidence). See the detailed analysis below.`;

      setMessages((prev) => [
        ...prev,
        { id: uuidv4(), role: "assistant", content: summary, timestamp: new Date() },
      ]);
    } catch (err: any) {
      setMessages((prev) => [
        ...prev,
        {
          id: uuidv4(),
          role: "assistant",
          content: `Could not analyze image: ${err.message}`,
          timestamp: new Date(),
        },
      ]);
    } finally {
      setAnalyzing(false);
    }
  };

  return (
    <div className="flex flex-col h-screen max-w-3xl mx-auto shadow-xl">
      {/* Header */}
      <header className="bg-agri-700 text-white px-4 py-3 flex items-center gap-3 shadow-md flex-shrink-0">
        <div className="w-9 h-9 rounded-full bg-agri-500 flex items-center justify-center">
          <Leaf size={20} className="text-white" />
        </div>
        <div>
          <h1 className="font-bold text-lg leading-tight">AgriAgent</h1>
          <p className="text-agri-200 text-xs">Powered by Gemini · ICAR · Agmarknet</p>
        </div>
        {(analyzing) && (
          <div className="ml-auto flex items-center gap-2 text-agri-200 text-xs">
            <ScanLine size={14} className="animate-pulse" />
            Analyzing...
          </div>
        )}
      </header>

      {/* Farmer profile bar */}
      <FarmerProfile context={farmerContext} />

      {/* Messages */}
      <div className="flex-1 overflow-y-auto scrollbar-thin p-4 space-y-4 bg-agri-50">
        {messages.map((msg) => (
          <MessageBubble key={msg.id} message={msg} />
        ))}

        {diseaseResult && !diseaseResult.error && (
          <div className="animate-fade-in">
            <DiseaseCard result={diseaseResult} />
          </div>
        )}

        {(loading || analyzing) && (
          <div className="flex gap-3 animate-fade-in">
            <div className="w-8 h-8 rounded-full bg-agri-700 flex items-center justify-center flex-shrink-0">
              <Leaf size={16} className="text-white" />
            </div>
            <div className="bg-white border border-agri-100 rounded-2xl rounded-tl-none px-4 py-3 shadow-sm">
              <div className="flex gap-1.5 items-center h-5">
                <span className="w-1.5 h-1.5 bg-agri-400 rounded-full animate-bounce [animation-delay:0ms]" />
                <span className="w-1.5 h-1.5 bg-agri-400 rounded-full animate-bounce [animation-delay:150ms]" />
                <span className="w-1.5 h-1.5 bg-agri-400 rounded-full animate-bounce [animation-delay:300ms]" />
              </div>
            </div>
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      {/* Input */}
      <ChatInput
        value={input}
        onChange={setInput}
        onSend={handleSend}
        onImageUpload={handleImageUpload}
        loading={loading || analyzing}
      />
    </div>
  );
}
