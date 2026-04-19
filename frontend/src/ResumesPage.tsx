import React from "react"
import { Upload, FileText, Plus, Clipboard } from "lucide-react"
import { Button } from "./components/ui/button"
import { cn } from "./lib/utils"


export function ResumesPage() {
  const [activeTab, setActiveTab] = React.useState<"upload" | "paste">("upload")

  return (
    <div className="container max-w-4xl flex flex-col items-center pt-24 pb-32 space-y-16">
      <div className="text-center space-y-4">
        <h1 className="text-4xl font-medium tracking-tight text-claude-warmSilver font-serif">
          Resume Management
        </h1>
        <p className="text-claude-oliveGray max-w-md mx-auto font-sans">
          Upload your CV files or paste the content directly to manage your professional identity.
        </p>
      </div>

      <div className="w-full bg-claude-darkSurface border border-white/5 rounded-claude-2xl p-10 shadow-[0_0_0_1px_rgba(255,255,255,0.05),0_12px_48px_rgba(0,0,0,0.5)] space-y-10">
        <div className="flex gap-4 p-1.5 bg-claude-nearBlack/50 rounded-claude-xl w-fit mx-auto border border-white/5 shadow-inner">
          <Button
            variant={activeTab === "upload" ? "secondary" : "ghost"}
            className={cn(
               "rounded-claude-lg h-10 px-6 text-[11px] font-black uppercase tracking-widest gap-2.5 transition-all",
               activeTab === "upload" ? "bg-claude-terracotta text-white shadow-lg" : "text-claude-stoneGray hover:text-claude-warmSilver"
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
               activeTab === "paste" ? "bg-claude-terracotta text-white shadow-lg" : "text-claude-stoneGray hover:text-claude-warmSilver"
            )}
            onClick={() => setActiveTab("paste")}
          >
            <Clipboard className="w-4 h-4" />
            Paste Text
          </Button>
        </div>

        {activeTab === "upload" ? (
          <div className="border-2 border-dashed border-white/10 rounded-claude-2xl p-16 flex flex-col items-center justify-center space-y-6 hover:border-claude-terracotta/40 hover:bg-claude-nearBlack/20 transition-all cursor-pointer group bg-claude-nearBlack/40 shadow-inner">
            <div className="w-20 h-20 rounded-full bg-claude-darkSurface border border-white/10 flex items-center justify-center group-hover:scale-110 group-hover:bg-claude-nearBlack transition-all shadow-xl">
              <Upload className="w-8 h-8 text-claude-terracotta" />
            </div>
            <div className="text-center space-y-2">
              <p className="text-base font-medium text-claude-warmSilver font-sans">Click to upload or drag and drop</p>
              <p className="text-xs text-claude-stoneGray font-sans opacity-60">PDF, DOCX, or TXT (Max. 10MB)</p>
            </div>
          </div>
        ) : (
          <div className="space-y-6">
            <div className="bg-claude-nearBlack/80 rounded-claude-xl border border-white/5 p-4 shadow-inner">
              <textarea
                className="w-full h-96 bg-transparent border-none p-4 text-[14px] font-sans placeholder:text-claude-stoneGray/20 focus:outline-none scrollbar-hide text-claude-warmSilver resize-none leading-relaxed"
                placeholder="Paste your professional narrative here..."
              />
            </div>
            <div className="flex justify-end">
              <Button className="bg-claude-terracotta hover:bg-claude-terracotta/90 text-white rounded-claude-lg h-11 px-10 text-[11px] font-black uppercase tracking-widest shadow-xl hover:scale-105 active:scale-95 transition-all">
                Save Narrative
              </Button>
            </div>
          </div>
        )}
      </div>

      <div className="w-full grid grid-cols-1 md:grid-cols-2 gap-8">
        <div className="p-8 bg-claude-darkSurface border border-white/5 rounded-claude-xl flex items-center gap-6 group hover:bg-claude-darkSurface/80 hover:scale-[1.02] active:scale-[0.98] transition-all cursor-pointer shadow-lg">
           <div className="w-14 h-14 rounded-claude-lg bg-claude-nearBlack flex items-center justify-center border border-white/5 shadow-inner">
              <FileText className="w-7 h-7 text-claude-terracotta/80" />
           </div>
           <div>
              <p className="text-base font-medium text-claude-warmSilver font-serif">Software_Engineer_CV.pdf</p>
              <p className="text-[10px] text-claude-stoneGray uppercase font-black tracking-[0.15em] mt-1 opacity-60">Verified 2 days ago</p>
           </div>
        </div>
        <div className="p-8 bg-claude-darkSurface border border-white/5 rounded-claude-xl flex items-center gap-6 group hover:bg-claude-darkSurface/80 hover:scale-[1.02] active:scale-[0.98] transition-all cursor-pointer shadow-lg">
           <div className="w-14 h-14 rounded-claude-lg bg-claude-nearBlack flex items-center justify-center border border-white/5 shadow-inner">
              <FileText className="w-7 h-7 text-claude-terracotta/80" />
           </div>
           <div>
              <p className="text-base font-medium text-claude-warmSilver font-serif">Product_Manager_Lead.pdf</p>
              <p className="text-[10px] text-claude-stoneGray uppercase font-black tracking-[0.15em] mt-1 opacity-60">Verified 1 week ago</p>
           </div>
        </div>
      </div>

    </div>
  )
}
