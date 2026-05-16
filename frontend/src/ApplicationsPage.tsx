import React, { useEffect, useState } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { 
  Briefcase, 
  ExternalLink, 
  FileText, 
  X, 
  ChevronRight, 
  CheckCircle2, 
  Clock, 
  Trash2,
  Copy,
  Check
} from "lucide-react";
import { cn } from "@/lib/utils";

interface Application {
  id: number;
  company: string;
  role: string;
  job_description: string;
  evaluation_score: number;
  evaluation_grade: string;
  evaluation_summary: string;
  evaluation_advice: string;
  evaluation_criteria: string; // JSON string
  tailored_resume: string;    // JSON string
  status: string;
  indeed_url: string;
  apply_url: string;
  updated_at: string;
}

const ApplicationsPage: React.FC = () => {
  const [apps, setApps] = useState<Application[]>([]);
  const [loading, setLoading] = useState(true);
  const [selectedApp, setSelectedApp] = useState<Application | null>(null);
  const [copied, setCopied] = useState(false);
  const [smartReading, setSmartReading] = useState(false);
  const [jobContent, setJobContent] = useState<string | null>(null);

  const fetchApps = async () => {
    try {
      const resp = await fetch('http://127.0.0.1:8000/applications');
      const data = await resp.json();
      setApps(data);
      // Update selected app if it was open
      if (selectedApp) {
        const updated = data.find((a: Application) => a.id === selectedApp.id);
        if (updated) setSelectedApp(updated);
      }
    } catch (err) {
      console.error("Failed to fetch applications", err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchApps();
  }, []);

  const smartReadJob = async (app: Application) => {
    const url = app.indeed_url || app.apply_url;
    if (!url) return;
    setSmartReading(true);
    setJobContent(null);
    try {
      const resp = await fetch('http://127.0.0.1:8000/indeed/agentic-read', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ job_url: url, auto_apply: false })
      });
      const data = await resp.json();
      if (data.success) {
        setJobContent(data.content || data.error);
      } else {
        setJobContent(`URL: ${url}\n\nError: ${data.error}\n\nAction needed: ${data.action_needed || 'none'}`);
      }
    } catch (err) {
      setJobContent(`Network error: ${err}`);
    } finally {
      setSmartReading(false);
    }
  };

  const autoApplyJob = async (app: Application) => {
    const url = app.indeed_url || app.apply_url;
    if (!url) return;
    setSmartReading(true);
    setJobContent(null);
    try {
      const resp = await fetch('http://127.0.0.1:8000/indeed/agentic-read', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ job_url: url, auto_apply: true })
      });
      const data = await resp.json();
      if (data.success) {
        setJobContent(data.content || data.error);
      } else {
        setJobContent(`URL: ${url}\n\nError: ${data.error}\n\nAction needed: ${data.action_needed || 'none'}`);
      }
    } catch (err) {
      setJobContent(`Network error: ${err}`);
    } finally {
      setSmartReading(false);
    }
  };

  const updateStatus = async (id: number, newStatus: string) => {
    try {
      await fetch(`http://127.0.0.1:8000/applications/${id}/status`, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ status: newStatus })
      });
      fetchApps();
    } catch (err) {
      console.error("Failed to update status", err);
    }
  };

  const copyTailoredResume = (resumeJson: string) => {
    try {
      const resume = JSON.parse(resumeJson);
      // Pretty print or format as needed. For now, just stringify.
      navigator.clipboard.writeText(JSON.stringify(resume, null, 2));
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch (e) {
      console.error("Failed to copy resume", e);
    }
  };

  const getGradeColor = (grade: string) => {
    if (!grade) return 'text-claude-stoneGray bg-white/5';
    if (grade.startsWith('A')) return 'text-green-400 bg-green-400/10 border-green-400/20';
    if (grade.startsWith('B')) return 'text-blue-400 bg-blue-400/10 border-blue-400/20';
    if (grade.startsWith('C')) return 'text-yellow-400 bg-yellow-400/10 border-yellow-400/20';
    return 'text-red-400 bg-red-400/10 border-red-400/20';
  };

  const columns = [
    { id: 'evaluated', label: 'Shortlisted', icon: <Clock className="w-3.5 h-3.5" /> },
    { id: 'applied', label: 'Applied', icon: <CheckCircle2 className="w-3.5 h-3.5" /> },
    { id: 'ignored', label: 'Archived', icon: <Trash2 className="w-3.5 h-3.5" /> }
  ];

  return (
    <div className="w-full h-full flex flex-col bg-claude-nearBlack text-claude-warmSilver relative overflow-hidden">
      {/* Kanban Header */}
      <div className="px-8 pt-8 pb-4 flex justify-between items-center shrink-0">
        <div>
          <h1 className="text-2xl font-serif font-medium text-white flex items-center gap-3">
            <Briefcase className="w-6 h-6 text-claude-terracotta" />
            Applications Tracker
          </h1>
          <p className="text-xs text-claude-stoneGray mt-1 font-sans">Manage your AI-shortlisted opportunities</p>
        </div>
        <Button 
          onClick={fetchApps} 
          variant="ghost" 
          size="sm" 
          className="text-[10px] font-black uppercase tracking-widest text-claude-oliveGray hover:text-white"
        >
          Refresh Board
        </Button>
      </div>

      {/* Board Layout */}
      <div className="flex-1 overflow-x-auto p-8 pt-4 custom-scrollbar">
        <div className="flex gap-6 min-w-max h-full">
          {columns.map(col => (
            <div key={col.id} className="w-80 flex flex-col shrink-0">
              <div className="flex items-center justify-between px-2 mb-4">
                <div className="flex items-center gap-2 text-claude-stoneGray">
                  {col.icon}
                  <h2 className="text-[11px] font-black uppercase tracking-[0.2em]">{col.label}</h2>
                  <span className="text-[10px] font-bold opacity-30">{apps.filter(a => a.status === col.id).length}</span>
                </div>
              </div>

              <div className="flex-1 space-y-3 overflow-y-auto custom-scrollbar pr-2">
                {apps.filter(a => a.status === col.id).map(app => (
                  <div 
                    key={app.id}
                    onClick={() => setSelectedApp(app)}
                    className="group bg-claude-darkSurface border border-white/5 rounded-xl p-4 hover:border-white/10 hover:shadow-xl transition-all cursor-pointer relative overflow-hidden"
                  >
                    <div className="flex justify-between items-start mb-2">
                       <h3 className="text-[13px] font-bold text-claude-warmSilver leading-tight group-hover:text-white transition-colors line-clamp-2">{app.role}</h3>
                       <div className={cn("px-1.5 py-0.5 rounded border text-[10px] font-black", getGradeColor(app.evaluation_grade))}>
                         {app.evaluation_grade}
                       </div>
                    </div>
                    <p className="text-[11px] text-claude-stoneGray">{app.company}</p>
                    <div className="mt-4 flex items-center justify-between">
                      <span className="text-[9px] text-claude-stoneGray/40 uppercase font-bold tracking-wider">
                        {new Date(app.updated_at).toLocaleDateString(undefined, { month: 'short', day: 'numeric' })}
                      </span>
                      <ChevronRight className="w-3.5 h-3.5 text-claude-stoneGray/20 group-hover:text-claude-terracotta group-hover:translate-x-0.5 transition-all" />
                    </div>
                  </div>
                ))}
                
                {apps.filter(a => a.status === col.id).length === 0 && (
                  <div className="h-24 border border-dashed border-white/5 rounded-xl flex items-center justify-center opacity-20">
                    <span className="text-[10px] uppercase font-black tracking-widest">Empty</span>
                  </div>
                )}
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Detail Side Panel (Notion Style) */}
      {selectedApp && (
        <>
          <div 
            className="fixed inset-0 bg-black/60 backdrop-blur-sm z-40 transition-opacity" 
            onClick={() => setSelectedApp(null)}
          />
          <div className="fixed right-0 top-0 h-screen w-full max-w-2xl bg-claude-darkSurface border-l border-white/10 z-50 shadow-2xl animate-in slide-in-from-right duration-300 flex flex-col">
            {/* Panel Header */}
            <div className="p-6 border-b border-white/5 flex items-center justify-between shrink-0">
               <div className="flex items-center gap-4">
                 <button onClick={() => setSelectedApp(null)} className="p-2 hover:bg-white/5 rounded-lg text-claude-stoneGray hover:text-white">
                   <X className="w-5 h-5" />
                 </button>
                 <div className="h-6 w-px bg-white/10 mx-2" />
                 <div className="flex gap-2">
                   {selectedApp.status !== 'applied' && (
                     <Button 
                       onClick={() => updateStatus(selectedApp.id, 'applied')}
                       className="h-8 bg-green-600 hover:bg-green-700 text-[10px] font-black uppercase tracking-widest text-white px-4 rounded-lg"
                     >
                       Mark Applied
                     </Button>
                   )}
                   {selectedApp.status !== 'ignored' && (
                     <Button 
                       onClick={() => updateStatus(selectedApp.id, 'ignored')}
                       variant="ghost"
                       className="h-8 text-claude-stoneGray hover:text-red-400 text-[10px] font-black uppercase tracking-widest px-4 rounded-lg"
                     >
                       Archive
                     </Button>
                   )}
                   {selectedApp.status === 'ignored' && (
                     <Button 
                       onClick={() => updateStatus(selectedApp.id, 'evaluated')}
                       variant="ghost"
                       className="h-8 text-claude-stoneGray hover:text-white text-[10px] font-black uppercase tracking-widest px-4 rounded-lg"
                     >
                       Restore
                     </Button>
                   )}
                 </div>
               </div>
               <div className="flex items-center gap-3">
                 {selectedApp.apply_url && (
                    <a
                      href={selectedApp.apply_url}
                      target="_blank"
                      rel="noreferrer"
                      className="flex items-center gap-2 px-4 py-2 bg-claude-terracotta hover:bg-claude-terracotta/80 text-white text-[10px] font-black uppercase tracking-widest rounded-lg transition-colors"
                    >
                      <ExternalLink className="w-3.5 h-3.5" />
                      Apply Now
                    </a>
                 )}
                 <Button
                   onClick={() => autoApplyJob(selectedApp)}
                   disabled={smartReading}
                   variant="ghost"
                   className="flex items-center gap-2 px-4 py-2 bg-green-600/20 hover:bg-green-600/30 text-green-400 text-[10px] font-black uppercase tracking-widest rounded-lg transition-colors disabled:opacity-50"
                 >
                   {smartReading ? (
                     <>
                       <div className="w-3 h-3 border-2 border-current border-t-transparent animate-spin rounded-full" />
                       Processing...
                     </>
                   ) : (
                     <>
                       <CheckCircle2 className="w-3.5 h-3.5" />
                       Auto Apply
                     </>
                   )}
                 </Button>
                 <Button
                   onClick={() => smartReadJob(selectedApp)}
                   disabled={smartReading}
                   variant="ghost"
                   className="flex items-center gap-2 px-4 py-2 bg-claude-oliveGray/20 hover:bg-claude-oliveGray/30 text-claude-warmSilver text-[10px] font-black uppercase tracking-widest rounded-lg transition-colors disabled:opacity-50"
                 >
                   {smartReading ? (
                     <>
                       <div className="w-3 h-3 border-2 border-current border-t-transparent animate-spin rounded-full" />
                       Reading...
                     </>
                   ) : (
                     <>
                       <ExternalLink className="w-3.5 h-3.5" />
                       Smart Read
                     </>
                   )}
                 </Button>
                 {selectedApp.indeed_url && (
                    <a href={selectedApp.indeed_url} target="_blank" rel="noreferrer" className="p-2 hover:bg-white/5 rounded-lg text-claude-stoneGray hover:text-white">
                      <ExternalLink className="w-4 h-4" />
                    </a>
                 )}
               </div>
            </div>

            {/* Panel Content */}
            <div className="flex-1 overflow-y-auto p-10 custom-scrollbar">
              <div className="max-w-xl mx-auto space-y-12 pb-20">
                {/* Title Section */}
                <section>
                  <div className={cn("inline-flex px-2 py-0.5 rounded border text-[11px] font-black mb-4", getGradeColor(selectedApp.evaluation_grade))}>
                    Grade {selectedApp.evaluation_grade}
                  </div>
                  <h1 className="text-4xl font-serif font-medium text-white mb-2 leading-tight">{selectedApp.role}</h1>
                  <p className="text-xl text-claude-stoneGray font-serif">{selectedApp.company}</p>
                </section>

                {/* Advice Section */}
                <section className="p-6 bg-claude-terracotta/5 border border-claude-terracotta/20 rounded-2xl">
                  <h3 className="text-[11px] font-black uppercase tracking-[0.2em] text-claude-terracotta mb-3">AI Advice</h3>
                  <p className="text-sm text-claude-warmSilver italic leading-relaxed">{selectedApp.evaluation_advice}</p>
                </section>

                {/* Summary Section */}
                <section>
                  <h3 className="text-[11px] font-black uppercase tracking-[0.2em] text-claude-stoneGray/40 mb-4">Evaluation Summary</h3>
                  <p className="text-[15px] leading-relaxed text-claude-stoneGray whitespace-pre-wrap">{selectedApp.evaluation_summary}</p>
                </section>

                {/* Tailored Resume Section */}
                {selectedApp.tailored_resume && (
                  <section className="space-y-4">
                    <div className="flex items-center justify-between">
                      <h3 className="text-[11px] font-black uppercase tracking-[0.2em] text-claude-stoneGray/40">Tailored Resume</h3>
                      <Button 
                        onClick={() => copyTailoredResume(selectedApp.tailored_resume)}
                        variant="ghost" 
                        size="sm" 
                        className="text-[10px] font-black uppercase tracking-widest text-claude-terracotta hover:bg-claude-terracotta/10"
                      >
                        {copied ? <Check className="w-3 h-3 mr-2" /> : <Copy className="w-3 h-3 mr-2" />}
                        {copied ? "Copied" : "Copy JSON"}
                      </Button>
                    </div>
                    <div className="p-6 bg-claude-nearBlack border border-white/5 rounded-2xl font-mono text-[12px] text-claude-stoneGray/80 whitespace-pre overflow-x-auto">
                      {JSON.stringify(JSON.parse(selectedApp.tailored_resume), null, 2)}
                    </div>
                  </section>
                )}

                {/* Original JD Section */}
                <section>
                  <h3 className="text-[11px] font-black uppercase tracking-[0.2em] text-claude-stoneGray/40 mb-4">Job Description</h3>
                  <div className="text-[14px] leading-relaxed text-claude-stoneGray/60 whitespace-pre-wrap font-sans">
                    {selectedApp.job_description}
                  </div>
                </section>

                {/* Smart Read Content (from browser agent) */}
                {jobContent && (
                  <section className="p-6 bg-blue-950/30 border border-blue-500/20 rounded-2xl">
                    <div className="flex items-center justify-between mb-4">
                      <h3 className="text-[11px] font-black uppercase tracking-[0.2em] text-blue-400">Smart Read (Browser Agent)</h3>
                      <button
                        onClick={() => setJobContent(null)}
                        className="text-claude-stoneGray hover:text-white text-[10px] font-bold uppercase tracking-widest"
                      >
                        Close
                      </button>
                    </div>
                    <div className="text-[13px] leading-relaxed text-claude-stoneGray/80 whitespace-pre-wrap font-sans max-h-96 overflow-y-auto custom-scrollbar">
                      {jobContent}
                    </div>
                  </section>
                )}
              </div>
            </div>
          </div>
        </>
      )}
    </div>
  );
};

export default ApplicationsPage;
