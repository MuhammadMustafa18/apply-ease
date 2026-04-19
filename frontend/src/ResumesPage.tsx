import React from "react"
import { Upload, FileText, Plus, Clipboard, Loader, AlertCircle, ExternalLink, Mail, Phone, Briefcase, GraduationCap, Code, Trophy } from "lucide-react"
import { Button } from "./components/ui/button"
import { cn } from "./lib/utils"

export function ResumesPage() {
  const [activeTab, setActiveTab] = React.useState<"upload" | "paste">("upload")
  const [isParsing, setIsParsing] = React.useState(false)
  const [isSaving, setIsSaving] = React.useState(false)
  const [isSaved, setIsSaved] = React.useState(false)
  const [pasteText, setPasteText] = React.useState("")
  const [parsedData, setParsedData] = React.useState<any>(null)
  const [resumes, setResumes] = React.useState<any[]>([])
  const [selectedResume, setSelectedResume] = React.useState<any>(null)
  const [error, setError] = React.useState<string | null>(null)
  const fileInputRef = React.useRef<HTMLInputElement>(null)

  const fetchResumes = React.useCallback(async () => {
    try {
      const response = await fetch("http://127.0.0.1:8000/resumes")
      const data = await response.json()
      setResumes(data)
    } catch (err) {
      console.error("Fetch error:", err)
    }
  }, [])

  React.useEffect(() => {
    fetchResumes()
  }, [fetchResumes])

  const handleSetDefault = async (id: number) => {
    try {
      const response = await fetch(`http://127.0.0.1:8000/resumes/${id}/set-default`, {
        method: "POST",
      })
      if (response.ok) {
        await fetchResumes()
        if (selectedResume && selectedResume.id === id) {
           setSelectedResume((prev: any) => prev ? { ...prev, default: true } : null)
        }
      }
    } catch (err) {
      console.error("Set default error:", err)
    }
  }

  const handleSaveResume = async (data: any) => {
    if (!data) return
    setIsSaving(true)
    try {
      const response = await fetch("http://127.0.0.1:8000/resumes", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(data),
      })
      if (!response.ok) throw new Error("Failed to persist to database.")
      setIsSaved(true)
      await fetchResumes()
      setTimeout(() => setIsSaved(false), 3000)
    } catch (err: any) {
      console.error("Save error:", err)
    } finally {
      setIsSaving(false)
    }
  }

  const handleFileUpload = async (file: File) => {
    setIsParsing(true)
    setError(null)
    setParsedData(null)
    
    const formData = new FormData()
    formData.append("file", file)

    try {
      const response = await fetch("http://127.0.0.1:8000/parse-resume-file", {
        method: "POST",
        body: formData,
      })

      if (!response.ok) {
        const errorText = await response.text();
        throw new Error(`Server Error (${response.status}): ${errorText || "Could not parse file."}`);
      }
      
      const result = await response.json()
      if (result.status === "success") {
        setParsedData(result.data)
        await handleSaveResume(result.data)
      } else {
        throw new Error(result.message || "The AI could not extract structured data from this file.")
      }
    } catch (err: any) {
      console.error("Upload error:", err);
      setError(err.message === "Failed to fetch" ? "Cannot connect to backend. Please ensure the server is running on port 8000." : err.message)
    } finally {
      setIsParsing(false)
    }
  }

  const handlePasteSubmit = async () => {
    if (!pasteText.trim()) return
    
    setIsParsing(true)
    setError(null)
    setParsedData(null)

    const formData = new FormData()
    formData.append("text", pasteText)

    try {
      const response = await fetch("http://127.0.0.1:8000/parse-resume-text", {
        method: "POST",
        body: formData,
      })

      if (!response.ok) {
        const errorText = await response.text();
        throw new Error(`Server Error (${response.status}): ${errorText || "Could not parse text."}`);
      }
      
      const result = await response.json()
      if (result.status === "success") {
        setParsedData(result.data)
        await handleSaveResume(result.data)
      } else {
        throw new Error(result.message || "The AI could not extract structured data from this text.")
      }
    } catch (err: any) {
      console.error("Parsing error:", err);
      setError(err.message === "Failed to fetch" ? "Cannot connect to backend. Please ensure the server is running on port 8000." : err.message)
    } finally {
      setIsParsing(false)
    }
  }

  const Section = ({ title, icon: Icon, children }: { title: string, icon: any, children: React.ReactNode }) => (
    <div className="space-y-4">
      <div className="flex items-center gap-2 text-claude-terracotta mb-2">
        <Icon className="w-4 h-4" />
        <h3 className="text-[10px] font-black uppercase tracking-[0.2em] font-sans">{title}</h3>
      </div>
      <div className="grid gap-4">
        {children}
      </div>
    </div>
  )

  const ResumeTile = ({ resume }: { resume: any }) => {
    const data = typeof resume.content === "string" ? JSON.parse(resume.content) : resume.content;
    return (
      <div 
        onClick={() => setSelectedResume(resume)}
        className="group relative bg-claude-darkSurface border border-white/5 rounded-claude-xl p-6 hover:border-claude-terracotta/40 hover:bg-claude-nearBlack/40 transition-all cursor-pointer shadow-lg flex flex-col h-[300px] overflow-hidden"
      >
        <div className="flex justify-between items-start mb-4">
          <div className="space-y-1">
            <h4 className="text-sm font-medium text-claude-warmSilver font-serif truncate w-40">{resume.name}</h4>
            <p className="text-[10px] text-claude-stoneGray uppercase font-black tracking-widest opacity-40">
              {new Date(resume.created_at).toLocaleDateString()}
            </p>
          </div>
          {resume.default && (
            <div className="px-2 py-0.5 rounded-full bg-claude-terracotta/10 border border-claude-terracotta/20 text-[8px] font-black uppercase text-claude-terracotta tracking-tighter">
              Default
            </div>
          )}
        </div>

        <div className="flex-1 space-y-3 opacity-30 group-hover:opacity-50 transition-opacity">
           {data.basics?.email && <p className="text-[10px] text-claude-stoneGray truncate">{data.basics.email}</p>}
           {data.experience?.[0] && (
             <div className="space-y-1">
               <p className="text-[10px] font-bold text-claude-warmSilver">{data.experience[0].title}</p>
               <p className="text-[9px] text-claude-stoneGray line-clamp-2">{data.experience[0].points?.[0]}</p>
             </div>
           )}
           {data.skills?.[0] && (
             <div className="flex flex-wrap gap-1">
               {data.skills[0].items.slice(0, 3).map((s: string, i: number) => (
                 <span key={i} className="px-1.5 py-0.5 rounded bg-white/5 text-[8px] text-claude-stoneGray">{s}</span>
               ))}
             </div>
           )}
        </div>

        {/* Masking the bottom for "Disappearing Content" effect */}
        <div className="absolute inset-x-0 bottom-0 h-24 bg-gradient-to-t from-claude-darkSurface via-claude-darkSurface/80 to-transparent flex items-end justify-center pb-4 opacity-0 group-hover:opacity-100 transition-opacity">
           <span className="text-[9px] font-black uppercase tracking-widest text-claude-terracotta">Click to Preview</span>
        </div>
      </div>
    )
  }

  const PreviewModal = () => {
    if (!selectedResume) return null;
    const data = typeof selectedResume.content === "string" ? JSON.parse(selectedResume.content) : selectedResume.content;
    
    return (
      <div className="fixed inset-0 z-50 flex items-center justify-center p-4 md:p-12 animate-in fade-in duration-300">
        <div 
          className="absolute inset-0 bg-claude-nearBlack/90 backdrop-blur-sm"
          onClick={() => setSelectedResume(null)}
        />
        <div className="relative w-full max-w-5xl max-h-[90vh] bg-claude-darkSurface border border-white/10 rounded-claude-2xl shadow-2xl flex flex-col overflow-hidden animate-in zoom-in-95 duration-300">
          
          {/* Modal Header */}
          <div className="flex items-center justify-between px-8 py-5 border-b border-white/5 bg-claude-nearBlack/20">
            <div className="flex items-center gap-4">
              <Button
                variant={selectedResume.default ? "secondary" : "outline"}
                onClick={() => handleSetDefault(selectedResume.id)}
                className={cn(
                  "rounded-claude-lg h-9 px-4 text-[10px] font-black uppercase tracking-widest transition-all",
                  selectedResume.default 
                    ? "bg-claude-terracotta text-claude-nearBlack border-transparent" 
                    : "border-white/10 text-claude-stoneGray hover:text-claude-warmSilver hover:border-white/20"
                )}
              >
                {selectedResume.default ? "Current Default" : "Set as Default"}
              </Button>
            </div>
            <button 
              onClick={() => setSelectedResume(null)}
              className="w-10 h-10 rounded-full hover:bg-white/5 flex items-center justify-center text-claude-stoneGray hover:text-claude-warmSilver transition-colors"
            >
              <Plus className="w-6 h-6 rotate-45" />
            </button>
          </div>

          {/* Modal Content - Reusing structured view */}
          <div className="flex-1 overflow-y-auto p-12 scrollbar-hide">
             <div className="space-y-12">
                <div className="flex flex-col md:flex-row justify-between items-start gap-8">
                  <div className="space-y-4">
                    <h2 className="text-5xl font-medium tracking-tight text-claude-warmSilver font-serif">
                      {data.basics?.name || "Candidate Name"}
                    </h2>
                    <div className="flex flex-wrap items-center gap-6">
                      {data.basics?.email && (
                        <div className="flex items-center gap-2 text-claude-stoneGray text-xs font-sans">
                          <Mail className="w-3.5 h-3.5 text-claude-terracotta/60" />
                          {data.basics.email}
                        </div>
                      )}
                      {data.basics?.phone && (
                        <div className="flex items-center gap-2 text-claude-stoneGray text-xs font-sans">
                          <Phone className="w-3.5 h-3.5 text-claude-terracotta/60" />
                          {data.basics.phone}
                        </div>
                      )}
                    </div>
                  </div>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-12 pt-12 border-t border-white/5">
                  <div className="space-y-12">
                    {data.experience?.length > 0 && (
                      <Section title="Experience" icon={Briefcase}>
                        {data.experience.map((exp: any, i: number) => (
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
                    {data.skills?.length > 0 && (
                      <Section title="Skills" icon={Plus}>
                        <div className="flex flex-wrap gap-2">
                          {data.skills.map((skill: any, i: number) => (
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
        </div>
      </div>
    )
  }

  return (
    <div className="container max-w-5xl flex flex-col items-center pt-24 pb-32 space-y-16">
      <PreviewModal />
      
      <div className="text-center space-y-4">
        <h1 className="text-4xl font-medium tracking-tight text-claude-warmSilver font-serif">
          Resume Intelligence
        </h1>
        <p className="text-claude-oliveGray max-w-md mx-auto font-sans">
          Transform your raw professional history into a structured narrative calibrated for Claude's analysis.
        </p>
      </div>

      <div className="w-full bg-claude-darkSurface border border-white/5 rounded-claude-2xl p-10 shadow-[0_0_0_1px_rgba(255,255,255,0.05),0_12px_48px_rgba(0,0,0,0.5)] space-y-10">
        <div className="flex gap-4 p-1.5 bg-claude-nearBlack/50 rounded-claude-xl w-fit mx-auto border border-white/5 shadow-inner">
          <Button
            variant={activeTab === "upload" ? "secondary" : "ghost"}
            className={cn(
               "rounded-claude-lg h-10 px-6 text-[11px] font-black uppercase tracking-widest gap-2.5 transition-all",
               activeTab === "upload" ? "bg-claude-terracotta text-claude-nearBlack shadow-lg" : "text-claude-stoneGray hover:text-claude-warmSilver"
            )}
            onClick={() => setActiveTab("upload")}
          >
            <Upload className="w-4 h-4" />
            Upload File
          </Button>
          <Button
            variant={activeTab === "paste" ? "secondary" : "ghost"}
            className={cn(
               "rounded-claude-lg h-10 px-6 text-[11px] font-black uppercase tracking-widest gap-2.5 transition-all",
               activeTab === "paste" ? "bg-claude-terracotta text-claude-nearBlack shadow-lg" : "text-claude-stoneGray hover:text-claude-warmSilver"
            )}
            onClick={() => setActiveTab("paste")}
          >
            <Clipboard className="w-4 h-4" />
            Paste Text
          </Button>
        </div>

        {activeTab === "upload" ? (
          <div 
            className="border-2 border-dashed border-white/10 rounded-claude-2xl p-16 flex flex-col items-center justify-center space-y-6 hover:border-claude-terracotta/40 hover:bg-claude-nearBlack/20 transition-all cursor-pointer group bg-claude-nearBlack/40 shadow-inner"
            onClick={() => fileInputRef.current?.click()}
          >
            <input 
              type="file" 
              className="hidden" 
              ref={fileInputRef} 
              onChange={(e) => e.target.files?.[0] && handleFileUpload(e.target.files[0])}
              accept=".pdf,.docx,.txt"
            />
            <div className="w-20 h-20 rounded-full bg-claude-darkSurface border border-white/10 flex items-center justify-center group-hover:scale-110 group-hover:bg-claude-nearBlack transition-all shadow-xl">
              {isParsing ? <Loader className="w-8 h-8 text-claude-terracotta animate-spin" /> : <Upload className="w-8 h-8 text-claude-terracotta" />}
            </div>
            <div className="text-center space-y-2">
              <p className="text-base font-medium text-claude-warmSilver font-sans">
                {isParsing ? "Analyzing Document Structure..." : "Click to upload or drag and drop"}
              </p>
              <p className="text-xs text-claude-stoneGray font-sans opacity-60">PDF, DOCX, or TXT (Max. 10MB)</p>
            </div>
          </div>
        ) : (
          <div className="space-y-6">
            <div className="bg-claude-nearBlack/80 rounded-claude-xl border border-white/5 p-4 shadow-inner">
              <textarea
                className="w-full h-80 bg-transparent border-none p-4 text-[14px] font-sans placeholder:text-claude-stoneGray/20 focus:outline-none scrollbar-hide text-claude-warmSilver resize-none leading-relaxed"
                placeholder="Paste your professional narrative here..."
                value={pasteText}
                onChange={(e) => setPasteText(e.target.value)}
              />
            </div>
            <div className="flex justify-end">
              <Button 
                disabled={isParsing || isSaving || isSaved || !pasteText.trim()}
                onClick={handlePasteSubmit}
                className="bg-claude-terracotta hover:bg-claude-terracotta/90 text-claude-nearBlack rounded-claude-lg h-11 px-10 text-[11px] font-black uppercase tracking-widest shadow-xl hover:scale-105 active:scale-95 transition-all flex items-center gap-2 group"
              >
                {isParsing ? (
                  <>
                    <Loader className="w-4 h-4 animate-spin text-claude-nearBlack/80" />
                    <span>Processing...</span>
                  </>
                ) : isSaved ? (
                   <>
                    <Plus className="w-4 h-4 rotate-45" />
                    <span>Saved!</span>
                  </>
                ) : (
                  <span>Save Resume</span>
                )}
              </Button>
            </div>
          </div>
        )}

        {error && (
          <div className="p-4 rounded-claude-lg bg-red-950/20 border border-red-500/20 flex items-center gap-3 text-red-400 text-xs font-sans">
            <AlertCircle className="w-4 h-4 flex-shrink-0" />
            <p>{error}</p>
          </div>
        )}
      </div>

      {!parsedData && resumes.length > 0 && (
        <div className="w-full space-y-8 animate-in fade-in slide-in-from-bottom-8 duration-700">
          <div className="flex items-center justify-between border-b border-white/5 pb-6">
            <h2 className="text-xl font-medium text-claude-warmSilver font-serif">Resume Gallery</h2>
            <p className="text-[10px] text-claude-stoneGray uppercase font-black tracking-widest opacity-40">
              {resumes.length} Document{resumes.length !== 1 ? 's' : ''} Stored
            </p>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-6">
            {resumes.map((resume) => (
              <ResumeTile key={resume.id} resume={resume} />
            ))}
          </div>
        </div>
      )}

      {parsedData && (
        <div className="w-full space-y-12">
          {/* Header / Basics */}
          <div className="bg-claude-darkSurface border border-white/5 rounded-claude-2xl p-12 shadow-[0_0_0_1px_rgba(255,255,255,0.05),0_12px_48px_rgba(0,0,0,0.5)]">
            <div className="flex flex-col md:flex-row justify-between items-start gap-8">
              <div className="space-y-4">
                <h2 className="text-5xl font-medium tracking-tight text-claude-warmSilver font-serif">
                  {parsedData.basics?.name || "Candidate Name"}
                </h2>
                <div className="flex flex-wrap items-center gap-6">
                  {parsedData.basics?.email && (
                    <div className="flex items-center gap-2 text-claude-stoneGray text-xs font-sans">
                      <Mail className="w-3.5 h-3.5 text-claude-terracotta/60" />
                      {parsedData.basics.email}
                    </div>
                  )}
                  {parsedData.basics?.phone && (
                    <div className="flex items-center gap-2 text-claude-stoneGray text-xs font-sans">
                      <Phone className="w-3.5 h-3.5 text-claude-terracotta/60" />
                      {parsedData.basics.phone}
                    </div>
                  )}
                </div>
              </div>
              <div className="flex gap-4">
                 {parsedData.basics?.linkedin && (
                   <a href={parsedData.basics.linkedin} target="_blank" className="w-10 h-10 rounded-claude-lg bg-claude-nearBlack border border-white/5 flex items-center justify-center text-claude-stoneGray hover:text-claude-warmSilver hover:border-white/20 transition-all">
                     <ExternalLink className="w-5 h-5" />
                   </a>
                 )}
                 {parsedData.basics?.github && (
                   <a href={parsedData.basics.github} target="_blank" className="w-10 h-10 rounded-claude-lg bg-claude-nearBlack border border-white/5 flex items-center justify-center text-claude-stoneGray hover:text-claude-warmSilver hover:border-white/20 transition-all">
                     <ExternalLink className="w-5 h-5" />
                   </a>
                 )}
              </div>

            </div>

            <div className="mt-12 grid grid-cols-1 md:grid-cols-2 gap-12 pt-12 border-t border-white/5">
              {/* Left Side: Experience & Projects */}
              <div className="space-y-12">
                {parsedData.experience?.length > 0 && (
                  <Section title="Experience" icon={Briefcase}>
                    {parsedData.experience.map((exp: any, i: number) => (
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
                
                {parsedData.projects?.length > 0 && (
                  <Section title="Key Projects" icon={Code}>
                    {parsedData.projects.map((proj: any, i: number) => (
                      <div key={i} className="bg-claude-nearBlack/40 p-5 rounded-claude-xl border border-white/5">
                        <p className="text-claude-warmSilver font-serif text-lg">{proj.title}</p>
                        <p className="text-claude-terracotta font-sans text-[10px] font-black uppercase tracking-widest mt-1">{proj.tech}</p>
                        {proj.points?.length > 0 && (
                          <ul className="mt-4 space-y-2">
                            {proj.points.map((p: string, j: number) => (
                              <li key={j} className="text-xs text-claude-stoneGray font-sans leading-relaxed flex gap-2">
                                <span className="text-claude-terracotta/40">•</span>
                                <span>{p}</span>
                              </li>
                            ))}
                          </ul>
                        )}
                      </div>
                    ))}
                  </Section>
                )}
              </div>

              {/* Right Side: Skills, Education, Awards */}
              <div className="space-y-12">
                 {parsedData.skills?.length > 0 && (
                  <Section title="Skills & Competencies" icon={Plus}>
                    <div className="flex flex-wrap gap-2">
                      {parsedData.skills.map((skill: any, i: number) => (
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

                {parsedData.education?.length > 0 && (
                  <Section title="Education" icon={GraduationCap}>
                    {parsedData.education.map((edu: any, i: number) => (
                      <div key={i} className="bg-claude-nearBlack/40 p-5 rounded-claude-xl border border-white/5">
                        <p className="text-claude-warmSilver font-serif text-lg">{edu.title}</p>
                        <div className="flex justify-between items-center mt-1">
                          <p className="text-claude-terracotta font-sans text-[10px] font-black uppercase tracking-widest">{edu.subtitle}</p>
                          <p className="text-claude-stoneGray text-[10px] font-sans font-bold opacity-40">{edu.date}</p>
                        </div>
                      </div>
                    ))}
                  </Section>
                )}

                {parsedData.awards?.length > 0 && (
                  <Section title="Honors & Awards" icon={Trophy}>
                    <div className="space-y-3">
                      {parsedData.awards.map((award: string, i: number) => (
                        <div key={i} className="flex gap-3 items-center text-xs text-claude-warmSilver font-sans italic bg-white/5 p-3 rounded-claude-lg border-l-2 border-claude-terracotta">
                          {award}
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

      <div className="w-full grid grid-cols-1 md:grid-cols-2 gap-8 pt-8 opacity-40 hover:opacity-100 transition-opacity">
        <div className="p-8 bg-claude-darkSurface border border-white/5 rounded-claude-xl flex items-center gap-6 group hover:bg-claude-darkSurface/80 hover:scale-[1.02] active:scale-[0.98] transition-all cursor-pointer shadow-lg">
           <div className="w-14 h-14 rounded-claude-lg bg-claude-nearBlack flex items-center justify-center border border-white/5 shadow-inner">
              <FileText className="w-7 h-7 text-claude-terracotta/80" />
           </div>
           <div>
              <p className="text-base font-medium text-claude-warmSilver font-serif">Historical_Index_2024.pdf</p>
              <p className="text-[10px] text-claude-stoneGray uppercase font-black tracking-[0.15em] mt-1 opacity-60">Verified 2 days ago</p>
           </div>
        </div>
        <div className="p-8 bg-claude-darkSurface border border-white/5 rounded-claude-xl flex items-center gap-6 group hover:bg-claude-darkSurface/80 hover:scale-[1.02] active:scale-[0.98] transition-all cursor-pointer shadow-lg">
           <div className="w-14 h-14 rounded-claude-lg bg-claude-nearBlack flex items-center justify-center border border-white/5 shadow-inner">
              <FileText className="w-7 h-7 text-claude-terracotta/80" />
           </div>
           <div>
              <p className="text-base font-medium text-claude-warmSilver font-serif">Executive_Narrative.docx</p>
              <p className="text-[10px] text-claude-stoneGray uppercase font-black tracking-[0.15em] mt-1 opacity-60">Verified 1 week ago</p>
           </div>
        </div>
      </div>
    </div>
  )
}


