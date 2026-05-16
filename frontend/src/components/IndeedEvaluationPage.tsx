// src/IndeedEvaluationPage.tsx
import React, { useState } from "react";
import { CheckCircle2, ExternalLink } from "lucide-react";

interface EvaluationResponse {
    job_description: string;
    cv_content: string;
    evaluation_score: number;
    evaluation_grade: string;
    evaluation_summary: string;
    evaluation_criteria: Array<{
        name: string;
        weight: number;
        score: number;
        reason: string;
    }>;
    evaluation_advice: string;
    suggested_resumes: Array<{ id: number; name: string }>;
    winner_name: string;
    indeed_url?: string;
    email_subject?: string;
    email_sender?: string;
    email_date?: string;
}

interface Application {
    id: number;
    company: string;
    role: string;
    job_description: string;
    evaluation_score: number;
    evaluation_grade: string;
    evaluation_summary: string;
    evaluation_advice: string;
    evaluation_criteria: string;
    tailored_resume: string;
    status: string;
    indeed_url: string;
    apply_url: string;
    updated_at: string;
}

export default function IndeedEvaluationPage() {
    const [loading, setLoading] = useState(false);
    const [result, setResult] = useState<EvaluationResponse | null>(null);
    const [error, setError] = useState<string | null>(null);
    const [query, setQuery] = useState("subject:(job OR internship) from:indeed");
    const [statusMessage, setStatusMessage] = useState<string | null>(null);
    const [emailBody, setEmailBody] = useState<string | null>(null);
    const [jdRaw, setJdRaw] = useState<string | null>(null);
    const [copied, setCopied] = useState(false);
    const [rawLogs, setRawLogs] = useState<string[]>([]);
    const [jobsAdded, setJobsAdded] = useState<Application[]>([]);

    const fetchApps = async () => {
        try {
            const resp = await fetch('http://127.0.0.1:8000/applications');
            const data = await resp.json();
            return data as Application[];
        } catch (err) {
            console.error("Failed to fetch applications", err);
            return [];
        }
    };

    const copyToClipboard = (text: string) => {
        navigator.clipboard.writeText(text);
        setCopied(true);
        setTimeout(() => setCopied(false), 2000);
    };

    const handleEvaluate = async () => {
        setLoading(true);
        setError(null);
        setResult(null);
        setEmailBody(null);
        setJdRaw(null);
        setRawLogs([]);
        setStatusMessage("Initializing...");
        
        try {
            const url = new URL("http://localhost:8000/evaluate-from-indeed");
            if (query) url.searchParams.append("query", query);
            
            const response = await fetch(url.toString(), {
                method: "POST",
                headers: { "accept": "text/event-stream" },
            });

            if (!response.ok) {
                const text = await response.text();
                setRawLogs(prev => [...prev, `HTTP Error ${response.status}: ${text}`]);
                throw new Error(`Server error: ${response.status}`);
            }

            const reader = response.body?.getReader();
            const decoder = new TextDecoder();

            if (!reader) throw new Error("Failed to read response stream");

            while (true) {
                const { done, value } = await reader.read();
                if (done) break;

                const chunk = decoder.decode(value);
                setRawLogs(prev => [...prev, chunk]);
                
                const lines = chunk.split("\n\n");

                for (const line of lines) {
                    if (line.startsWith("data: ")) {
                        try {
                            const data = JSON.parse(line.replace("data: ", ""));
                            
                            if (data.status === "progress") {
                                setStatusMessage(data.message);
                                if (data.email_body) setEmailBody(data.email_body);
                                if (data.jd_raw) setJdRaw(data.jd_raw);
                            } else if (data.status === "error") {
                                throw new Error(data.message);
                            } else if (data.status === "success") {
                                setResult(data);
                                if (data.jd_raw) setJdRaw(data.jd_raw);
                                setStatusMessage(null);
                                // Fetch updated applications list to show in tracker
                                const apps = await fetchApps();
                                setJobsAdded(apps.slice(-10)); // Last 10 jobs added
                            } else if (data.job_saved) {
                                // Individual job data from SSE stream - real-time updates
                                setJobsAdded(prev => {
                                    const newJob = {
                                        id: Date.now() + prev.length,
                                        company: data.job_saved.company || "Unknown Company",
                                        role: data.job_saved.role || "Unknown Role",
                                        job_description: data.job_saved.job_description || "",
                                        evaluation_score: data.job_saved.score || 0,
                                        evaluation_grade: data.job_saved.grade || "F",
                                        evaluation_summary: data.job_saved.summary || "",
                                        evaluation_advice: data.job_saved.advice || "",
                                        evaluation_criteria: "",
                                        tailored_resume: "",
                                        status: "evaluated",
                                        indeed_url: data.job_saved.indeed_url || "",
                                        apply_url: data.job_saved.apply_url || "",
                                        updated_at: new Date().toISOString()
                                    };
                                    return [...prev, newJob];
                                });
                                setStatusMessage(data.message);
                            }
                        } catch (e: any) {
                            console.error("Failed to parse chunk:", line);
                            if (!line.includes("success") && !line.includes("progress")) {
                                setRawLogs(prev => [...prev, `Parse Error: ${e.message}`]);
                            }
                        }
                    }
                }
            }
        } catch (err: any) {
            setError(err.message || "Failed to evaluate from Indeed");
            setStatusMessage(null);
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className="max-w-4xl mx-auto px-6 py-12 selection:bg-claude-terracotta/20 text-claude-warmSilver">
            <div className="mb-12">
                <h1 className="font-serif text-[52px] font-medium leading-[1.2] text-white">
                    Indeed Job Evaluator
                </h1>
                <p className="font-sans text-[17px] leading-[1.6] text-claude-stoneGray mt-4 max-w-2xl">
                    Fetch the latest Indeed job alert email, extract the job link, scrape the JD, and evaluate against your default resume.
                </p>
            </div>

            {/* Controls */}
            <div className="bg-claude-darkSurface border border-white/5 rounded-2xl p-6 mb-10 shadow-2xl">
                <div className="flex flex-col sm:flex-row gap-4 items-end">
                    <div className="flex-1">
                        <label className="block font-sans text-[14px] font-medium text-claude-oliveGray mb-1">
                            Gmail search query (default: Indeed job/internship alerts)
                        </label>
                        <input
                            type="text"
                            value={query}
                            onChange={(e) => setQuery(e.target.value)}
                            placeholder="e.g., subject:(job OR internship) from:indeed"
                            className="w-full px-4 py-2 bg-claude-nearBlack border border-white/10 rounded-xl font-sans text-[16px] text-claude-warmSilver focus:outline-none focus:ring-2 focus:ring-claude-terracotta focus:border-transparent transition"
                        />
                        <p className="font-sans text-[12px] text-claude-stoneGray/60 mt-1">
                            Uses LLM to extract Indeed link from email, then Scrapling to scrape JD.
                        </p>
                    </div>
                    <button
                        onClick={handleEvaluate}
                        disabled={loading}
                        className="bg-[#c96442] hover:opacity-90 text-[#141413] font-sans text-[16px] font-black uppercase tracking-widest px-6 py-2.5 rounded-xl transition disabled:opacity-50 disabled:cursor-not-allowed shadow-[0px_4px_12px_rgba(201,100,66,0.3)] min-w-[200px] h-[48px] flex items-center justify-center whitespace-nowrap"
                    >
                        {loading ? (
                            <span className="flex items-center gap-2">
                                <svg className="animate-spin h-4 w-4 text-white" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
                                    <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                                    <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                                </svg>
                                Processing...
                            </span>
                        ) : (
                            "Fetch & Evaluate"
                        )}
                    </button>
                </div>
                
                {loading && statusMessage && (
                    <div className="mt-4 pt-4 border-t border-white/5 flex items-start gap-3 overflow-hidden">
                        <div className="flex gap-1 mt-1.5 shrink-0">
                            <div className="w-1.5 h-1.5 bg-claude-terracotta rounded-full animate-bounce [animation-delay:-0.3s]"></div>
                            <div className="w-1.5 h-1.5 bg-claude-terracotta rounded-full animate-bounce [animation-delay:-0.15s]"></div>
                            <div className="w-1.5 h-1.5 bg-claude-terracotta rounded-full animate-bounce"></div>
                        </div>
                        <p className="font-sans text-[14px] text-claude-oliveGray italic break-words min-w-0 flex-1">
                            Current Task: <span className="text-claude-warmSilver not-italic font-medium">{statusMessage}</span>
                        </p>
                    </div>
                )}
            </div>

            {error && (
                <div className="bg-red-500/10 border-l-4 border-red-500 p-4 rounded-lg mb-8">
                    <p className="font-sans text-red-400">{error}</p>
                </div>
            )}

            {/* Raw Email Body */}
            {emailBody && (
                <div className="bg-claude-darkSurface border border-white/5 rounded-2xl p-6 mb-8">
                    <div className="flex justify-between items-center mb-4">
                        <h3 className="font-serif text-[20px] font-medium text-white">
                            Raw email content
                        </h3>
                        <button 
                            onClick={() => copyToClipboard(emailBody)}
                            className="text-[12px] font-sans font-bold uppercase tracking-widest px-3 py-1 bg-white/5 hover:bg-white/10 text-claude-oliveGray hover:text-white rounded-full transition"
                        >
                            {copied ? "Copied!" : "Copy text"}
                        </button>
                    </div>
                    <div className="p-4 bg-claude-nearBlack border border-white/5 rounded-xl font-sans text-[15px] text-claude-stoneGray whitespace-pre-wrap max-h-[400px] overflow-y-auto custom-scrollbar select-text selection:bg-claude-terracotta/30">
                        {emailBody}
                    </div>
                </div>
            )}

            {/* Raw Scraped JD */}
            {jdRaw && (
                <details className="bg-claude-darkSurface border border-white/5 rounded-2xl p-6 mb-8 group">
                    <summary className="font-serif text-[20px] font-medium text-white cursor-pointer list-none flex items-center justify-between">
                        Raw scraped content (click to expand)
                        <span className="text-xs font-sans text-claude-stoneGray group-open:rotate-180 transition-transform">▼</span>
                    </summary>
                    <pre className="mt-4 p-4 bg-black/60 text-claude-stoneGray rounded-xl overflow-x-auto text-[13px] font-mono whitespace-pre-wrap max-h-[400px] select-text custom-scrollbar border border-white/5">
                        {jdRaw}
                    </pre>
                </details>
            )}

            {result && (
                <div className="space-y-8">
                    {/* Email metadata card */}
                    <div className="bg-claude-darkSurface border border-white/5 rounded-2xl p-6">
                        <h3 className="font-serif text-[20px] font-medium text-white mb-3">Email details</h3>
                        <div className="space-y-2 text-sm text-claude-stoneGray">
                            <p><span className="font-medium text-claude-oliveGray">Subject:</span> {result.email_subject || 'N/A'}</p>
                            <p><span className="font-medium text-claude-oliveGray">From:</span> {result.email_sender || 'N/A'}</p>
                            <p><span className="font-medium text-claude-oliveGray">Date:</span> {result.email_date || 'N/A'}</p>
                            {result.indeed_url && (
                                <p className="truncate"><span className="font-medium text-claude-oliveGray">Indeed URL:</span> <a href={result.indeed_url} target="_blank" rel="noopener noreferrer" className="text-claude-terracotta hover:underline">{result.indeed_url}</a></p>
                            )}
                        </div>
                    </div>

                    {/* Score card */}
                    <div className="bg-claude-darkSurface border border-white/5 rounded-2xl p-6 shadow-2xl">
                        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
                            <div>
                                <h2 className="font-serif text-[32px] font-medium leading-[1.2] text-white">
                                    Overall Score: <span className="text-claude-terracotta">{result.evaluation_score}</span>
                                </h2>
                                <p className="font-sans text-[16px] text-claude-oliveGray mt-1">
                                    Grade: <span className="font-bold text-claude-terracotta">{result.evaluation_grade}</span>
                                </p>
                            </div>
                            <div className="bg-claude-nearBlack rounded-xl px-4 py-2 border border-white/5">
                                <p className="font-sans text-[11px] font-black uppercase tracking-[0.1em] text-claude-stoneGray/40">Best match</p>
                                <p className="font-serif text-[20px] font-medium text-claude-warmSilver">{result.winner_name}</p>
                            </div>
                        </div>
                        <div className="mt-6 pt-6 border-t border-white/5">
                            <h3 className="font-serif text-[25px] font-medium text-white mb-2">Summary</h3>
                            <p className="font-sans text-[16px] leading-[1.6] text-claude-stoneGray">{result.evaluation_summary}</p>
                            <div className="mt-4 p-4 bg-claude-terracotta/10 border border-claude-terracotta/20 rounded-xl">
                                <p className="font-sans text-[15px] font-medium text-claude-terracotta">{result.evaluation_advice}</p>
                            </div>
                        </div>
                    </div>

                    {/* Criteria breakdown */}
                    <div className="bg-claude-darkSurface border border-white/5 rounded-2xl p-6">
                        <h3 className="font-serif text-[25px] font-medium text-white mb-4">Evaluation criteria</h3>
                        <div className="space-y-6">
                            {result.evaluation_criteria.map((criterion, idx) => (
                                <div key={idx} className="group">
                                    <div className="flex justify-between items-baseline mb-2">
                                        <span className="font-sans font-medium text-claude-warmSilver group-hover:text-white transition-colors">{criterion.name}</span>
                                        <span className="font-mono text-[13px] text-claude-terracotta font-bold">
                                            {criterion.score}/{criterion.weight}
                                        </span>
                                    </div>
                                    <div className="w-full bg-white/5 rounded-full h-1.5 overflow-hidden">
                                        <div
                                            className="bg-claude-terracotta h-1.5 rounded-full transition-all duration-1000"
                                            style={{ width: `${(criterion.score / criterion.weight) * 100}%` }}
                                        ></div>
                                    </div>
                                    <p className="font-sans text-[13px] text-claude-stoneGray/70 mt-2 italic leading-relaxed">{criterion.reason}</p>
                                </div>
                            ))}
                        </div>
                    </div>

                    {/* Final Filtered JD */}
                    <details className="bg-claude-darkSurface border border-white/5 rounded-2xl p-6 group">
                        <summary className="font-serif text-[20px] font-medium text-white cursor-pointer list-none flex items-center justify-between">
                            Final filtered job description (used for AI)
                            <span className="text-xs font-sans text-claude-stoneGray group-open:rotate-180 transition-transform">▼</span>
                        </summary>
                        <div className="mt-4 p-4 bg-claude-nearBlack border border-white/5 rounded-xl font-sans text-[15px] text-claude-stoneGray whitespace-pre-wrap select-text custom-scrollbar max-h-[400px] overflow-y-auto">
                            {result.job_description}
                        </div>
                    </details>

                    {/* Jobs Added to Tracker */}
                    {jobsAdded.length > 0 && (
                        <div className="space-y-6">
                            <h3 className="font-serif text-[20px] font-medium text-green-400 flex items-center gap-2">
                                <CheckCircle2 className="w-5 h-5" />
                                Jobs Added to Tracker ({jobsAdded.length})
                            </h3>
                            <div className="grid gap-4">
                                {jobsAdded.map((app) => (
                                    <div key={app.id} className="bg-claude-darkSurface border border-white/5 rounded-2xl p-6 hover:border-white/10 transition-all">
                                        <div className="flex justify-between items-start mb-4">
                                            <div className="flex-1 min-w-0">
                                                <h4 className="font-serif text-[18px] font-medium text-white truncate pr-4">{app.role}</h4>
                                                <p className="font-sans text-[14px] text-claude-stoneGray mt-1">{app.company}</p>
                                            </div>
                                            <div className="flex items-center gap-2 shrink-0">
                                                <span className={`px-2 py-1 rounded border text-[11px] font-black ${app.evaluation_grade?.startsWith('A') ? 'text-green-400 bg-green-400/10 border-green-400/20' : app.evaluation_grade?.startsWith('B') ? 'text-blue-400 bg-blue-400/10 border-blue-400/20' : app.evaluation_grade?.startsWith('C') ? 'text-yellow-400 bg-yellow-400/10 border-yellow-400/20' : 'text-red-400 bg-red-400/10 border-red-400/20'}`}>
                                                    {app.evaluation_grade}
                                                </span>
                                            </div>
                                        </div>

                                        <div className="bg-claude-terracotta/5 border border-claude-terracotta/20 rounded-xl p-4 mb-4">
                                            <p className="font-sans text-[13px] text-claude-terracotta italic">{app.evaluation_summary || 'No summary available'}</p>
                                        </div>

                                        <div className="mb-4">
                                            <h5 className="font-sans text-[11px] font-black uppercase tracking-widest text-claude-stoneGray/40 mb-2">Job Description</h5>
                                            <div className="font-sans text-[13px] text-claude-stoneGray/60 max-h-32 overflow-y-auto custom-scrollbar">
                                                {app.job_description?.substring(0, 300)}...
                                            </div>
                                        </div>

                                        <div className="flex flex-wrap items-center gap-3 pt-4 border-t border-white/5">
                                            {app.indeed_url && (
                                                <a
                                                    href={app.indeed_url}
                                                    target="_blank"
                                                    rel="noreferrer"
                                                    className="flex items-center gap-2 px-4 py-2 bg-claude-oliveGray/20 hover:bg-claude-oliveGray/30 text-claude-warmSilver text-[11px] font-black uppercase tracking-widest rounded-lg transition-colors"
                                                >
                                                    <ExternalLink className="w-3.5 h-3.5" />
                                                    View Job
                                                </a>
                                            )}
                                            {app.apply_url && (
                                                <a
                                                    href={app.apply_url}
                                                    target="_blank"
                                                    rel="noreferrer"
                                                    className="flex items-center gap-2 px-4 py-2 bg-claude-terracotta hover:bg-claude-terracotta/80 text-white text-[11px] font-black uppercase tracking-widest rounded-lg transition-colors"
                                                >
                                                    <ExternalLink className="w-3.5 h-3.5" />
                                                    Apply Now
                                                </a>
                                            )}
                                            <a
                                                href="/applications"
                                                className="flex items-center gap-2 px-4 py-2 bg-white/5 hover:bg-white/10 text-claude-stoneGray hover:text-white text-[11px] font-black uppercase tracking-widest rounded-lg transition-colors ml-auto"
                                            >
                                                View in Tracker →
                                            </a>
                                        </div>
                                    </div>
                                ))}
                            </div>
                        </div>
                    )}
                </div>
            )}

            {/* Debug Logs Section */}
            {(rawLogs.length > 0 || error) && (
                <details className="mt-12 bg-claude-nearBlack border border-white/10 rounded-2xl p-6">
                    <summary className="font-sans text-[14px] font-medium text-claude-oliveGray cursor-pointer hover:text-white transition">
                        Technical Debug Logs ({rawLogs.length} chunks)
                    </summary>
                    <div className="mt-4 space-y-2">
                        {rawLogs.map((log, i) => (
                            <pre key={i} className="p-3 bg-black/40 rounded-lg text-[12px] font-mono text-claude-oliveGray overflow-x-auto whitespace-pre-wrap border border-white/5">
                                {log}
                            </pre>
                        ))}
                    </div>
                </details>
            )}
        </div>
    );
}
