import React from "react"
import { EvaluationForm } from "./components/EvaluationForm"
import { ResultView } from "./components/ResultView"

export function EvaluationsPage() {
  const [result, setResult] = React.useState<any>(null)
  const [isLoading, setIsLoading] = React.useState(false)
  const [defaultResume, setDefaultResume] = React.useState<any>(null)
  const [isFetchingDefault, setIsFetchingDefault] = React.useState(true)

  React.useEffect(() => {
    const fetchDefault = async () => {
      try {
        const response = await fetch("http://127.0.0.1:8000/resumes/default")
        const data = await response.json()
        if (data.status !== "error") {
          setDefaultResume(data)
        }
      } catch (err) {
        console.error("Error fetching default resume:", err)
      } finally {
        setIsFetchingDefault(false)
      }
    }
    fetchDefault()
  }, [])

  const handleEvaluate = async (cv: string, jd: string) => {
    setIsLoading(true)
    try {
      const response = await fetch("http://127.0.0.1:8000/evaluate", {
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
      alert("Failed to connect to backend. Make sure it is running on http://127.0.0.1:8000")
    } finally {
      setIsLoading(false)
    }
  }

  return (
    <div className="container max-w-6xl flex flex-col items-center pt-32 pb-32 space-y-24">
      {/* Hero Section */}
      <div className="text-center space-y-6">
        <h1 className="text-5xl font-medium tracking-tight bg-gradient-to-b from-white to-white/40 bg-clip-text text-transparent leading-[1.1] font-serif">
           Welcome to Apply-Ease..
        </h1>
        <div className="flex items-center justify-center gap-4 opacity-50">
           {["Data Analyst Role", "Senior SDE-3 Position", "Product Designer"].map(s => (
             <span key={s} className="text-xs font-bold border border-white/10 px-3 py-1 rounded-full bg-white/5 cursor-default hover:bg-white/10 transition-colors font-sans">
               {s}
             </span>
           ))}
        </div>
      </div>

      {/* Core App Area */}
      <div className="w-full space-y-20 flex flex-col items-center">
        <EvaluationForm 
          onSubmit={handleEvaluate} 
          isLoading={isLoading} 
          defaultResume={defaultResume}
          isFetchingDefault={isFetchingDefault}
        />
        
        {result && (
          <div className="w-full max-w-3xl animate-in fade-in zoom-in-95 slide-in-from-bottom-12 duration-1000">
            <ResultView data={result} />
          </div>
        )}
      </div>
    </div>
  )
}
