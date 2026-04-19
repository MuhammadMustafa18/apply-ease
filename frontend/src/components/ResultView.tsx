import { Card } from "./ui/card"
import { Badge } from "./ui/badge"
import { CheckCircle2, Trophy, Target, FileText, ChevronDown, Mail, Phone, Briefcase, Plus, Sparkles } from "lucide-react"
import { motion, AnimatePresence } from "framer-motion"
import { cn } from "@/lib/utils"
import { useState } from "react"

const Section = ({ title, icon: Icon, children }: any) => (
  <div className="space-y-6">
    <div className="flex items-center gap-3 text-claude-terracotta border-b border-white/5 pb-2">
      <Icon className="w-4 h-4" />
      <h3 className="text-[10px] font-black uppercase tracking-[0.2em] font-sans">{title}</h3>
    </div>
    <div className="grid gap-4">
      {children}
    </div>
  </div>
)

interface ResultCriteria {
  name: string
  weight: number
  score: number
  reason: string
}

interface ResultAttempt {
  name: string
  score: number
  grade: string
  summary: string
  criteria?: ResultCriteria[]
}

interface ResultData {
  evaluation_score: number
  evaluation_grade: string
  evaluation_summary: string
  evaluation_criteria?: ResultCriteria[]
  evaluation_advice?: string
  attempts?: ResultAttempt[]
  winner_name?: string
  generated_cv?: any
}

interface ResultViewProps {
  data: ResultData | null
}

export function ResultView({ data }: ResultViewProps) {
  const [expandedAttempt, setExpandedAttempt] = useState<number | null>(null)

  if (!data) return null

  const scorePercentage = (data.evaluation_score / 5.0) * 100

  return (
    <motion.div
      initial={{ opacity: 0, scale: 0.95 }}
      animate={{ opacity: 1, scale: 1 }}
      transition={{ duration: 0.7, ease: "easeOut" }}
      className="w-full"
    >
      <Card className="bg-claude-darkSurface border border-white/5 p-10 rounded-claude-2xl shadow-[0_0_0_1px_rgba(255,255,255,0.05),0_12px_48px_rgba(0,0,0,0.5)]">
        <div className="flex flex-col md:flex-row gap-12 items-center md:items-start">
          <div className="relative w-40 h-40 flex-shrink-0">
             <svg className="w-full h-full transform -rotate-90">
               <circle
                 cx="80"
                 cy="80"
                 r="74"
                 fill="transparent"
                 stroke="currentColor"
                 strokeWidth="12"
                 className="text-claude-nearBlack/50"
               />
               <motion.circle
                 cx="80"
                 cy="80"
                 r="74"
                 fill="transparent"
                 stroke="currentColor"
                 strokeWidth="12"
                 strokeDasharray={464.9}
                 initial={{ strokeDashoffset: 464.9 }}
                 animate={{ strokeDashoffset: 464.9 - (464.9 * scorePercentage) / 100 }}
                 transition={{ duration: 2, ease: "easeOut" }}
                 className="text-claude-terracotta"
               />
             </svg>
             <div className="absolute inset-0 flex flex-col items-center justify-center">
               <span className="text-4xl font-black tracking-tighter text-claude-warmSilver font-sans">{data.evaluation_score.toFixed(1)}</span>
               <span className="text-[10px] font-black opacity-30 uppercase tracking-[0.2em] leading-none font-sans mt-1">Score</span>
             </div>
          </div>

          <div className="flex-1 space-y-10 w-full">
            <div className="flex flex-col sm:flex-row justify-between items-start gap-4">
              <div className="space-y-2">
                <div className="flex items-center gap-3">
                  <h3 className="text-4xl font-medium tracking-tight text-claude-warmSilver font-serif">Assessment Result</h3>
                  {data.winner_name && data.winner_name !== "Initial Resume" && (
                     <div className="px-3 py-1 rounded-full bg-emerald-500/10 border border-emerald-500/20 text-[10px] font-black uppercase text-emerald-400 tracking-widest animate-pulse">
                        Best Fit Found
                     </div>
                  )}
                </div>
                <div className="flex flex-wrap items-center gap-2.5 text-claude-stoneGray text-xs font-sans">
                  <div className="flex items-center gap-1 bg-claude-nearBlack px-2 py-0.5 rounded border border-white/5">
                    <Target className="w-3 h-3 text-claude-terracotta/70" />
                    <span className="font-bold tracking-tight">AI ANALYZED</span>
                  </div>
                  {data.winner_name && (
                    <div className="flex items-center gap-1 bg-white/5 px-2 py-0.5 rounded border border-white/5">
                      <FileText className="w-3 h-3 opacity-40" />
                      <span className="font-bold tracking-tight uppercase text-[9px] opacity-60">{data.winner_name}</span>
                    </div>
                  )}
                  {data.evaluation_advice && (
                    <div className="flex items-center gap-1 bg-claude-terracotta/10 px-2 py-0.5 rounded border border-claude-terracotta/20 text-claude-terracotta">
                      <span className="font-bold tracking-tight uppercase text-[9px]">Strategy: {data.evaluation_advice.split("→")[1] || data.evaluation_advice}</span>
                    </div>
                  )}
                </div>
              </div>
              <Badge className="bg-claude-terracotta text-white text-[12px] font-black px-5 py-2 rounded-claude-lg shadow-xl uppercase tracking-widest border-none">
                Grade {data.evaluation_grade}
              </Badge>
            </div>

            {/* Main Takeaway Panel */}
            <div className="p-8 rounded-claude-xl bg-claude-nearBlack/80 border border-white/5 relative group overflow-hidden shadow-inner">
              <div className="absolute -top-4 -right-4 opacity-[0.03] group-hover:opacity-[0.07] transition-opacity">
                <Trophy className="w-32 h-32" />
              </div>
              <div className="relative z-10">
                <h4 className="text-[11px] font-black uppercase tracking-[0.2em] text-claude-terracotta mb-5 font-sans flex items-center gap-2">
                  <div className="w-4 h-[1px] bg-claude-terracotta/30" /> Winner's Narrative
                </h4>
                <p className="text-[17px] leading-relaxed text-claude-warmSilver italic font-serif">
                  "{data.evaluation_summary}"
                </p>
              </div>
            </div>

            {/* Criteria Breakdown */}
            {data.evaluation_criteria && data.evaluation_criteria.length > 0 && (
              <div className="space-y-6 pt-2">
                <h4 className="text-[10px] font-black uppercase tracking-[0.2em] text-claude-stoneGray opacity-50 font-sans flex items-center gap-2">
                   Winning Performance Check
                </h4>
                <div className="grid grid-cols-1 gap-4">
                  {data.evaluation_criteria.map((c, i) => (
                    <div key={i} className="bg-white/[0.02] border border-white/5 p-5 rounded-claude-lg space-y-3 hover:bg-white/[0.04] transition-all">
                      <div className="flex justify-between items-start">
                        <div className="space-y-1">
                          <p className="text-xs font-bold text-claude-warmSilver uppercase tracking-tight">{c.name}</p>
                          <p className="text-[10px] text-claude-stoneGray leading-relaxed">{c.reason}</p>
                        </div>
                        <div className="text-right">
                          <p className="text-[14px] font-black text-claude-terracotta">{c.score.toFixed(1)}<span className="text-[9px] opacity-30">/5.0</span></p>
                          <p className="text-[8px] text-claude-stoneGray uppercase font-bold tracking-widest mt-0.5">Weight: {c.weight}%</p>
                        </div>
                      </div>
                      <div className="h-1 bg-claude-nearBlack rounded-full overflow-hidden">
                        <motion.div 
                          initial={{ width: 0 }}
                          animate={{ width: `${(c.score/5) * 100}%` }}
                          transition={{ duration: 1.5, delay: 0.5 + i*0.1 }}
                          className="h-full bg-claude-terracotta/40 rounded-full"
                        />
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}
            
            {/* Iterative Discovery Log */}
            {data.attempts && data.attempts.length > 1 && (
              <div className="pt-10 border-t border-white/5 space-y-6">
                <h4 className="text-[10px] font-black uppercase tracking-[0.2em] text-claude-terracotta font-sans flex items-center gap-2">
                  <div className="w-4 h-[1px] bg-claude-terracotta/30" /> Multi-Variant Discovery Log
                </h4>
                <div className="space-y-4">
                   {data.attempts.map((att, i) => (
                     <div key={i} className="flex flex-col gap-2">
                       <button
                         onClick={() => setExpandedAttempt(expandedAttempt === i ? null : i)}
                         className={cn(
                           "flex items-center justify-between p-4 rounded-claude-lg border transition-all text-left w-full",
                           att.name === data.winner_name 
                            ? "bg-emerald-500/5 border-emerald-500/20" 
                            : "bg-claude-nearBlack/40 border-white/5 opacity-80 hover:opacity-100 hover:bg-white/[0.02]"
                         )}
                       >
                          <div className="flex items-center gap-4">
                             <div className={cn(
                               "w-8 h-8 rounded-full flex items-center justify-center text-[10px] font-black border",
                               att.name === data.winner_name 
                                ? "bg-emerald-500 text-claude-nearBlack border-emerald-400" 
                                : "bg-white/5 text-claude-stoneGray border-white/10"
                             )}>
                               {att.score.toFixed(1)}
                             </div>
                             <div>
                                <p className="text-xs font-bold text-claude-warmSilver">{att.name}</p>
                                <p className="text-[9px] text-claude-stoneGray uppercase tracking-widest font-bold opacity-60 mt-0.5">Result: Grade {att.grade}</p>
                             </div>
                          </div>
                          <div className="flex items-center gap-3">
                            {att.name === data.winner_name && (
                               <CheckCircle2 className="w-4 h-4 text-emerald-500" />
                            )}
                            <ChevronDown className={cn("w-4 h-4 text-claude-stoneGray/40 transition-transform", expandedAttempt === i && "rotate-180")} />
                          </div>
                       </button>

                       <AnimatePresence>
                         {expandedAttempt === i && (
                           <motion.div
                             initial={{ height: 0, opacity: 0 }}
                             animate={{ height: "auto", opacity: 1 }}
                             exit={{ height: 0, opacity: 0 }}
                             className="overflow-hidden"
                           >
                             <div className="p-5 mx-2 bg-claude-nearBlack/60 border border-white/5 rounded-claude-lg mt-1 space-y-5 shadow-inner">
                                <p className="text-[13px] text-claude-warmSilver italic opacity-80 leading-relaxed font-serif">"{att.summary}"</p>
                                
                                {att.criteria && att.criteria.length > 0 && (
                                  <div className="grid gap-3 pt-3 border-t border-white/5">
                                     {att.criteria.map((c, idx) => (
                                       <div key={idx} className="flex justify-between items-center text-xs">
                                          <div className="flex-1">
                                            <span className="font-bold text-claude-warmSilver">{c.name}</span>
                                            <span className="block text-[9px] text-claude-stoneGray opacity-70 mt-0.5">{c.reason}</span>
                                          </div>
                                          <div className="text-right ml-4">
                                            <span className={cn("font-black text-sm", c.score >= 4 ? "text-emerald-500" : c.score >= 2.5 ? "text-yellow-500" : "text-claude-terracotta")}>{c.score.toFixed(1)}</span>
                                            <span className="text-[9px] opacity-30">/5</span>
                                          </div>
                                       </div>
                                     ))}
                                  </div>
                                )}
                             </div>
                           </motion.div>
                         )}
                       </AnimatePresence>
                     </div>
                   ))}
                </div>
              </div>
            )}

            {data.generated_cv && (
              <div className="pt-10 border-t border-white/5 space-y-6 mt-12 bg-claude-nearBlack/40 p-10 rounded-claude-2xl border shadow-2xl">
                 <div className="flex items-center gap-3 border-b border-white/5 pb-6 mb-8">
                    <div className="w-8 h-8 rounded-full bg-emerald-500 flex items-center justify-center animate-pulse">
                      <Sparkles className="w-4 h-4 text-claude-nearBlack" />
                    </div>
                    <div>
                       <h3 className="text-2xl font-serif text-emerald-400">AI Synthesized Resume</h3>
                       <p className="text-[10px] font-black uppercase tracking-widest text-claude-stoneGray opacity-50">Generated specially for this role</p>
                    </div>
                 </div>

                 <div className="space-y-12">
                    <div className="flex flex-col md:flex-row justify-between items-start gap-8">
                      <div className="space-y-4">
                        <h2 className="text-5xl font-medium tracking-tight text-claude-warmSilver font-serif">
                          {data.generated_cv.basics?.name || "Candidate Name"}
                        </h2>
                        <div className="flex flex-wrap items-center gap-6">
                          {data.generated_cv.basics?.email && (
                            <div className="flex items-center gap-2 text-claude-stoneGray text-xs font-sans">
                              <Mail className="w-3.5 h-3.5 text-claude-terracotta/60" />
                              {data.generated_cv.basics.email}
                            </div>
                          )}
                          {data.generated_cv.basics?.phone && (
                            <div className="flex items-center gap-2 text-claude-stoneGray text-xs font-sans">
                              <Phone className="w-3.5 h-3.5 text-claude-terracotta/60" />
                              {data.generated_cv.basics.phone}
                            </div>
                          )}
                        </div>
                      </div>
                    </div>

                    <div className="grid grid-cols-1 md:grid-cols-2 gap-12 pt-8 border-t border-white/5">
                      <div className="space-y-12">
                        {data.generated_cv.experience?.length > 0 && (
                          <Section title="Experience" icon={Briefcase}>
                            {data.generated_cv.experience.map((exp: any, i: number) => (
                              <div key={i} className="bg-claude-nearBlack/40 p-5 rounded-claude-xl border border-white/5">
                                <p className="text-claude-warmSilver font-serif text-lg">{exp.title}</p>
                                <div className="flex justify-between items-center mt-1">
                                  <p className="text-claude-terracotta font-sans text-[10px] font-black uppercase tracking-widest">{exp.subtitle}</p>
                                  <p className="text-claude-stoneGray text-[10px] font-sans font-bold opacity-40">{exp.date}</p>
                                </div>
                                {exp.points?.length > 0 && (
                                  <ul className="mt-4 space-y-2">
                                    {exp.points.map((p: string, j: number) => (
                                      <li key={j} className="text-xs text-claude-stoneGray font-sans leading-relaxed list-disc list-inside marker:text-claude-terracotta/40">{p}</li>
                                    ))}
                                  </ul>
                                )}
                              </div>
                            ))}
                          </Section>
                        )}
                      </div>
                      <div className="space-y-12">
                        {data.generated_cv.projects?.length > 0 && (
                          <Section title="Projects" icon={Trophy}>
                            {data.generated_cv.projects.map((proj: any, i: number) => (
                              <div key={i} className="bg-claude-nearBlack/40 p-5 rounded-claude-xl border border-white/5">
                                <p className="text-claude-warmSilver font-serif text-lg">{proj.title}</p>
                                <div className="flex justify-between items-center mt-1">
                                  <p className="text-claude-terracotta font-sans text-[10px] font-black uppercase tracking-widest">{proj.tech}</p>
                                  <p className="text-claude-stoneGray text-[10px] font-sans font-bold opacity-40">{proj.date}</p>
                                </div>
                                {proj.points?.length > 0 && (
                                  <ul className="mt-4 space-y-2">
                                    {proj.points.map((p: string, j: number) => (
                                      <li key={j} className="text-xs text-claude-stoneGray font-sans leading-relaxed list-disc list-inside marker:text-claude-terracotta/40">{p}</li>
                                    ))}
                                  </ul>
                                )}
                              </div>
                            ))}
                          </Section>
                        )}
                        {data.generated_cv.skills?.length > 0 && (
                          <Section title="Skills" icon={Plus}>
                            <div className="flex flex-wrap gap-2">
                              {data.generated_cv.skills.map((skill: any, i: number) => (
                                <div key={i} className="px-3 py-1.5 rounded-claude-md bg-claude-nearBlack border border-white/5 flex flex-col items-center">
                                  <span className="text-[9px] font-black uppercase text-claude-terracotta tracking-tighter opacity-70 mb-0.5">{skill.category}</span>
                                  <span className="text-xs font-medium text-claude-warmSilver">
                                    {Array.isArray(skill.items) ? skill.items.join(", ") : skill.items}
                                  </span>
                                </div>
                              ))}
                            </div>
                          </Section>
                        )}
                      </div>
                    </div>
                 </div>
              </div>
            )}
            
            <div className="flex items-center gap-10 pt-2 border-t border-white/5 pt-8">
               <div className="flex items-center gap-3">
                  <div className="w-2.5 h-2.5 rounded-full bg-emerald-600 shadow-[0_0_8px_rgba(5,150,105,0.4)]" />
                  <span className="text-[12px] font-black uppercase tracking-widest text-claude-oliveGray font-sans">High Confidence</span>
               </div>
               <div className="flex items-center gap-3">
                  <div className="w-2.5 h-2.5 rounded-full bg-claude-terracotta shadow-[0_0_8px_rgba(201,100,66,0.4)]" />
                  <span className="text-[12px] font-black uppercase tracking-widest text-claude-oliveGray font-sans">Verified Skills</span>
               </div>
            </div>

            {data.suggested_resumes && data.suggested_resumes.length > 0 && (
              <div className="pt-8 border-t border-white/5 space-y-4">
                <h4 className="text-[10px] font-black uppercase tracking-[0.2em] text-claude-terracotta font-sans flex items-center gap-2">
                  <div className="w-4 h-[1px] bg-claude-terracotta/30" /> Recommended Alternates
                </h4>
                <div className="flex flex-wrap gap-3">
                  {data.suggested_resumes.map((res, i) => (
                    <div 
                      key={res.id} 
                      className="px-4 py-2 rounded-claude-lg bg-claude-nearBlack border border-white/5 flex items-center gap-2 group hover:border-claude-terracotta/40 transition-all cursor-default"
                    >
                      <FileText className="w-3 h-3 text-claude-stoneGray group-hover:text-claude-terracotta transition-colors" />
                      <span className="text-xs font-medium text-claude-warmSilver">{res.name}</span>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        </div>
      </Card>

    </motion.div>
  )
}

