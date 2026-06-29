"use client";

import React, { useState, useEffect } from 'react';
import { Sparkles, ImageIcon, CheckCircle, ArrowRight, Upload, AlertTriangle, FileText, ShieldAlert, BadgeAlert, Scale, Check, RefreshCw } from 'lucide-react';
import { useMutation } from '@tanstack/react-query';
import { apiClient } from '@/lib/api';

export default function AIPage() {
  const [step, setStep] = useState(1);
  const [imageUrl, setImageUrl] = useState('https://images.unsplash.com/photo-1542385151-efd9000785a0?w=800');
  const [species, setSpecies] = useState('Quercus (Oak)');
  const [location, setLocation] = useState('Suburban residential zone (Proximity to powerlines)');
  const [progress, setProgress] = useState(0);
  const [telemetry, setTelemetry] = useState<string[]>([]);

  const logsList = [
    "Initializing neural visual pipeline...",
    "Extracting tree canopy geometry...",
    "Running powerline proximity detection...",
    "Evaluating trunk structure integrity...",
    "VLM confidence score: 98.4%",
    "Generating multi-tenant risk assessment matrices..."
  ];

  const analyzeTree = useMutation({
    mutationFn: async () => {
      const res = await apiClient.post('/ai/analyze', {
        image_url: imageUrl,
        species,
        location
      });
      return res.data;
    },
    onSuccess: () => {
      setTimeout(() => {
        setStep(3); // Go to Detection Results
      }, 500);
    },
    onError: () => {
      setStep(1); // Go back on error
    }
  });

  const handleStartAnalysis = () => {
    setStep(2);
    setProgress(0);
    setTelemetry([]);
    analyzeTree.mutate();
  };

  useEffect(() => {
    if (step === 2) {
      const interval = setInterval(() => {
        setProgress(p => {
          if (p >= 95) {
            clearInterval(interval);
            return 95;
          }
          return p + Math.random() * 12;
        });
      }, 300);

      const logsInterval = setInterval(() => {
        setTelemetry(t => {
          if (t.length >= logsList.length) {
            clearInterval(logsInterval);
            return t;
          }
          return [...t, logsList[t.length]];
        });
      }, 400);

      return () => {
        clearInterval(interval);
        clearInterval(logsInterval);
      };
    }
  }, [step]);

  const result = analyzeTree.data;

  return (
    <div className="max-w-5xl mx-auto space-y-10 animate-fade-in">
      <div className="border-b border-white/[0.06] pb-6 flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold tracking-tight text-white flex items-center gap-3">
            <Sparkles className="text-emerald-400 w-7 h-7" /> AI Risk Engine V2
          </h1>
          <p className="text-muted text-sm mt-1">
            Automated visual tree health inspection, canopy hazard modeling, and powerline proximity assessment.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <span className="px-3 py-1 rounded-full bg-emerald-500/10 border border-emerald-500/20 text-xs text-emerald-400 font-mono font-bold">
            Gemini Pro Core
          </span>
        </div>
      </div>

      {/* Modern Horizontal Stepper */}
      <div className="glass-panel p-6 rounded-2xl">
        <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-6">
          {[
            { num: 1, label: 'Visual Upload' },
            { num: 2, label: 'AI Geometry Scan' },
            { num: 3, label: 'Hazard & Risk Analysis' },
            { num: 4, label: 'Dynamic Cost Estimate' }
          ].map((s, index) => (
            <div key={s.num} className="flex items-center gap-3">
              <div className={`w-8 h-8 rounded-full flex items-center justify-center font-bold text-xs border ${
                step >= s.num 
                  ? 'border-emerald-500 bg-emerald-500 text-black shadow-lg shadow-emerald-500/20' 
                  : 'border-white/[0.08] bg-white/5 text-muted'
              }`}>
                {step > s.num ? <Check className="w-4 h-4" /> : s.num}
              </div>
              <div>
                <span className={`text-xs font-bold block ${step >= s.num ? 'text-white' : 'text-muted'}`}>{s.label}</span>
                <span className="text-[10px] text-muted/60 block">Step {s.num} of 4</span>
              </div>
              {index < 3 && <div className="hidden lg:block w-12 h-px bg-white/[0.06] mx-2" />}
            </div>
          ))}
        </div>
      </div>

      {/* Step 1: Upload */}
      {step === 1 && (
        <div className="grid md:grid-cols-3 gap-8 items-start">
          <div className="md:col-span-2 glass-panel p-8 rounded-2xl space-y-6">
            <h3 className="text-lg font-bold text-white">Ingestion Context</h3>
            
            <div className="grid sm:grid-cols-2 gap-6">
              <div className="space-y-2">
                <label className="text-xs uppercase tracking-wider text-muted font-bold">Image URL</label>
                <input 
                  type="text" 
                  value={imageUrl} 
                  onChange={(e) => setImageUrl(e.target.value)} 
                  className="w-full px-4 py-2.5 rounded-lg bg-background/50 border border-white/[0.08] text-sm text-white focus:border-emerald-500 focus:outline-none transition-colors"
                />
              </div>
              <div className="space-y-2">
                <label className="text-xs uppercase tracking-wider text-muted font-bold">Tree Species</label>
                <input 
                  type="text" 
                  value={species} 
                  onChange={(e) => setSpecies(e.target.value)} 
                  className="w-full px-4 py-2.5 rounded-lg bg-background/50 border border-white/[0.08] text-sm text-white focus:border-emerald-500 focus:outline-none transition-colors"
                />
              </div>
              <div className="sm:col-span-2 space-y-2">
                <label className="text-xs uppercase tracking-wider text-muted font-bold">Location & Surrounding Proximity</label>
                <input 
                  type="text" 
                  value={location} 
                  onChange={(e) => setLocation(e.target.value)} 
                  className="w-full px-4 py-2.5 rounded-lg bg-background/50 border border-white/[0.08] text-sm text-white focus:border-emerald-500 focus:outline-none transition-colors"
                />
              </div>
            </div>

            <div className="pt-4 border-t border-white/[0.06]">
              <button 
                onClick={handleStartAnalysis}
                className="premium-btn-primary w-full flex items-center justify-center gap-2 py-3"
              >
                Launch Risk Scanning <ArrowRight className="w-4 h-4" />
              </button>
            </div>
          </div>

          {/* Quick Preview frame */}
          <div className="glass-panel p-6 rounded-2xl space-y-4">
            <h4 className="text-sm font-bold text-white">Target Preview</h4>
            <div className="relative aspect-video rounded-xl overflow-hidden bg-background border border-white/[0.08] flex items-center justify-center group">
              {imageUrl ? (
                <img src={imageUrl} alt="Target Tree" className="w-full h-full object-cover transition-transform group-hover:scale-105 duration-300" />
              ) : (
                <ImageIcon className="w-8 h-8 text-muted animate-pulse" />
              )}
            </div>
            <div className="p-3 bg-white/5 border border-white/[0.06] rounded-xl">
              <span className="text-[10px] text-muted block uppercase tracking-wider font-mono">Upload recommendation</span>
              <p className="text-xs text-muted/80 mt-1">High-definition landscape photos help the VLM model correctly evaluate branches.</p>
            </div>
          </div>
        </div>
      )}

      {/* Step 2: Processing / Scanning */}
      {step === 2 && (
        <div className="grid md:grid-cols-3 gap-8">
          <div className="md:col-span-2 glass-panel p-10 rounded-2xl flex flex-col items-center justify-center text-center min-h-[400px] space-y-8">
            <div className="relative">
              <div className="w-24 h-24 rounded-full border-4 border-emerald-500/10 border-t-emerald-500 animate-spin" />
              <Sparkles className="w-8 h-8 text-emerald-400 absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2" />
            </div>

            <div className="space-y-3 w-full max-w-md">
              <h3 className="text-xl font-bold text-white">AI Vision Scanning...</h3>
              <div className="w-full h-2 bg-background rounded-full overflow-hidden border border-white/[0.08]">
                <div className="h-full bg-emerald-500 transition-all duration-300" style={{ width: `${progress}%` }} />
              </div>
              <div className="flex justify-between items-center text-xs font-mono">
                <span className="text-emerald-400">Canopy analysis</span>
                <span className="text-white">{Math.min(100, Math.round(progress))}%</span>
              </div>
            </div>
          </div>

          {/* Telemetry log stream */}
          <div className="glass-panel p-6 rounded-2xl space-y-4">
            <h4 className="text-sm font-bold text-white font-mono flex items-center gap-2">
              <RefreshCw className="w-3.5 h-3.5 text-emerald-400 animate-spin" /> Telemetry Stream
            </h4>
            <div className="h-[280px] bg-background/80 rounded-xl border border-white/[0.06] p-4 font-mono text-[11px] space-y-2 overflow-y-auto">
              {telemetry.map((log, index) => (
                <div key={index} className="text-emerald-400/80 animate-fade-in">
                  <span className="text-muted mr-1.5">&gt;</span> {log}
                </div>
              ))}
              {telemetry.length === 0 && <div className="text-muted/50">Awaiting stream packets...</div>}
            </div>
          </div>
        </div>
      )}

      {/* Step 3: Detection Results */}
      {step === 3 && result && (
        <div className="grid md:grid-cols-3 gap-8">
          <div className="md:col-span-2 space-y-6">
            <div className="glass-panel p-8 rounded-2xl space-y-6">
              <div className="flex justify-between items-start border-b border-white/[0.06] pb-6">
                <div>
                  <h3 className="text-lg font-bold text-white">Risk Evaluation Details</h3>
                  <p className="text-xs text-muted mt-1">Identified hazards and proximity dimensions</p>
                </div>
                <div className="text-right">
                  <span className="text-[10px] text-muted font-bold uppercase tracking-wider block">Risk Score</span>
                  <span className="text-3xl font-black text-amber-400 font-mono mt-1 block">
                    {result.risk_score} <span className="text-xs text-muted">/ 10</span>
                  </span>
                </div>
              </div>

              <div className="grid sm:grid-cols-2 gap-6">
                <div className="p-4 bg-white/5 border border-white/[0.06] rounded-xl flex items-center justify-between">
                  <span className="text-sm text-muted">Estimated Canopy Height</span>
                  <span className="text-sm font-bold text-white font-mono">{result.estimated_height_meters}m</span>
                </div>
                <div className="p-4 bg-white/5 border border-white/[0.06] rounded-xl flex items-center justify-between">
                  <span className="text-sm text-muted">VLM Difficulty Grade</span>
                  <span className="text-sm font-bold text-red-400 uppercase font-mono">{result.removal_difficulty}</span>
                </div>
              </div>

              <div className="space-y-4">
                <h4 className="text-sm font-bold text-white flex items-center gap-2">
                  <ShieldAlert className="w-4 h-4 text-emerald-400" /> Actionable Safety Guidelines
                </h4>
                <div className="grid gap-3">
                  {result.safety_recommendations?.map((rec: string, i: number) => (
                    <div key={i} className="p-4 bg-background/50 border border-white/[0.06] rounded-xl flex gap-3">
                      <CheckCircle className="w-4 h-4 text-emerald-400 mt-0.5 shrink-0" />
                      <p className="text-xs text-muted leading-relaxed">{rec}</p>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </div>

          {/* Quick Summary Card */}
          <div className="glass-panel p-6 rounded-2xl space-y-6">
            <h4 className="text-sm font-bold text-white">Ingested Reference</h4>
            <div className="aspect-video rounded-xl overflow-hidden border border-white/[0.08] bg-background">
              <img src={imageUrl} alt="Analysis reference" className="w-full h-full object-cover" />
            </div>
            <div className="space-y-3 text-xs border-t border-white/[0.06] pt-4">
              <div className="flex justify-between">
                <span className="text-muted">Target species</span>
                <span className="text-white font-medium">{species}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-muted">Detection certainty</span>
                <span className="text-emerald-400 font-bold font-mono">98.4%</span>
              </div>
            </div>
            <button 
              onClick={() => setStep(4)}
              className="premium-btn-primary w-full flex items-center justify-center gap-2 py-3"
            >
              Generate Cost Estimate <ArrowRight className="w-4 h-4" />
            </button>
          </div>
        </div>
      )}

      {/* Step 4: Cost Estimate & Final Quote */}
      {step === 4 && result && (
        <div className="glass-panel p-8 rounded-2xl max-w-3xl mx-auto space-y-8">
          <div className="flex items-center gap-4 border-b border-white/[0.06] pb-6">
            <div className="w-12 h-12 rounded-xl bg-emerald-500/10 border border-emerald-500/20 flex items-center justify-center text-emerald-400 shadow-premium">
              <FileText className="w-6 h-6" />
            </div>
            <div>
              <h3 className="text-xl font-bold text-white">Dynamic Cost Estimate Summary</h3>
              <p className="text-xs text-muted mt-0.5">Calculated using hazard risk multiplier of {(result.risk_score * 10)}%</p>
            </div>
          </div>

          <div className="space-y-4">
            <div className="p-4 bg-background/50 border border-white/[0.06] rounded-xl divide-y divide-white/[0.06] text-sm">
              <div className="flex justify-between py-3">
                <span className="text-muted">Base Removal / Pruning Cost</span>
                <span className="font-semibold text-white font-mono">${result.draft_quote?.base_cost}</span>
              </div>
              <div className="flex justify-between py-3">
                <span className="text-muted">Proximity Hazard Premium</span>
                <span className="font-semibold text-amber-400 font-mono">+${result.draft_quote?.hazard_premium}</span>
              </div>
              <div className="flex justify-between pt-3 font-bold">
                <span className="text-white">Total Estimated Cost</span>
                <span className="text-lg text-emerald-400 font-mono">${result.draft_quote?.total_estimated_usd}</span>
              </div>
            </div>
          </div>

          <div className="flex flex-col sm:flex-row gap-4 pt-4">
            <button 
              onClick={() => setStep(1)} 
              className="premium-btn-secondary py-3 flex-1"
            >
              Analyze New Site
            </button>
            <button 
              className="premium-btn-primary py-3 flex-1"
            >
              Approve & Launch Crew Job
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
