import React, { useState, useEffect, useCallback } from "react"
import { Save, Loader2 } from "lucide-react"

export function ProfilePage() {
  const [content, setContent] = useState("")
  const [isSaving, setIsSaving] = useState(false)
  const [saveStatus, setSaveStatus] = useState<"idle" | "saving" | "saved">("idle")
  
  // Load initial content
  useEffect(() => {
    fetch("http://localhost:8000/profile")
      .then(r => r.json())
      .then(data => setContent(data.content || ""))
      .catch(err => console.error("Failed to load profile:", err))
  }, [])

  // Auto-save logic
  useEffect(() => {
    if (!content) return

    const timer = setTimeout(() => {
      setSaveStatus("saving")
      fetch("http://localhost:8000/profile", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ content })
      })
      .then(r => r.json())
      .then(() => {
        setSaveStatus("saved")
        setTimeout(() => setSaveStatus("idle"), 2000)
      })
      .catch(err => {
        console.error("Save failed:", err)
        setSaveStatus("idle")
      })
    }, 1500) // Debounce for 1.5s after user stops typing

    return () => clearTimeout(timer)
  }, [content])

  return (
    <div className="flex-1 w-full max-w-4xl pt-10 pb-20 px-8 flex flex-col animate-in fade-in duration-500">
      
      {/* Header element to feel like a file editor */}
      <div className="flex items-center justify-between mb-6 pb-4 border-b border-white/5">
         <div className="space-y-1">
            <h1 className="text-2xl font-serif text-claude-warmSilver tracking-tight">profile.md</h1>
            <p className="text-[11px] font-sans text-claude-stoneGray uppercase tracking-widest font-bold">Base Intelligence Source</p>
         </div>
         
         {/* Autosave Indicator */}
         <div className="flex items-center gap-2 text-[10px] font-black uppercase tracking-widest text-claude-stoneGray">
            {saveStatus === "saving" && (
               <div className="flex items-center gap-2 text-claude-terracotta">
                  <Loader2 className="w-3 h-3 animate-spin" />
                  Saving...
               </div>
            )}
            {saveStatus === "saved" && (
               <div className="flex items-center gap-2 text-emerald-500">
                  <Save className="w-3 h-3" />
                  Synced
               </div>
            )}
         </div>
      </div>

      {/* Code Editor feel */}
      <div className="flex-1 bg-claude-nearBlack/40 border border-white/5 rounded-claude-xl p-6 shadow-inner relative overflow-hidden group">
         <textarea
            value={content}
            onChange={(e) => setContent(e.target.value)}
            spellCheck="false"
            className="w-full h-full bg-transparent resize-none outline-none text-claude-warmSilver font-mono text-[13px] leading-relaxed custom-scrollbar selection:bg-claude-terracotta/30 placeholder:text-claude-stoneGray/30"
            placeholder="Write your unified career story here..."
         />
      </div>
    </div>
  )
}
