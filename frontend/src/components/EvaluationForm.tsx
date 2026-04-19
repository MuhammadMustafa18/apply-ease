import React from "react"
import { Button } from "./ui/button"
import { Textarea } from "./ui/textarea"
import { FileText, Briefcase, Loader2, ArrowUp, AlertCircle, ExternalLink } from "lucide-react"
import { motion } from "framer-motion"
import { cn } from "../lib/utils"

interface EvaluationFormProps {
  onSubmit: (cv: string, jd: string) => void
  isLoading: boolean
  defaultResume?: any
  isFetchingDefault?: boolean
}

export function EvaluationForm({ onSubmit, isLoading, defaultResume, isFetchingDefault }: EvaluationFormProps) {
  const [jd, setJd] = React.useState("")

  const handleSubmit = (e?: React.FormEvent) => {
    e?.preventDefault()
    if (defaultResume && jd) {
      // Pass the raw content string from the default resume
      onSubmit(defaultResume.content, jd)
    }
  }

  // Helper to render the mini resume preview
  const ResumePreview = () => {
    if (isFetchingDefault) {
      return (
        <div className="flex-1 flex flex-col items-center justify-center space-y-4 opacity-20">
          <Loader2 className="w-8 h-8 animate-spin" />
          <p className="text-[10px] font-black uppercase tracking-widest">Accessing Secure Storage...</p>
        </div>
      )
    }

    if (!defaultResume) {
      return (
        <div className="flex-1 flex flex-col items-center justify-center space-y-6 text-center p-4">
          <div className="w-12 h-12 rounded-full bg-white/5 flex items-center justify-center">
            <AlertCircle className="w-6 h-6 text-claude-stoneGray" />
          </div>
          <div className="space-y-2">
            <p className="text-sm font-medium text-claude-warmSilver">No Default Resume Found</p>
            <p className="text-[10px] text-claude-stoneGray uppercase font-black tracking-widest leading-relaxed">
              Please visit the Resumes page to upload and select a Default resume for evaluation.
            </p>
          </div>
        </div>
      )
    }

    const data = typeof defaultResume.content === "string" ? JSON.parse(defaultResume.content) : defaultResume.content;

    return (
      <div className="flex-1 overflow-y-auto pr-2 space-y-6 scrollbar-hide">
        <div className="pb-4 border-b border-white/5">
          <p className="text-sm font-medium text-claude-warmSilver truncate">{defaultResume.name}</p>
          <p className="text-[9px] text-claude-terracotta font-black uppercase tracking-widest mt-1 opacity-60">Active Default Resume</p>
        </div>
        
        <div className="space-y-4 opacity-40">
           {data.basics?.name && (
             <div className="space-y-1">
               <p className="text-[9px] font-black uppercase tracking-tighter text-claude-stoneGray">Identity</p>
               <p className="text-xs text-claude-warmSilver">{data.basics.name}</p>
             </div>
           )}
           
           {data.experience?.length > 0 && (
             <div className="space-y-2">
               <p className="text-[9px] font-black uppercase tracking-tighter text-claude-stoneGray">Key Experience</p>
               {data.experience.slice(0, 2).map((exp: any, i: number) => (
                 <div key={i} className="space-y-1">
                   <p className="text-[10px] text-claude-warmSilver font-medium">{exp.title}</p>
                   <p className="text-[9px] text-claude-stoneGray line-clamp-1 italic">{exp.subtitle}</p>
                 </div>
               ))}
             </div>
           )}

           {data.skills?.length > 0 && (
              <div className="space-y-2">
                <p className="text-[9px] font-black uppercase tracking-tighter text-claude-stoneGray">Top Skills</p>
                <div className="flex flex-wrap gap-1.5">
                  {data.skills[0].items.slice(0, 5).map((s: string, j: number) => (
                    <span key={j} className="px-2 py-0.5 rounded bg-white/5 text-[8px] text-claude-stoneGray border border-white/5">{s}</span>
                  ))}
                </div>
              </div>
           )}
        </div>
      </div>
    )
  }

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.6, ease: "easeOut" }}
      className="w-full max-w-5xl mx-auto"
    >
      <div className="bg-claude-darkSurface border border-white/5 rounded-claude-2xl shadow-[0_0_0_1px_rgba(255,255,255,0.05),0_8px_32px_rgba(0,0,0,0.4)] p-1 overflow-hidden">
        <div className="flex flex-col md:flex-row gap-0.5 min-h-[400px] bg-white/[0.02]">
          {/* Active Resume Section */}
          <div className="flex-1 flex flex-col p-8 bg-claude-darkSurface/40 rounded-tl-claude-xl md:rounded-bl-claude-xl">
             <div className="flex items-center gap-2 mb-6 text-[10px] font-black uppercase tracking-[0.2em] text-claude-terracotta font-sans">
               <FileText className="w-4 h-4" /> Active Resume
             </div>
             <ResumePreview />
          </div>

          {/* JD Section */}
          <div className="flex-1 flex flex-col p-8 bg-claude-darkSurface/40 rounded-tr-claude-xl md:rounded-br-claude-xl md:border-l border-white/5">
             <div className="flex items-center gap-2 mb-6 text-[10px] font-black uppercase tracking-[0.2em] text-claude-terracotta font-sans">
               <Briefcase className="w-4 h-4" /> Job Description
             </div>
             <Textarea 
                placeholder="Describe the target role or paste the job posting details..." 
                className="flex-1 bg-transparent border-none resize-none focus-visible:ring-0 p-0 text-[14px] leading-relaxed placeholder:text-claude-stoneGray/30 scrollbar-hide text-claude-warmSilver font-sans"
                value={jd}
                onChange={(e) => setJd(e.target.value)}
             />
          </div>
        </div>
        
        {/* Toolbar */}
        <div className="flex items-center justify-between px-8 py-5 bg-claude-darkSurface/80 border-t border-white/5">

           <div className="text-[10px] text-claude-stoneGray font-sans italic opacity-50">
             Claude-powered evaluation using your default professional narrative.
           </div>
           
           <div className="flex items-center gap-3">
             <Button 
                onClick={() => handleSubmit()}
                size="icon" 
                className={cn(
                  "h-10 w-10 rounded-claude-lg transition-all duration-300 shadow-xl",
                  isLoading || !defaultResume || !jd 
                    ? "bg-claude-darkSurface text-claude-stoneGray opacity-30 cursor-not-allowed" 
                    : "bg-claude-terracotta text-claude-nearBlack hover:bg-claude-terracotta/90 hover:scale-105 active:scale-95"
                )}
                disabled={isLoading || !defaultResume || !jd}
             >
               {isLoading ? <Loader2 className="w-5 h-5 animate-spin" /> : <ArrowUp className="w-5 h-5 stroke-[2.5px]" />}
             </Button>
           </div>
        </div>
      </div>
    </motion.div>
  )
}
