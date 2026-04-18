import React from "react"
import { Button } from "./ui/button"
import { Textarea } from "./ui/textarea"
import { FileText, Briefcase, Loader2, ArrowUp } from "lucide-react"
import { motion } from "framer-motion"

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
      initial={{ opacity: 0, scale: 0.98 }}
      animate={{ opacity: 1, scale: 1 }}
      transition={{ duration: 0.5 }}
      className="w-full max-w-6xl mx-auto"
    >
      <div className="stitch-input-container p-1 pt-5">
        <div className="flex gap-1 min-h-[300px] max-h-[500px]">
          {/* CV Section */}
          <div className="flex-1 flex flex-col px-5 border-r border-white/5">
             <div className="flex items-center gap-2 mb-3 text-[10px] font-bold uppercase tracking-widest text-muted-foreground/60">
               <FileText className="w-3.5 h-3.5" /> CV Content
             </div>
             <Textarea 
                placeholder="What desktop web experience shall we design?" 
                className="flex-1 bg-transparent border-none resize-none focus-visible:ring-0 p-0 text-sm leading-relaxed placeholder:text-muted-foreground/20 scrollbar-hide"
                value={cv}
                onChange={(e) => setCv(e.target.value)}
             />
          </div>

          {/* JD Section */}
          <div className="flex-1 flex flex-col px-5">
             <div className="flex items-center gap-2 mb-3 text-[10px] font-bold uppercase tracking-widest text-muted-foreground/60">
               <Briefcase className="w-3.5 h-3.5" /> Job Description
             </div>
             <Textarea 
                placeholder="Describe the target role or requirements..." 
                className="flex-1 bg-transparent border-none resize-none focus-visible:ring-0 p-0 text-sm leading-relaxed placeholder:text-muted-foreground/20 scrollbar-hide"
                value={jd}
                onChange={(e) => setJd(e.target.value)}
             />
          </div>
        </div>
        
        {/* Toolbar */}
        <div className="flex items-center justify-between p-2 mt-2 bg-white/[0.02] rounded-b-[14px] border-t border-white/5">
           <div className="flex items-center gap-1 px-2">
             {/* Icons removed for cleaner look */}
           </div>
           
           <div className="flex items-center gap-3">
             <Button 
                onClick={() => handleSubmit()}
                size="icon" 
                className="h-8 w-8 rounded-lg bg-foreground text-background hover:bg-white transition-all disabled:opacity-20 shadow-lg"
                disabled={isLoading || !cv || !jd}
             >
               {isLoading ? <Loader2 className="w-4 h-4 animate-spin" /> : <ArrowUp className="w-4 h-4 stroke-[3px]" />}
             </Button>
           </div>
        </div>
      </div>
      
      {/* Suggestion Chips */}
      <div className="mt-6 flex flex-wrap justify-center gap-2">
        {["Senior Frontend Dev", "Python AI Lead", "Product Manager", "UX Researcher"].map(role => (
          <button 
            key={role}
            className="px-4 py-1.5 rounded-full bg-white/5 border border-white/5 text-[11px] font-bold text-muted-foreground hover:bg-white/10 hover:text-foreground hover:border-white/20 transition-all"
          >
            {role}
          </button>
        ))}
      </div>
    </motion.div>
  )
}
