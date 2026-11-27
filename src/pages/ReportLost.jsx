import React, { useState } from 'react';
import { useApp } from '../context/AppContext';
import { CATEGORIES, LOCATIONS } from '../data/mockData';
import { predictImageCategory, extractImageEmbedding } from '../services/aiService';
import { 
  PlusCircle, 
  MapPin, 
  Calendar, 
  Clock, 
  Upload, 
  Award, 
  ArrowRight, 
  Sparkles,
  Building2,
  GraduationCap,
  CheckCircle2,
  Zap,
  RotateCcw
} from 'lucide-react';

const SAMPLE_LOST_IMAGES = [
  'https://images.unsplash.com/photo-1611162617213-7d7a39e9b1d7?auto=format&fit=crop&w=800&q=80', // Calculator
  'https://images.unsplash.com/photo-1578328819058-b69f3a3b0f6b?auto=format&fit=crop&w=800&q=80', // ID Card
  'https://images.unsplash.com/photo-1590658268037-6bf12165a8df?auto=format&fit=crop&w=800&q=80', // Earbuds
  'https://images.unsplash.com/photo-1544716278-ca5e3f4abd8c?auto=format&fit=crop&w=800&q=80', // Lab Record
  'https://images.unsplash.com/photo-1588872657578-7efd1f1555ed?auto=format&fit=crop&w=800&q=80'  // Laptop
];

export const ReportLost = () => {
  const { addItem, navigate, showToast } = useApp();

  const [formData, setFormData] = useState({
    title: '',
    category: 'calculators',
    brand: '',
    color: '',
    date: new Date().toISOString().split('T')[0],
    time: '13:00',
    location: LOCATIONS[0],
    customLocation: '',
    description: '',
    serialMasked: '',
    reward: 100,
    urgency: 'high',
    image: SAMPLE_LOST_IMAGES[0],
    embedding: null
  });

  const [activeStep, setActiveStep] = useState(1);
  const [aiAnalyzing, setAiAnalyzing] = useState(false);
  const [aiPrediction, setAiPrediction] = useState(null);

  const handleChange = (e) => {
    const { name, value } = e.target;
    setFormData(prev => ({ ...prev, [name]: value }));
  };

  const handleImageSelect = (url) => {
    setFormData(prev => ({ ...prev, image: url, embedding: null }));
    setAiPrediction(null);
  };

  const handleCustomImageUpload = async (e) => {
    const file = e.target.files?.[0];
    if (file) {
      const reader = new FileReader();
      reader.onloadend = () => {
        setFormData(prev => ({ ...prev, image: reader.result }));
      };
      reader.readAsDataURL(file);

      // Run live AI classification & feature vector extraction
      setAiAnalyzing(true);
      try {
        const [predRes, embRes] = await Promise.all([
          predictImageCategory(file),
          extractImageEmbedding(file)
        ]);

        if (predRes.success) {
          setAiPrediction(predRes);
          setFormData(prev => ({
            ...prev,
            category: predRes.predicted_category,
            title: prev.title.trim() ? prev.title : predRes.display_name,
            embedding: embRes.success ? embRes.embedding : null
          }));
          showToast(`MobileNetV2 identified: ${predRes.display_name} (${predRes.confidence_percent}%)`, 'success');
        } else {
          showToast('Photo uploaded (AI model service standby)', 'info');
        }
      } catch (err) {
        console.warn('AI inference warning:', err);
      } finally {
        setAiAnalyzing(false);
      }
    }
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!formData.title.trim() || !formData.description.trim()) {
      showToast('Please fill out the item title and description', 'error');
      return;
    }

    const submission = {
      type: 'lost',
      title: formData.title,
      category: formData.category,
      brand: formData.brand || 'N/A',
      color: formData.color || 'Unspecified',
      date: formData.date,
      time: formData.time,
      location: formData.customLocation ? formData.customLocation : formData.location,
      description: formData.description,
      serialMasked: formData.serialMasked,
      reward: Number(formData.reward) || 0,
      urgency: formData.urgency,
      image: formData.image,
      embedding: formData.embedding
    };

    const createdItem = addItem(submission);
    navigate('item-details', { itemId: createdItem.id });
  };

  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-6 py-10 space-y-8">
      
      {/* Header */}
      <div className="text-center max-w-2xl mx-auto space-y-3">
        <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-amber-50 border border-amber-200 text-amber-800 text-xs font-black">
          <PlusCircle className="w-4 h-4 text-amber-600" />
          RIT Campus Loss Declaration Form
        </div>
        <h1 className="text-3xl sm:text-4xl font-black text-slate-900 tracking-tight">
          Report a Lost Belonging
        </h1>
        <p className="text-xs sm:text-sm text-slate-500">
          Cross-referenced immediately across RIT Security Desk logs, Central Library, and hostel managers with MobileNetV2 AI Matching.
        </p>
      </div>

      {/* Progress Steps */}
      <div className="flex items-center justify-between max-w-xl mx-auto px-4">
        {[
          { step: 1, label: 'Item Identification' },
          { step: 2, label: 'Campus Zone & Time' },
          { step: 3, label: 'Photo & AI Match' }
        ].map((s) => (
          <div key={s.step} className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => setActiveStep(s.step)}
              className={`w-8 h-8 rounded-full text-xs font-black flex items-center justify-center transition-all ${
                activeStep === s.step
                  ? 'bg-brand-600 text-white ring-4 ring-brand-100'
                  : activeStep > s.step
                  ? 'bg-emerald-600 text-white'
                  : 'bg-slate-200 text-slate-600'
              }`}
            >
              {activeStep > s.step ? '✓' : s.step}
            </button>
            <span className={`text-xs font-bold hidden sm:inline ${
              activeStep === s.step ? 'text-brand-700' : 'text-slate-400'
            }`}>
              {s.label}
            </span>
          </div>
        ))}
      </div>

      {/* Form Container */}
      <form onSubmit={handleSubmit} className="bg-white rounded-3xl border border-slate-200/90 shadow-elevated p-6 sm:p-10">
        
        {/* STEP 1: Basic Information */}
        {activeStep === 1 && (
          <div className="space-y-5 animate-fade-in">
            <div className="border-b border-slate-100 pb-3">
              <h3 className="text-base font-black text-slate-900">Step 1: Item Identification</h3>
              <p className="text-xs text-slate-500">Specify the primary attributes of what you misplaced on campus.</p>
            </div>

            <div>
              <label className="block text-xs font-bold text-slate-700 mb-1.5">
                Item Title <span className="text-rose-500">*</span>
              </label>
              <input
                type="text"
                required
                name="title"
                placeholder="e.g. Casio Scientific Calculator fx-991CW with initials TP"
                value={formData.title}
                onChange={handleChange}
                className="w-full px-3.5 py-2.5 text-xs bg-slate-50 border border-slate-200 rounded-xl focus:bg-white focus:border-brand-500 outline-none transition-colors"
              />
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-bold text-slate-700 mb-1.5">Category</label>
                <select
                  name="category"
                  value={formData.category}
                  onChange={handleChange}
                  className="w-full px-3.5 py-2.5 text-xs bg-slate-50 border border-slate-200 rounded-xl focus:bg-white focus:border-brand-500 outline-none font-semibold text-slate-700"
                >
                  {CATEGORIES.filter(c => c.id !== 'all').map(cat => (
                    <option key={cat.id} value={cat.id}>{cat.name}</option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block text-xs font-bold text-slate-700 mb-1.5">Brand / Make</label>
                <input
                  type="text"
                  name="brand"
                  placeholder="e.g. Casio, Dell, boAt, Royal Enfield"
                  value={formData.brand}
                  onChange={handleChange}
                  className="w-full px-3.5 py-2.5 text-xs bg-slate-50 border border-slate-200 rounded-xl focus:bg-white focus:border-brand-500 outline-none"
                />
              </div>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-bold text-slate-700 mb-1.5">Primary Color(s)</label>
                <input
                  type="text"
                  name="color"
                  placeholder="e.g. Black / Maroon"
                  value={formData.color}
                  onChange={handleChange}
                  className="w-full px-3.5 py-2.5 text-xs bg-slate-50 border border-slate-200 rounded-xl focus:bg-white focus:border-brand-500 outline-none"
                />
              </div>

              <div>
                <label className="block text-xs font-bold text-slate-700 mb-1.5">
                  Masked Serial / Roll Number on Item
                </label>
                <input
                  type="text"
                  name="serialMasked"
                  placeholder="e.g. 22CS104 or 991CW-****"
                  value={formData.serialMasked}
                  onChange={handleChange}
                  className="w-full px-3.5 py-2.5 text-xs bg-slate-50 border border-slate-200 rounded-xl focus:bg-white focus:border-brand-500 outline-none"
                />
              </div>
            </div>

            <div className="pt-4 flex justify-end">
              <button
                type="button"
                onClick={() => {
                  if (!formData.title) {
                    showToast('Please enter an item title', 'error');
                    return;
                  }
                  setActiveStep(2);
                }}
                className="px-6 py-2.5 rounded-xl text-xs font-black bg-brand-600 hover:bg-brand-700 text-white shadow-md flex items-center gap-1.5"
              >
                Next: Campus Zone & Time <ArrowRight className="w-4 h-4" />
              </button>
            </div>
          </div>
        )}

        {/* STEP 2: Campus Zone & Loss Info */}
        {activeStep === 2 && (
          <div className="space-y-5 animate-fade-in">
            <div className="border-b border-slate-100 pb-3">
              <h3 className="text-base font-black text-slate-900">Step 2: When & Where in RIT?</h3>
              <p className="text-xs text-slate-500">Pinpointing the classroom, lab, or bus bay slot speeds up finding it.</p>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-bold text-slate-700 mb-1.5">
                  Date Lost <span className="text-rose-500">*</span>
                </label>
                <input
                  type="date"
                  required
                  name="date"
                  value={formData.date}
                  onChange={handleChange}
                  className="w-full px-3.5 py-2.5 text-xs bg-slate-50 border border-slate-200 rounded-xl focus:bg-white focus:border-brand-500 outline-none font-semibold text-slate-700"
                />
              </div>

              <div>
                <label className="block text-xs font-bold text-slate-700 mb-1.5">Class Period / Time</label>
                <input
                  type="time"
                  name="time"
                  value={formData.time}
                  onChange={handleChange}
                  className="w-full px-3.5 py-2.5 text-xs bg-slate-50 border border-slate-200 rounded-xl focus:bg-white focus:border-brand-500 outline-none font-semibold text-slate-700"
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-bold text-slate-700 mb-1.5">RIT Campus Zone / Building</label>
              <select
                name="location"
                value={formData.location}
                onChange={handleChange}
                className="w-full px-3.5 py-2.5 text-xs bg-slate-50 border border-slate-200 rounded-xl focus:bg-white focus:border-brand-500 outline-none font-semibold text-slate-700"
              >
                {LOCATIONS.map((loc, idx) => (
                  <option key={idx} value={loc}>{loc}</option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs font-bold text-slate-700 mb-1.5">Specific Room / Desk / Floor</label>
              <input
                type="text"
                name="customLocation"
                placeholder="e.g. 2nd Floor Exam Hall 204, Desk Row 4 right side"
                value={formData.customLocation}
                onChange={handleChange}
                className="w-full px-3.5 py-2.5 text-xs bg-slate-50 border border-slate-200 rounded-xl focus:bg-white focus:border-brand-500 outline-none"
              />
            </div>

            <div>
              <label className="block text-xs font-bold text-slate-700 mb-1.5">
                Detailed Description & Distinguishing Marks <span className="text-rose-500">*</span>
              </label>
              <textarea
                required
                rows={4}
                name="description"
                placeholder="Include scratches, stickers, roll numbers written on top, battery conditions..."
                value={formData.description}
                onChange={handleChange}
                className="w-full p-3.5 text-xs bg-slate-50 border border-slate-200 rounded-xl focus:bg-white focus:border-brand-500 outline-none"
              />
            </div>

            <div className="pt-4 flex justify-between">
              <button
                type="button"
                onClick={() => setActiveStep(1)}
                className="px-4 py-2.5 rounded-xl text-xs font-bold text-slate-600 hover:bg-slate-100"
              >
                Back
              </button>
              <button
                type="button"
                onClick={() => {
                  if (!formData.description) {
                    showToast('Please provide a description', 'error');
                    return;
                  }
                  setActiveStep(3);
                }}
                className="px-6 py-2.5 rounded-xl text-xs font-black bg-brand-600 hover:bg-brand-700 text-white shadow-md flex items-center gap-1.5"
              >
                Next: Photo & Reward <ArrowRight className="w-4 h-4" />
              </button>
            </div>
          </div>
        )}

        {/* STEP 3: Photos, Reward & AI Auto-Classification */}
        {activeStep === 3 && (
          <div className="space-y-6 animate-fade-in">
            <div className="border-b border-slate-100 pb-3">
              <h3 className="text-base font-black text-slate-900">Step 3: Item Photo & AI Auto-Classification</h3>
              <p className="text-xs text-slate-500">Pick a catalog sample or upload a photo to auto-detect category via MobileNetV2.</p>
            </div>

            <div>
              <label className="block text-xs font-bold text-slate-700 mb-2">Item Photo</label>
              <div className="flex flex-col sm:flex-row gap-5 items-center">
                <div className="w-40 h-40 rounded-2xl overflow-hidden border-2 border-dashed border-slate-300 relative bg-slate-100 shrink-0">
                  <img src={formData.image} alt="Preview" className="w-full h-full object-cover" />
                </div>

                <div className="space-y-3 flex-1">
                  <div>
                    <label className="inline-flex items-center gap-2 px-4 py-2 bg-brand-50 hover:bg-brand-100 text-brand-700 border border-brand-200 rounded-xl text-xs font-bold cursor-pointer transition-colors shadow-xs">
                      <Upload className="w-4 h-4 text-brand-600" /> Upload Custom Photo for AI Detection
                      <input
                        type="file"
                        accept="image/*"
                        onChange={handleCustomImageUpload}
                        className="hidden"
                      />
                    </label>
                  </div>

                  <div>
                    <p className="text-[11px] font-bold text-slate-500 mb-1.5">Or choose a campus catalog image:</p>
                    <div className="flex gap-2 flex-wrap">
                      {SAMPLE_LOST_IMAGES.map((img, i) => (
                        <button
                          key={i}
                          type="button"
                          onClick={() => handleImageSelect(img)}
                          className={`w-11 h-11 rounded-lg overflow-hidden border-2 transition-all ${
                            formData.image === img ? 'border-brand-600 ring-2 ring-brand-200' : 'border-transparent'
                          }`}
                        >
                          <img src={img} alt="sample" className="w-full h-full object-cover" />
                        </button>
                      ))}
                    </div>
                  </div>
                </div>
              </div>
            </div>

            {/* AI Auto-Classification Feedback Widget */}
            {aiAnalyzing && (
              <div className="p-4 rounded-2xl bg-brand-50 border border-brand-200 flex items-center gap-3">
                <Sparkles className="w-5 h-5 text-brand-600 animate-spin shrink-0" />
                <div className="flex-1">
                  <p className="text-xs font-black text-brand-900">
                    MobileNetV2 Vision Model Analyzing Photo...
                  </p>
                  <p className="text-[11px] text-brand-700">
                    Extracting 1,280-dimensional feature vector and predicting category...
                  </p>
                </div>
              </div>
            )}

            {aiPrediction && !aiAnalyzing && (
              <div className="p-4 rounded-2xl bg-emerald-50 border border-emerald-200 space-y-3">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <CheckCircle2 className="w-4 h-4 text-emerald-600" />
                    <span className="text-xs font-black uppercase tracking-wider text-emerald-900">
                      AI Auto-Categorized: {aiPrediction.display_name}
                    </span>
                  </div>
                  <span className="px-2.5 py-0.5 rounded-full text-xs font-black bg-emerald-600 text-white shadow-xs">
                    {aiPrediction.confidence_percent}% Confidence
                  </span>
                </div>

                <p className="text-xs text-emerald-800">
                  {aiPrediction.description} Category automatically updated to <strong>{formData.category}</strong>.
                </p>

                {aiPrediction.top_predictions?.length > 1 && (
                  <div>
                    <span className="text-[10px] uppercase font-bold text-slate-500 block mb-1">
                      Alternative Predictions (click to switch):
                    </span>
                    <div className="flex gap-2 flex-wrap">
                      {aiPrediction.top_predictions.map((p) => (
                        <button
                          key={p.category}
                          type="button"
                          onClick={() => {
                            setFormData(prev => ({ ...prev, category: p.category }));
                            showToast(`Category updated to ${p.display_name}`, 'info');
                          }}
                          className={`px-2.5 py-1 rounded-lg text-xs font-bold transition-all ${
                            formData.category === p.category
                              ? 'bg-emerald-700 text-white shadow-xs'
                              : 'bg-white text-slate-700 border border-emerald-200 hover:bg-emerald-100'
                          }`}
                        >
                          {p.display_name} ({p.confidence_percent}%)
                        </button>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            )}

            {/* Urgency & Reward */}
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 pt-2">
              <div>
                <label className="block text-xs font-bold text-slate-700 mb-1.5">Urgency Level</label>
                <div className="grid grid-cols-3 gap-2">
                  {[
                    { id: 'normal', label: 'Normal' },
                    { id: 'high', label: 'High' },
                    { id: 'critical', label: 'Critical' }
                  ].map(lvl => (
                    <button
                      key={lvl.id}
                      type="button"
                      onClick={() => setFormData(p => ({ ...p, urgency: lvl.id }))}
                      className={`py-2 px-3 rounded-xl text-xs font-black capitalize transition-all ${
                        formData.urgency === lvl.id
                          ? 'bg-amber-500 text-white shadow-xs'
                          : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
                      }`}
                    >
                      {lvl.label}
                    </button>
                  ))}
                </div>
              </div>

              <div>
                <label className="block text-xs font-bold text-slate-700 mb-1.5">
                  Finder Reward (₹ INR)
                </label>
                <div className="relative">
                  <span className="absolute left-3 top-2.5 text-xs font-bold text-slate-400">₹</span>
                  <input
                    type="number"
                    min="0"
                    step="50"
                    name="reward"
                    value={formData.reward}
                    onChange={handleChange}
                    className="w-full pl-7 pr-3.5 py-2.5 text-xs bg-slate-50 border border-slate-200 rounded-xl focus:bg-white focus:border-brand-500 outline-none font-bold text-slate-800"
                  />
                </div>
              </div>
            </div>

            <div className="pt-4 flex justify-between">
              <button
                type="button"
                onClick={() => setActiveStep(2)}
                className="px-4 py-2.5 rounded-xl text-xs font-bold text-slate-600 hover:bg-slate-100"
              >
                Back
              </button>
              <button
                type="submit"
                className="px-8 py-3 rounded-xl text-xs font-black bg-gradient-to-r from-amber-500 to-amber-600 hover:from-amber-600 hover:to-amber-700 text-white shadow-lg flex items-center gap-2"
              >
                <PlusCircle className="w-4 h-4" /> Submit Lost Item Report
              </button>
            </div>
          </div>
        )}

      </form>

    </div>
  );
};
