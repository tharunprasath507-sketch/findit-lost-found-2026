import React, { useState, useEffect } from 'react';
import { Modal } from './Modal';
import { checkBackendHealth, fetchModelInfo } from '../../services/aiService';
import { 
  Sparkles, 
  Cpu, 
  Activity, 
  CheckCircle2, 
  AlertCircle, 
  Layers, 
  BarChart3, 
  RefreshCw,
  Zap,
  Target
} from 'lucide-react';

export const AIModelModal = ({ isOpen, onClose }) => {
  const [loading, setLoading] = useState(false);
  const [modelInfo, setModelInfo] = useState(null);
  const [healthStatus, setHealthStatus] = useState(null);

  const loadData = async () => {
    setLoading(true);
    const health = await checkBackendHealth();
    setHealthStatus(health);
    if (health.healthy) {
      const info = await fetchModelInfo();
      setModelInfo(info);
    }
    setLoading(false);
  };

  useEffect(() => {
    if (isOpen) {
      loadData();
    }
  }, [isOpen]);

  const categories = [
    { name: 'Wallets', key: 'wallets', accuracy: '100%', f1: '1.000', icon: '👛' },
    { name: 'Bottles', key: 'bottles', accuracy: '100%', f1: '0.857', icon: '🍶' },
    { name: 'Watches', key: 'watches', accuracy: '100%', f1: '0.750', icon: '⌚' },
    { name: 'Laptops', key: 'laptops', accuracy: '66.7%', f1: '0.800', icon: '💻' },
    { name: 'Bags', key: 'bags', accuracy: '66.7%', f1: '0.667', icon: '🎒' },
    { name: 'Books', key: 'books', accuracy: '66.7%', f1: '0.571', icon: '📚' },
    { name: 'Keys', key: 'keys', accuracy: '33.3%', f1: '0.500', icon: '🔑' },
    { name: 'Mobile Phones', key: 'mobile_phones', accuracy: '33.3%', f1: '0.400', icon: '📱' },
  ];

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title="FindIt AI - Computer Vision Intelligence"
      subtitle="MobileNetV2 Deep Learning & Visual Similarity Engine"
    >
      <div className="space-y-6 max-h-[75vh] overflow-y-auto pr-1">
        
        {/* Status Banner */}
        <div className={`p-4 rounded-2xl border flex items-center justify-between gap-4 ${
          healthStatus?.healthy 
            ? 'bg-emerald-50 border-emerald-200 text-emerald-900' 
            : 'bg-amber-50 border-amber-200 text-amber-900'
        }`}>
          <div className="flex items-center gap-3">
            <div className={`w-3 h-3 rounded-full animate-ping ${
              healthStatus?.healthy ? 'bg-emerald-500' : 'bg-amber-500'
            }`} />
            <div>
              <p className="text-xs font-black uppercase tracking-wider">
                {healthStatus?.healthy ? 'FastAPI Vision Backend: Connected' : 'FastAPI Backend: Offline (Standby)'}
              </p>
              <p className="text-xs opacity-80">
                {healthStatus?.healthy 
                  ? `Device: ${healthStatus.data?.device || 'cpu'} • 8 Classes Active` 
                  : 'Start backend service at http://localhost:8000 to enable real-time inference'}
              </p>
            </div>
          </div>
          <button
            onClick={loadData}
            disabled={loading}
            className="p-2 rounded-xl bg-white/80 hover:bg-white text-slate-700 shadow-xs transition-colors shrink-0"
            title="Refresh Status"
          >
            <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
          </button>
        </div>

        {/* Model Architecture & Specs */}
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
          <div className="p-3 bg-slate-50 border border-slate-200 rounded-2xl text-center">
            <span className="text-[10px] uppercase font-bold text-slate-500 block">Backbone</span>
            <span className="text-sm font-black text-slate-900">MobileNetV2</span>
          </div>
          <div className="p-3 bg-slate-50 border border-slate-200 rounded-2xl text-center">
            <span className="text-[10px] uppercase font-bold text-slate-500 block">Parameters</span>
            <span className="text-sm font-black text-slate-900">2,553,864</span>
          </div>
          <div className="p-3 bg-slate-50 border border-slate-200 rounded-2xl text-center">
            <span className="text-[10px] uppercase font-bold text-slate-500 block">Input Shape</span>
            <span className="text-sm font-black text-slate-900">224 × 224 RGB</span>
          </div>
          <div className="p-3 bg-slate-50 border border-slate-200 rounded-2xl text-center">
            <span className="text-[10px] uppercase font-bold text-slate-500 block">Embeddings</span>
            <span className="text-sm font-black text-brand-600">1,280-dim L2</span>
          </div>
        </div>

        {/* Verified Performance Metrics */}
        <div className="bg-gradient-to-br from-brand-900 via-indigo-900 to-slate-900 text-white rounded-3xl p-5 shadow-elevated">
          <div className="flex items-center justify-between mb-4">
            <div className="flex items-center gap-2">
              <Sparkles className="w-4 h-4 text-amber-400" />
              <h4 className="text-xs font-black uppercase tracking-wider text-slate-200">
                Verified Training & Test Performance
              </h4>
            </div>
            <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-white/10 text-emerald-300">
              Zero Synthetic Metrics
            </span>
          </div>

          <div className="grid grid-cols-3 gap-3 text-center">
            <div className="p-3 rounded-2xl bg-white/5 border border-white/10">
              <span className="text-[10px] font-bold text-slate-400 block uppercase">Train Accuracy</span>
              <span className="text-xl font-black text-white">99.11%</span>
              <span className="text-[10px] text-slate-400 block">15 Epochs</span>
            </div>
            <div className="p-3 rounded-2xl bg-white/5 border border-white/10">
              <span className="text-[10px] font-bold text-slate-400 block uppercase">Val Accuracy</span>
              <span className="text-xl font-black text-emerald-400">75.00%</span>
              <span className="text-[10px] text-slate-400 block">Stratified 15%</span>
            </div>
            <div className="p-3 rounded-2xl bg-white/5 border border-white/10">
              <span className="text-[10px] font-bold text-slate-400 block uppercase">Unseen Test Acc</span>
              <span className="text-xl font-black text-amber-300">70.83%</span>
              <span className="text-[10px] text-slate-400 block">17 / 24 Correct</span>
            </div>
          </div>

          <div className="grid grid-cols-2 gap-3 mt-3 pt-3 border-t border-white/10 text-xs">
            <div className="flex justify-between items-center px-1 text-slate-300">
              <span>Macro Precision / Recall:</span>
              <span className="font-bold text-white">75.21% / 70.83%</span>
            </div>
            <div className="flex justify-between items-center px-1 text-slate-300">
              <span>Macro F1-Score:</span>
              <span className="font-bold text-white">69.32%</span>
            </div>
          </div>
        </div>

        {/* Per-Category Test Recall & Support */}
        <div className="space-y-3">
          <div className="flex items-center justify-between">
            <h4 className="text-xs font-black uppercase tracking-wider text-slate-700 flex items-center gap-1.5">
              <Layers className="w-3.5 h-3.5 text-brand-600" />
              Category Classification Breakdown (Unseen Test Data)
            </h4>
            <span className="text-[10px] text-slate-500 font-semibold">3 samples / class</span>
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
            {categories.map((cat) => (
              <div 
                key={cat.key}
                className="p-2.5 rounded-xl border border-slate-200 bg-white hover:border-brand-400 transition-colors flex items-center gap-2"
              >
                <span className="text-lg">{cat.icon}</span>
                <div className="min-w-0 flex-1">
                  <div className="flex justify-between items-center text-[11px] font-bold text-slate-800">
                    <span className="truncate">{cat.name}</span>
                    <span className="text-brand-600 font-black shrink-0">{cat.accuracy}</span>
                  </div>
                  <div className="text-[10px] text-slate-500">F1: {cat.f1}</div>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Visual Similarity Protocol */}
        <div className="p-4 rounded-2xl bg-slate-50 border border-slate-200 space-y-2 text-xs">
          <h5 className="font-black text-slate-900 uppercase tracking-wider flex items-center gap-1.5">
            <Zap className="w-3.5 h-3.5 text-amber-500" />
            Visual Similarity Matching (Cosine Distance)
          </h5>
          <p className="text-slate-600 leading-relaxed">
            Images uploaded to FindIt are transformed into 1,280-dimensional feature representations. When comparing a lost item with found items, the system computes the normalized dot product of their vectors:
          </p>
          <div className="p-2 rounded-lg bg-slate-100 font-mono text-[11px] text-slate-800 text-center font-bold">
            similarity = (u · v) / (||u|| × ||v||) &nbsp;|&nbsp; match% = ((sim + 1) / 2) × 100
          </div>
        </div>

      </div>
    </Modal>
  );
};
