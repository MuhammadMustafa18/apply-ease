import React from "react"
import { Button } from "./ui/button"
import { Textarea } from "./ui/textarea"
import { FileText, Briefcase, Loader2, ArrowUp } from "lucide-react"
import { motion } from "framer-motion"
import { cn } from "../lib/utils"

interface EvaluationFormProps {
  onSubmit: (cv: string, jd: string) => void
  isLoading: boolean
}

export function EvaluationForm({ onSubmit, isLoading }: EvaluationFormProps) {
  const [cv, setCv] = React.useState("")
  const [jd, setJd] = React.useState("")

  const handleSubmit = (e?: React.FormEvent) => {
    e?.preventDefault()
    if (cv && jd) {
      onSubmit(cv, jd)
    }
  }

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.6, ease: "easeOut" }}
      className="w-full max-w-5xl mx-auto"
    >
      <div className="bg-claude-darkSurface border border-white/5 rounded-claude-2xl shadow-[0_0_0_1px_rgba(255,255,255,0.05),0_8px_32px_rgba(0,0,0,0.4)] p-1 overflow-hidden">
        <div className="flex flex-col md:flex-row gap-0.5 min-h-[350px] bg-white/[0.02]">
          {/* CV Section */}
          <div className="flex-1 flex flex-col p-8 bg-claude-darkSurface/40 rounded-tl-claude-xl md:rounded-bl-claude-xl">
             <div className="flex items-center gap-2 mb-6 text-[10px] font-black uppercase tracking-[0.2em] text-claude-terracotta font-sans">
               <FileText className="w-4 h-4" /> CV Content
             </div>
             <Textarea 
                placeholder="Paste your curriculum vitae or resume text here..." 
                className="flex-1 bg-transparent border-none resize-none focus-visible:ring-0 p-0 text-[14px] leading-relaxed placeholder:text-claude-stoneGray/30 scrollbar-hide text-claude-warmSilver font-sans"
                value={cv}
                onChange={(e) => setCv(e.target.value)}
             />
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
             Claude-powered evaluation for your professional journey.
           </div>
           
           <div className="flex items-center gap-3">
             <Button 
                onClick={() => handleSubmit()}
                size="icon" 
                className={cn(
                  "h-10 w-10 rounded-claude-lg transition-all duration-300 shadow-xl",
                  isLoading || !cv || !jd 
                    ? "bg-claude-darkSurface text-claude-stoneGray opacity-30 cursor-not-allowed" 
                    : "bg-claude-terracotta text-claude-nearBlack hover:bg-claude-terracotta/90 hover:scale-105 active:scale-95"
                )}
                disabled={isLoading || !cv || !jd}
             >
               {isLoading ? <Loader2 className="w-5 h-5 animate-spin" /> : <ArrowUp className="w-5 h-5 stroke-[2.5px]" />}
             </Button>
           </div>
        </div>
      </div>
      
      {/* Suggestion Chips */}
      <div className="mt-8 flex flex-wrap justify-center gap-2.5">
        {["Senior Frontend Dev", "Python AI Lead", "Product Manager", "UX Researcher"].map(role => (
          <button 
            key={role}
            className="px-4 py-1.5 rounded-full bg-claude-nearBlack border border-white/5 text-[10px] font-bold text-claude-oliveGray hover:bg-claude-darkSurface hover:text-claude-warmSilver hover:border-claude-terracotta/30 transition-all font-sans"
          >
            {role}
          </button>
        ))}
      </div>
    </motion.div>
  )
}

