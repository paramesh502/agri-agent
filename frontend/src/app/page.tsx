"use client";
import React, { useState, useRef, useEffect } from "react";
import { v4 as uuidv4 } from "uuid";
import { Leaf, ScanLine, BookOpen, CloudSun, TrendingUp, Microscope } from "lucide-react";
import MessageBubble from "@/components/chat/MessageBubble";
import ChatInput from "@/components/chat/ChatInput";
import DiseaseCard from "@/components/chat/DiseaseCard";
import FarmerProfile from "@/components/profile/FarmerProfile";
import { sendMessage, analyzeImage, getFarmerProfile } from "@/lib/api";
import { getSessionId } from "@/lib/session";
import type { Message, FarmerContext, DiseaseResult } from "@/types";

const FEATURES = [
  {
    icon: BookOpen,
    title: "Crop Knowledge",
    desc: "ICAR & KVK expert advice on cultivation, pest control, and soil management",
  },
  {
    icon: Microscope,
    title: "Disease Detection",
    desc: "Upload a leaf photo to instantly identify diseases and get treatment plans",
  },
  {
    icon: CloudSun,
    title: "Weather & Spray Advisory",
    desc: "Real-time conditions with safe spray window recommendations",
  },
  {
    icon: TrendingUp,
    title: "Market Prices",
    desc: "Live mandi prices from Agmarknet across all Indian states",
  },
];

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
      const msg =
        err?.message?.includes("429") || err?.message?.includes("quota")
          ? "API rate limit reached. Please wait a moment and try again."
          : "Something went wrong. Please try again.";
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
        ? `Your ${result.crop} looks healthy. ${result.description}`
        : `Detected: **${result.disease}** on ${result.crop} (${result.confidence} confidence). See the detailed analysis below.`;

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

  const isEmpty = messages.length === 0;

  return (
    <div className="flex flex-col h-screen max-w-3xl mx-auto shadow-xl">
      {/* Header */}
      <header className="bg-agri-700 text-white px-5 py-4 flex items-center gap-3 shadow-md flex-shrink-0">
        <div className="w-9 h-9 rounded-full bg-agri-500 flex items-center justify-center">
          <Leaf size={20} className="text-white" />
        </div>
        <div className="flex-1">
          <h1 className="font-bold text-lg leading-tight tracking-tight">AgriAgent</h1>
          <p className="text-agri-200 text-xs">Powered by Gemini · ICAR · Agmarknet</p>
        </div>
        {analyzing && (
          <div className="flex items-center gap-2 text-agri-200 text-xs">
            <ScanLine size={14} className="animate-pulse" />
            Analyzing...
          </div>
        )}
      </header>

      {/* Farmer profile bar */}
      <FarmerProfile context={farmerContext} />

      {/* Messages / Welcome */}
      <div className="flex-1 overflow-y-auto scrollbar-thin p-4 bg-agri-50">
        {isEmpty ? (
          <div className="flex flex-col items-center justify-center h-full gap-6 py-8">
            {/* Hero */}
            <div className="text-center space-y-2">
              <div className="w-14 h-14 rounded-2xl bg-agri-700 flex items-center justify-center mx-auto shadow-md">
                <Leaf size={28} className="text-white" />
              </div>
              <h2 className="text-xl font-bold text-agri-800">Namaste, welcome to AgriAgent</h2>
              <p className="text-sm text-gray-500 max-w-xs">
                Your AI-powered farming assistant. Ask anything about your crops.
              </p>
            </div>

            {/* Feature cards */}
            <div className="grid grid-cols-2 gap-3 w-full max-w-md">
              {FEATURES.map(({ icon: Icon, title, desc }) => (
                <div
                  key={title}
                  className="bg-white rounded-2xl p-4 border border-agri-100 shadow-sm hover:shadow-md hover:border-agri-300 transition-all cursor-default"
                >
                  <div className="w-8 h-8 rounded-lg bg-agri-50 flex items-center justify-center mb-2">
                    <Icon size={16} className="text-agri-600" />
                  </div>
                  <p className="text-sm font-semibold text-gray-800 mb-0.5">{title}</p>
                  <p className="text-xs text-gray-400 leading-relaxed">{desc}</p>
                </div>
              ))}
            </div>
          </div>
        ) : (
          <div className="space-y-4">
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
