import React from "react"
import { EvaluationForm } from "./components/EvaluationForm"
import { ResultView } from "./components/ResultView"
import { Sidebar } from "./components/Sidebar"


export default function App() {
  const [result, setResult] = React.useState<any>(null)
  const [isLoading, setIsLoading] = React.useState(false)

  const handleEvaluate = async (cv: string, jd: string) => {
    setIsLoading(true)
    try {
      const response = await fetch("http://localhost:8000/evaluate", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          cv_content: cv,
          job_description: jd,
        }),
      })

      if (!response.ok) {
        throw new Error("Failed to evaluate")
      }

      const data = await response.json()
      setResult(data)
    } catch (error) {
      console.error("Error evaluating:", error)
      alert("Failed to connect to backend. Make sure it is running on http://localhost:8000")
    } finally {
      setIsLoading(false)
    }
  }

  return (
    <div className="flex bg-[#09090b] text-foreground h-screen overflow-hidden selection:bg-primary/30 antialiased">
      <Sidebar />
      
      <main className="flex-1 h-screen overflow-y-auto dot-grid relative flex flex-col items-center custom-scrollbar">
        {/* Header toolbar */}
        <header className="w-full h-16 flex items-center justify-end px-8 gap-6 sticky top-0 z-20 bg-gradient-to-b from-[#09090b] via-[#09090b]/80 to-transparent">
          <div className="flex items-center gap-1.5 bg-white/[0.03] border border-white/5 px-4 py-1.5 rounded-xl text-[11px] font-bold text-muted-foreground/60 cursor-pointer hover:bg-white/10 hover:text-white transition-all">
            Meet the new Career-Ops
            <div className="w-1.5 h-1.5 rounded-full bg-primary animate-pulse ml-0.5" />
          </div>

          <nav className="flex items-center gap-6">
             <div className="w-8 h-8 rounded-full bg-gradient-to-tr from-[#fecaca] to-[#ef4444] flex items-center justify-center text-[10px] font-black text-white border border-white/20 shadow-lg cursor-pointer">
               MK
             </div>
          </nav>
        </header>

        <div className="container max-w-6xl flex flex-col items-center pt-32 pb-32 space-y-24">
          {/* Hero Section */}
          <div className="text-center space-y-6">
            <h1 className="text-5xl font-medium tracking-tight bg-gradient-to-b from-white to-white/40 bg-clip-text text-transparent leading-[1.1]">
               Welcome to Apply-Ease..
            </h1>
            <div className="flex items-center justify-center gap-4 opacity-50">
               {["Data Analyst Role", "Senior SDE-3 Position", "Product Designer"].map(s => (
                 <span key={s} className="text-xs font-bold border border-white/10 px-3 py-1 rounded-full bg-white/5 cursor-default hover:bg-white/10 transition-colors">
                   {s}
                 </span>
               ))}
            </div>
          </div>

          {/* Core App Area */}
          <div className="w-full space-y-20 flex flex-col items-center">
            <EvaluationForm onSubmit={handleEvaluate} isLoading={isLoading} />
            
            {result && (
              <div className="w-full max-w-3xl animate-in fade-in zoom-in-95 slide-in-from-bottom-12 duration-1000">
                <ResultView data={result} />
              </div>
            )}
          </div>
        </div>

        {/* Global Floating Actions */}
        <div className="fixed bottom-6 right-6">
           <button className="w-10 h-10 rounded-xl bg-white/5 border border-white/10 flex items-center justify-center hover:bg-white/10 transition-all shadow-2xl">
              <div className="w-4 h-3 border-2 border-white/40 rounded-sm" />
           </button>
        </div>
      </main>
    </div>
  )
}
