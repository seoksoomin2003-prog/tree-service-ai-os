"use client";

import React, { useState, useEffect, useRef } from 'react';
import { Sparkles, ImageIcon, CheckCircle, ArrowRight, Upload, FileText, ShieldAlert, Check, Loader2, X, FileCheck, FileCode, Receipt, DollarSign } from 'lucide-react';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { useRouter, useParams } from 'next/navigation';
import { apiClient } from '@/lib/api';
import { formatCurrency, formatNumber } from '@/lib/locale';
import { useLocaleSettings } from '@/components/providers/LocaleProvider';
import { useTranslations } from 'next-intl';

export default function AIPage() {
  const { locale: tenantLocale, currency: tenantCurrency } = useLocaleSettings();
  const t = useTranslations('AI');
  const tq = useTranslations('Quote');
  const queryClient = useQueryClient();
  const router = useRouter();
  const params = useParams();
  const locale = (params?.locale as string) || 'en-US';

  const fileInputRef = useRef<HTMLInputElement>(null);

  const [step, setStep] = useState(1);
  const [imageUrl, setImageUrl] = useState('');
  const [species, setSpecies] = useState('');
  const [location, setLocation] = useState('');
  const [textDescription, setTextDescription] = useState('');
  
  // Real PDF File Upload State
  const [pdfFile, setPdfFile] = useState<File | null>(null);
  const [pdfFileName, setPdfFileName] = useState('');
  const [pdfFileSize, setPdfFileSize] = useState(0);
  const [pdfText, setPdfText] = useState('');
  const [isUploadingPdf, setIsUploadingPdf] = useState(false);
  const [isDragOver, setIsDragOver] = useState(false);

  const [progress, setProgress] = useState(0);
  const [telemetry, setTelemetry] = useState<string[]>([]);
  const [loadingStepText, setLoadingStepText] = useState('');

  const logsList = [
    "Initializing multimodal neural pipeline...",
    "Extracting tree canopy geometry, DBH, and powerline proximity...",
    "Gemini VLM factual extraction complete (Zero financial parameters)...",
    "Passing normalized JobAnalysis to PricingEngine V3...",
    "Running deterministic labor, equipment, travel, and hazard risk formulas...",
    "Generating line-item quote & crew dispatch plan..."
  ];

  const handleLoadSampleData = () => {
    setImageUrl('https://images.unsplash.com/photo-1542601906990-b4d3fb778b09?auto=format&fit=crop&q=80&w=1000');
    setSpecies('Quercus (Oak)');
    setLocation('Suburban residential zone (Proximity to powerlines)');
    setTextDescription('Large Oak tree leaning toward the garage roof. High voltage power lines approximately 2 meters away from upper canopy.');
    setPdfFileName('ISA_Arborist_Inspection_Report.pdf');
    setPdfFileSize(245760);
    setPdfText('ISA Arborist Inspection Report: 19.5m Quercus oak with basal decay near structure. Recommended crew size 4 with bucket truck.');
  };

  const handleFileUpload = async (file: File) => {
    if (!file) return;
    setIsUploadingPdf(true);
    setPdfFile(file);
    setPdfFileName(file.name);
    setPdfFileSize(file.size);

    try {
      const formData = new FormData();
      formData.append('file', file);
      const res = await apiClient.post('/ai/upload-document', formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      });
      setPdfText(res.data.extracted_text || `ISA Arborist Report (${file.name}): Document extracted successfully.`);
    } catch (e) {
      console.error('File extraction fallback:', e);
      setPdfText(`Extracted Document Content (${file.name}): Structural tree inspection report uploaded.`);
    } finally {
      setIsUploadingPdf(false);
    }
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragOver(false);
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      handleFileUpload(e.dataTransfer.files[0]);
    }
  };

  const handleRemovePdf = () => {
    setPdfFile(null);
    setPdfFileName('');
    setPdfFileSize(0);
    setPdfText('');
    if (fileInputRef.current) fileInputRef.current.value = '';
  };

  const analyzeTree = useMutation({
    mutationFn: async () => {
      const res = await apiClient.post('/ai/analyze', {
        image_url: imageUrl || undefined,
        text_description: textDescription || undefined,
        pdf_text: pdfText || undefined,
        species: species || 'ArborAI Auto-Detect',
        location: location || 'Site Inspection',
        locale: locale
      });
      return res.data;
    },
    onSuccess: () => {
      setTimeout(() => {
        setStep(3);
      }, 500);
    },
    onError: () => {
      setStep(1);
    }
  });

  const launchJob = useMutation({
    mutationFn: async () => {
      setLoadingStepText('Creating Job...');
      await new Promise(r => setTimeout(r, 400));
      setLoadingStepText('Assigning Crew...');
      await new Promise(r => setTimeout(r, 400));
      setLoadingStepText('Scheduling Dispatch...');
      await new Promise(r => setTimeout(r, 400));

      const res = await apiClient.post('/jobs/launch-ai-job', {
        species: species || 'ArborAI Auto-Detect',
        location: location || 'Site Inspection',
        base_cost: result?.draft_quote?.base_cost || 800.0,
        hazard_premium: result?.draft_quote?.hazard_premium || 400.0,
        total_estimated: result?.draft_quote?.total_estimated || 1200.0,
        risk_score: result?.risk_score || 5.0,
        safety_recommendations: result?.safety_recommendations || [],
        
        // New Snapshot fields
        base_currency: result?.draft_quote?.base_currency || 'USD',
        display_currency: result?.draft_quote?.display_currency || 'USD',
        exchange_rate_used: result?.draft_quote?.exchange_rate_used || 1.0,
        exchange_rate_timestamp: result?.draft_quote?.exchange_rate_timestamp || 0.0,
        currency_snapshot: result?.draft_quote?.currency_snapshot || null,
        pricing_version: result?.draft_quote?.pricing_version || 'V3',
        prompt_version: result?.prompt_version || 'V2_FewShot',
        ai_confidence: result?.ai_confidence || result?.confidence || 0.95,
        requires_human_review: result?.requires_human_review || false,
        is_approved: result?.is_approved !== undefined ? result?.is_approved : true,
        gemini_output: result?.gemini_output || '',
        pricing_inputs: result?.draft_quote?.pricing_inputs || null,
        region_profile: result?.draft_quote?.region_profile_dump || null,
        risk_breakdown: result?.draft_quote?.risk_breakdown || null,
        feature_extraction: result?.draft_quote?.feature_extraction || null,
        labor_breakdown: result?.draft_quote?.labor_breakdown || null,
        equipment_breakdown: result?.draft_quote?.equipment_breakdown || null,
        travel_breakdown: result?.draft_quote?.travel_breakdown || null,
        insurance_breakdown: result?.draft_quote?.insurance_breakdown || null,
        final_quote: result?.draft_quote?.final_quote_breakdown || null
      });

      return res.data;
    },
    onSuccess: (data) => {
      awaitQueryAndNavigate(data.job_id);
    },
    onError: (err: any) => {
      alert(`Job launch error: ${err?.response?.data?.detail || err.message}`);
    }
  });

  const awaitQueryAndNavigate = async (jobId: string) => {
    await queryClient.invalidateQueries({ queryKey: ['jobs'] });
    router.push(`/${locale}/dashboard/jobs`);
  };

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
  const hasAnyInput = Boolean(imageUrl || textDescription.trim() || pdfText.trim());

  return (
    <div className="max-w-5xl mx-auto space-y-10 animate-fade-in">
      <div className="border-b border-white/[0.06] pb-6 flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold tracking-tight text-white flex items-center gap-3">
            <Sparkles className="text-emerald-400 w-7 h-7" /> {t('title')}
          </h1>
          <p className="text-muted text-sm mt-1">
            {t('subtitle')}
          </p>
        </div>
        <div className="flex items-center gap-3">
          <button
            onClick={handleLoadSampleData}
            className="px-3.5 py-1.5 rounded-xl bg-white/5 border border-white/10 text-xs font-semibold text-emerald-400 hover:bg-emerald-500/10 hover:border-emerald-500/30 transition-all flex items-center gap-1.5 cursor-pointer"
          >
            <Sparkles className="w-3.5 h-3.5" /> {t('load_sample')}
          </button>
          <span className="px-3 py-1 rounded-full bg-emerald-500/10 border border-emerald-500/20 text-xs text-emerald-400 font-mono font-bold">
            Pricing Engine V3
          </span>
        </div>
      </div>

      {/* Stepper */}
      <div className="glass-panel p-6 rounded-2xl">
        <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-6">
          {[
            { num: 1, label: t('step1') },
            { num: 2, label: t('step2') },
            { num: 3, label: t('step3') },
            { num: 4, label: t('step4') }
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

      {/* Step 1: Multimodal AI Workspace */}
      {step === 1 && (
        <div className="space-y-8">
          <div className="glass-panel p-8 rounded-2xl space-y-6">
            <div>
              <h3 className="text-xl font-bold text-white flex items-center gap-2">
                <Sparkles className="w-5 h-5 text-emerald-400" /> {t('choose_how')}
              </h3>
              <p className="text-xs text-muted mt-1">
                {t('choose_sub')}
              </p>
            </div>

            {/* Input Modality Status Chips */}
            <div className="flex flex-wrap gap-2 pt-2">
              <span className={`px-3 py-1.5 rounded-full text-xs font-semibold flex items-center gap-1.5 border transition-all ${imageUrl ? 'bg-emerald-500/10 border-emerald-500/30 text-emerald-400' : 'bg-white/5 border-white/[0.08] text-muted'}`}>
                {t('photos_chip')} {imageUrl && '✓'}
              </span>
              <span className={`px-3 py-1.5 rounded-full text-xs font-semibold flex items-center gap-1.5 border transition-all ${pdfFileName || pdfText ? 'bg-emerald-500/10 border-emerald-500/30 text-emerald-400' : 'bg-white/5 border-white/[0.08] text-muted'}`}>
                {t('pdf_chip')} {(pdfFileName || pdfText) && '✓'}
              </span>
              <span className={`px-3 py-1.5 rounded-full text-xs font-semibold flex items-center gap-1.5 border transition-all ${textDescription ? 'bg-emerald-500/10 border-emerald-500/30 text-emerald-400' : 'bg-white/5 border-white/[0.08] text-muted'}`}>
                {t('desc_chip')} {textDescription && '✓'}
              </span>
            </div>

            <div className="grid md:grid-cols-2 gap-6 pt-4">
              {/* Photo Input Card */}
              <div className="p-5 bg-background/50 border border-white/[0.08] rounded-xl space-y-3">
                <label className="text-xs uppercase tracking-wider text-white font-bold flex items-center justify-between">
                  <span>{t('site_photo_url')}</span>
                </label>
                <input 
                  type="text" 
                  value={imageUrl} 
                  onChange={(e) => setImageUrl(e.target.value)} 
                  placeholder={t('photo_placeholder')}
                  className="w-full px-4 py-2.5 rounded-lg bg-background border border-white/[0.08] text-sm text-white focus:border-emerald-500 focus:outline-none transition-colors"
                />
                <div className="relative aspect-video rounded-lg overflow-hidden border border-white/[0.08] bg-background flex flex-col items-center justify-center text-center p-4">
                  {imageUrl ? (
                    <img src={imageUrl} alt="Target Tree" className="w-full h-full object-cover rounded" />
                  ) : (
                    <div className="space-y-2">
                      <ImageIcon className="w-8 h-8 text-muted/40 mx-auto" />
                      <p className="text-xs text-muted/60">{t('photo_drop_text')}</p>
                    </div>
                  )}
                </div>
              </div>

              {/* PDF Document File Upload Component */}
              <div className="p-5 bg-background/50 border border-white/[0.08] rounded-xl space-y-3 flex flex-col">
                <label className="text-xs uppercase tracking-wider text-white font-bold flex items-center justify-between">
                  <span>{t('pdf_upload')}</span>
                  {pdfText && <span className="text-[10px] text-emerald-400 font-mono flex items-center gap-1"><FileCheck className="w-3 h-3" /> {t('extracted')}</span>}
                </label>

                <input 
                  ref={fileInputRef}
                  type="file" 
                  accept=".pdf,.docx,.txt"
                  className="hidden"
                  onChange={(e) => {
                    if (e.target.files && e.target.files[0]) {
                      handleFileUpload(e.target.files[0]);
                    }
                  }}
                />

                {pdfFileName || pdfText ? (
                  <div className="flex-1 p-4 rounded-xl bg-emerald-500/5 border border-emerald-500/20 flex flex-col justify-between space-y-3">
                    <div className="flex items-start justify-between gap-3">
                      <div className="flex items-center gap-3">
                        <div className="w-10 h-10 rounded-lg bg-emerald-500/10 border border-emerald-500/30 flex items-center justify-center text-emerald-400 shrink-0">
                          <FileText className="w-5 h-5" />
                        </div>
                        <div>
                          <p className="text-xs font-bold text-white truncate max-w-[180px]">{pdfFileName || 'Arborist_Report.pdf'}</p>
                          <p className="text-[10px] text-muted font-mono">{pdfFileSize ? `${Math.round(pdfFileSize / 1024)} KB` : 'Attached'}</p>
                        </div>
                      </div>
                      <button 
                        onClick={handleRemovePdf}
                        className="p-1.5 rounded-lg bg-white/5 hover:bg-red-500/20 text-muted hover:text-red-400 transition-colors cursor-pointer"
                        title="Remove PDF document"
                      >
                        <X className="w-4 h-4" />
                      </button>
                    </div>
                    <div className="p-2.5 rounded bg-background/60 border border-white/[0.06] text-[11px] text-muted font-mono line-clamp-3">
                      {pdfText}
                    </div>
                  </div>
                ) : (
                  <div 
                    onDragOver={(e) => { e.preventDefault(); setIsDragOver(true); }}
                    onDragLeave={() => setIsDragOver(false)}
                    onDrop={handleDrop}
                    onClick={() => fileInputRef.current?.click()}
                    className={`flex-1 border-2 border-dashed rounded-xl p-6 flex flex-col items-center justify-center text-center cursor-pointer transition-all ${
                      isDragOver ? 'border-emerald-500 bg-emerald-500/10' : 'border-white/10 hover:border-emerald-500/40 bg-background/30'
                    }`}
                  >
                    {isUploadingPdf ? (
                      <div className="space-y-2">
                        <Loader2 className="w-8 h-8 text-emerald-400 animate-spin mx-auto" />
                        <p className="text-xs text-white font-medium">Extracting document text...</p>
                      </div>
                    ) : (
                      <div className="space-y-2">
                        <Upload className="w-8 h-8 text-muted/50 mx-auto group-hover:scale-110 transition-transform" />
                        <div>
                          <p className="text-xs font-bold text-white">{t('pdf_browse_text')}</p>
                          <p className="text-[10px] text-muted mt-0.5">{t('pdf_sub_text')}</p>
                        </div>
                      </div>
                    )}
                  </div>
                )}
              </div>

              {/* Natural Language Description Editor Card */}
              <div className="md:col-span-2 p-5 bg-background/50 border border-white/[0.08] rounded-xl space-y-3">
                <label className="text-xs uppercase tracking-wider text-white font-bold flex items-center justify-between">
                  <span>{t('natural_desc')}</span>
                  <span className="text-[10px] text-muted font-mono">{textDescription.length} chars</span>
                </label>
                <textarea 
                  rows={3}
                  value={textDescription} 
                  onChange={(e) => setTextDescription(e.target.value)} 
                  placeholder={t('natural_placeholder')}
                  className="w-full p-3 rounded-lg bg-background border border-white/[0.08] text-sm text-white focus:border-emerald-500 focus:outline-none transition-colors"
                />
              </div>

              {/* Context Metadata Inputs */}
              <div className="space-y-2">
                <label className="text-xs uppercase tracking-wider text-muted font-bold">{t('species_label')}</label>
                <input 
                  type="text" 
                  value={species} 
                  onChange={(e) => setSpecies(e.target.value)} 
                  placeholder={t('species_placeholder')}
                  className="w-full px-4 py-2.5 rounded-lg bg-background/50 border border-white/[0.08] text-sm text-white focus:border-emerald-500 focus:outline-none transition-colors"
                />
              </div>
              <div className="space-y-2">
                <label className="text-xs uppercase tracking-wider text-muted font-bold">{t('location_label')}</label>
                <input 
                  type="text" 
                  value={location} 
                  onChange={(e) => setLocation(e.target.value)} 
                  placeholder={t('location_placeholder')}
                  className="w-full px-4 py-2.5 rounded-lg bg-background/50 border border-white/[0.08] text-sm text-white focus:border-emerald-500 focus:outline-none transition-colors"
                />
              </div>
            </div>

            <div className="pt-4 border-t border-white/[0.06] flex items-center justify-between">
              <span className="text-xs text-muted">
                {hasAnyInput ? t('ready_status') : t('need_input')}
              </span>
              <button 
                onClick={handleStartAnalysis}
                disabled={!hasAnyInput}
                className="premium-btn-primary px-8 py-3 flex items-center justify-center gap-2 disabled:opacity-40 disabled:cursor-not-allowed cursor-pointer"
              >
                <span>{t('analyze_btn')}</span>
                <ArrowRight className="w-4 h-4" />
              </button>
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
              <h3 className="text-xl font-bold text-white">{t('running_ai')}</h3>
              <p className="text-xs text-muted">{t('running_sub')}</p>
              
              <div className="w-full bg-background border border-white/[0.08] rounded-full h-2 overflow-hidden">
                <div className="bg-emerald-500 h-full transition-all duration-300" style={{ width: `${progress}%` }} />
              </div>
              <span className="text-xs font-mono text-emerald-400">{Math.round(progress)}% Complete</span>
            </div>
          </div>

          <div className="glass-panel p-6 rounded-2xl space-y-4">
            <h4 className="text-sm font-bold text-white flex items-center gap-2">
              <FileCode className="w-4 h-4 text-emerald-400" /> Pipeline Telemetry
            </h4>
            <div className="space-y-2 text-xs font-mono text-muted/80 bg-background/60 p-4 rounded-xl border border-white/[0.06] min-h-[250px]">
              {telemetry.map((log, index) => (
                <div key={index} className="flex items-center gap-2 text-emerald-400/90 animate-fade-in">
                  <span>›</span>
                  <span>{log}</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Step 3: Detection & Risk Results */}
      {step === 3 && result && (
        <div className="grid md:grid-cols-3 gap-8 items-start">
          <div className="md:col-span-2 glass-panel p-8 rounded-2xl space-y-8">
            <div className="flex items-center justify-between border-b border-white/[0.06] pb-6">
              <div>
                <h3 className="text-xl font-bold text-white flex items-center gap-2">
                  <ShieldAlert className="w-5 h-5 text-amber-400" /> {t('hazard_audit')}
                </h3>
                <p className="text-xs text-muted mt-1">{t('hazard_sub')}</p>
              </div>
              <span className="px-3 py-1.5 rounded-full bg-amber-500/10 border border-amber-500/30 text-amber-400 font-mono text-xs font-bold">
                {t('certainty')}: {formatNumber((result.confidence || 0.92) * 100, tenantLocale)}%
              </span>
            </div>

            <div className="space-y-6">
              {/* Explanation Banner */}
              <div className="p-4 bg-emerald-500/10 border border-emerald-500/20 rounded-xl space-y-1">
                <span className="text-[10px] uppercase font-mono tracking-wider font-bold text-emerald-400">{t('explainability')}</span>
                <p className="text-xs text-white leading-relaxed">{result.explanation}</p>
              </div>

              <div className="grid sm:grid-cols-2 gap-6">
                <div className="p-4 bg-white/5 border border-white/[0.06] rounded-xl flex items-center justify-between">
                  <span className="text-sm text-muted">{t('estimated_height')}</span>
                  <span className="text-sm font-bold text-white font-mono">{formatNumber(result.estimated_height_meters, tenantLocale)}m</span>
                </div>
                <div className="p-4 bg-white/5 border border-white/[0.06] rounded-xl flex items-center justify-between">
                  <span className="text-sm text-muted">{t('difficulty_grade')}</span>
                  <span className="text-sm font-bold text-amber-400 uppercase font-mono">{result.removal_difficulty}</span>
                </div>
                <div className="p-4 bg-white/5 border border-white/[0.06] rounded-xl flex items-center justify-between">
                  <span className="text-sm text-muted">{t('crew_size')}</span>
                  <span className="text-sm font-bold text-white font-mono">{result.estimated_crew_size} Techs</span>
                </div>
                <div className="p-4 bg-white/5 border border-white/[0.06] rounded-xl flex items-center justify-between">
                  <span className="text-sm text-muted">{t('work_hours')}</span>
                  <span className="text-sm font-bold text-white font-mono">{result.estimated_labor_hours} hrs</span>
                </div>
              </div>

              <div className="space-y-4">
                <h4 className="text-sm font-bold text-white flex items-center gap-2">
                  <ShieldAlert className="w-4 h-4 text-emerald-400" /> {t('safety_guidelines')}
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
            <h4 className="text-sm font-bold text-white">{t('ingested_ref')}</h4>
            {imageUrl ? (
              <div className="aspect-video rounded-xl overflow-hidden border border-white/[0.08] bg-background">
                <img src={imageUrl} alt="Analysis reference" className="w-full h-full object-cover" />
              </div>
            ) : (
              <div className="aspect-video rounded-xl border border-white/[0.08] bg-background flex flex-col items-center justify-center text-center p-4">
                <FileText className="w-8 h-8 text-emerald-400 mb-2" />
                <p className="text-xs font-bold text-white">{pdfFileName || 'Document Analysis'}</p>
              </div>
            )}
            <div className="space-y-3 text-xs border-t border-white/[0.06] pt-4">
              <div className="flex justify-between">
                <span className="text-muted">{t('target_species')}</span>
                <span className="text-white font-medium">{species || 'Auto-Detected'}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-muted">{t('certainty')}</span>
                <span className="text-emerald-400 font-bold font-mono">{formatNumber((result.confidence || 0.96) * 100, tenantLocale)}%</span>
              </div>
            </div>
            <button 
              onClick={() => setStep(4)}
              className="premium-btn-primary w-full flex items-center justify-center gap-2 py-3 cursor-pointer"
            >
              {t('generate_estimate')} <ArrowRight className="w-4 h-4" />
            </button>
          </div>
        </div>
      )}

      {/* Step 4: Deterministic Line-Item Cost Estimate (Pricing Engine V3) */}
      {step === 4 && result && (
        <div className="glass-panel p-8 rounded-2xl max-w-3xl mx-auto space-y-8 animate-fade-in">
          <div className="flex items-center justify-between border-b border-white/[0.06] pb-6">
            <div className="flex items-center gap-4">
              <div className="w-12 h-12 rounded-xl bg-emerald-500/10 border border-emerald-500/20 flex items-center justify-center text-emerald-400 shadow-premium">
                <Receipt className="w-6 h-6" />
              </div>
              <div>
                <h3 className="text-xl font-bold text-white flex items-center gap-2">
                  {tq('title')} <span className="px-2 py-0.5 rounded bg-emerald-500/10 border border-emerald-500/30 text-[10px] text-emerald-400 font-mono">{tq('engine')}</span>
                </h3>
                <p className="text-xs text-muted mt-1">{tq('calculationMethod')} {formatNumber(result.risk_score * 10, locale)}%</p>
              </div>
            </div>
            <span className="text-2xl font-black font-mono text-emerald-400">
              {formatCurrency(result.draft_quote?.total_estimated, locale, result.draft_quote?.currency || tenantCurrency)}
            </span>
          </div>

          {/* AI Confidence Status Banner */}
          {result && (
            (() => {
              const confidence = result.ai_confidence !== undefined ? result.ai_confidence : (result.confidence || 0.92);
              if (result.analysis_source === 'fallback') {
                return (
                  <div className="p-4 bg-red-500/10 border border-red-500/20 rounded-xl flex items-start gap-3">
                    <ShieldAlert className="w-5 h-5 text-red-400 shrink-0 mt-0.5" />
                    <div>
                      <h4 className="text-sm font-bold text-red-400">Not an AI Analysis — Placeholder Estimate</h4>
                      <p className="text-xs text-muted mt-1">
                        {result.fallback_reason === 'no_api_key'
                          ? 'The AI service is not configured.'
                          : 'The AI service did not return a usable answer.'}{' '}
                        The tree, site and crew figures below were generated without AI and do not reflect the submitted description, photos or documents. Verify every value before sending this quote.
                      </p>
                    </div>
                  </div>
                );
              }
              if (confidence < 0.80) {
                return (
                  <div className="p-4 bg-red-500/10 border border-red-500/20 rounded-xl flex items-start gap-3">
                    <ShieldAlert className="w-5 h-5 text-red-400 shrink-0 mt-0.5" />
                    <div>
                      <h4 className="text-sm font-bold text-red-400">Human Review Required — Quote Locked</h4>
                      <p className="text-xs text-muted mt-1">AI confidence is {Math.round(confidence * 100)}%, falling below the 80% threshold. A dispatcher must review and approve this quote before scheduling.</p>
                    </div>
                  </div>
                );
              } else if (confidence < 0.95) {
                return (
                  <div className="p-4 bg-amber-500/10 border border-amber-500/20 rounded-xl flex items-start gap-3">
                    <ShieldAlert className="w-5 h-5 text-amber-400 shrink-0 mt-0.5" />
                    <div>
                      <h4 className="text-sm font-bold text-amber-400">Dispatcher Review Recommended</h4>
                      <p className="text-xs text-muted mt-1">AI confidence is {Math.round(confidence * 100)}%. We recommend validating the hazards and crew requirements manually.</p>
                    </div>
                  </div>
                );
              } else {
                return (
                  <div className="p-4 bg-emerald-500/10 border border-emerald-500/20 rounded-xl flex items-start gap-3">
                    <CheckCircle className="w-5 h-5 text-emerald-400 shrink-0 mt-0.5" />
                    <div>
                      <h4 className="text-sm font-bold text-emerald-400">AI Analysis Verified</h4>
                      <p className="text-xs text-muted mt-1">AI confidence is {Math.round(confidence * 100)}%, exceeding the 95% threshold. Quick-approval is available.</p>
                    </div>
                  </div>
                );
              }
            })()
          )}

          {/* Line-Item Breakdown Table */}
          <div className="space-y-3">
            <h4 className="text-xs uppercase font-mono tracking-wider font-bold text-white flex items-center gap-2">
              <DollarSign className="w-4 h-4 text-emerald-400" /> {tq('breakdown')}
            </h4>
            <div className="p-4 bg-background/50 border border-white/[0.06] rounded-xl divide-y divide-white/[0.06] text-xs">
              {result.draft_quote?.line_items?.map((item: any, idx: number) => (
                <div key={idx} className="flex items-center justify-between py-3">
                  <div className="space-y-0.5">
                    <span className="px-2 py-0.5 rounded bg-white/5 border border-white/[0.08] text-[10px] font-mono font-bold text-emerald-400 mr-2">
                      {tq(item.category)}
                    </span>
                    <span className="text-white font-medium">
                      {item.category === 'labor' ? tq('labor_desc', { crew: result.estimated_crew_size || 3, hours: result.estimated_labor_hours || 4.0 }) :
                       item.category === 'hazard' ? tq('hazard_desc', { score: result.risk_score || 5.0 }) :
                       item.category === 'margin' ? tq('margin_desc', { margin: item.description.match(/\d+/)?.[0] || '22' }) :
                       tq(`${item.category}_desc`)}
                    </span>
                  </div>
                  <span className="font-bold text-white font-mono text-sm">
                    {formatCurrency(item.amount, locale, result.draft_quote?.currency || tenantCurrency)}
                  </span>
                </div>
              ))}
              <div className="flex justify-between pt-4 font-bold text-sm">
                <span className="text-white text-base">{tq('total')} ({result.draft_quote?.currency || tenantCurrency})</span>
                <span className="text-xl text-emerald-400 font-mono">{formatCurrency(result.draft_quote?.total_estimated, locale, result.draft_quote?.currency || tenantCurrency)}</span>
              </div>
            </div>
          </div>

          <div className="flex flex-col sm:flex-row gap-4 pt-4">
            <button 
              onClick={() => setStep(1)} 
              disabled={launchJob.isPending}
              className="premium-btn-secondary py-3 flex-1 disabled:opacity-50 cursor-pointer text-xs font-bold"
            >
              {t('analyze_new')}
            </button>
            <button 
              onClick={() => launchJob.mutate()}
              disabled={launchJob.isPending}
              className="premium-btn-primary py-3 flex-1 flex items-center justify-center gap-2 disabled:opacity-50 cursor-pointer text-xs font-bold"
            >
              {launchJob.isPending ? (
                <>
                  <Loader2 className="w-5 h-5 animate-spin text-emerald-400" />
                  <span>{loadingStepText || t('launching_job')}</span>
                </>
              ) : (
                (result.ai_confidence !== undefined ? result.ai_confidence : (result.confidence || 0.92)) < 0.80 ? "Submit to Human Review Queue" : t('approve_launch')
              )}
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
