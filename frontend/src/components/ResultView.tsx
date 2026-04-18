import { Card } from "./ui/card"
import { Badge } from "./ui/badge"
import { CheckCircle2 } from "lucide-react"
import { motion } from "framer-motion"

interface ResultData {
  evaluation_score: number
  evaluation_grade: string
  evaluation_summary: string
}

interface ResultViewProps {
  data: ResultData | null
}

export function ResultView({ data }: ResultViewProps) {
  if (!data) return null

  const scorePercentage = (data.evaluation_score / 5.0) * 100

  return (
    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.6 }}
      className="w-full"
    >
      <Card className="glass-card border-white/5 p-8 rounded-2xl">
        <div className="flex flex-col md:flex-row gap-8 items-start">
          <div className="relative w-32 h-32 flex-shrink-0">
             <svg className="w-full h-full transform -rotate-90">
               <circle
                 cx="64"
                 cy="64"
                 r="58"
                 fill="transparent"
                 stroke="currentColor"
                 strokeWidth="10"
                 className="text-white/5"
               />
               <motion.circle
                 cx="64"
                 cy="64"
                 r="58"
                 fill="transparent"
                 stroke="currentColor"
                 strokeWidth="10"
                 strokeDasharray={364.4}
                 initial={{ strokeDashoffset: 364.4 }}
                 animate={{ strokeDashoffset: 364.4 - (364.4 * scorePercentage) / 100 }}
                 transition={{ duration: 1.5, ease: "easeOut" }}
                 className="text-primary"
               />
             </svg>
             <div className="absolute inset-0 flex flex-col items-center justify-center">
               <span className="text-3xl font-black tracking-tighter">{data.evaluation_score.toFixed(1)}</span>
               <span className="text-[10px] font-bold opacity-40 uppercase tracking-widest leading-none">Score</span>
             </div>
          </div>

          <div className="flex-1 space-y-6">
            <div className="flex justify-between items-start">
              <div>
                <h3 className="text-2xl font-bold tracking-tight mb-1">Career Alignment</h3>
                <p className="text-sm text-muted-foreground/60 font-medium">Model Analysis: 3.1 Flash</p>
              </div>
              <Badge variant="secondary" className="bg-primary text-primary-foreground text-xs font-black px-3 py-1 rounded-lg">
                GRADE {data.evaluation_grade}
              </Badge>
            </div>

            <div className="p-5 rounded-xl bg-white/[0.03] border border-white/5 relative group">
              <div className="absolute top-4 right-4 opacity-10 group-hover:opacity-20 transition-opacity">
                <CheckCircle2 className="w-8 h-8" />
              </div>
              <h4 className="text-[10px] font-bold uppercase tracking-widest text-primary mb-3">Advisor Summary</h4>
              <p className="text-sm leading-relaxed text-muted-foreground font-medium">
                "{data.evaluation_summary}"
              </p>
            </div>
            
            <div className="flex items-center gap-6 pt-2">
               <div className="flex items-center gap-2">
                  <div className="w-2 h-2 rounded-full bg-emerald-500" />
                  <span className="text-[11px] font-bold opacity-60">High Confidence</span>
               </div>
               <div className="flex items-center gap-2">
                  <div className="w-2 h-2 rounded-full bg-primary" />
                  <span className="text-[11px] font-bold opacity-60">Verified Skills</span>
               </div>
            </div>
          </div>
        </div>
      </Card>
    </motion.div>
  )
}
