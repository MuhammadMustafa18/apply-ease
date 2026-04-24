// src/IndeedEvaluationPage.tsx
import React, { useState } from "react";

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

export default function IndeedEvaluationPage() {
    const [loading, setLoading] = useState(false);
    const [result, setResult] = useState<EvaluationResponse | null>(null);
    const [error, setError] = useState<string | null>(null);
    const [query, setQuery] = useState("subject:(job OR internship) from:indeed");

    const handleEvaluate = async () => {
        setLoading(true);
        setError(null);
        setResult(null);
        try {
            const url = new URL("http://localhost:8000/evaluate-from-indeed");
            if (query) url.searchParams.append("query", query);
            const response = await fetch(url.toString(), {
                method: "POST",
                headers: { "accept": "application/json" },
            });
            if (!response.ok) {
                const text = await response.text();
                throw new Error(`Server error: ${response.status} - ${text}`);
            }
            const data = await response.json();
            if (data.status === "error") throw new Error(data.message);
            setResult(data);
        } catch (err: any) {
            setError(err.message || "Failed to evaluate from Indeed");
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className="max-w-4xl mx-auto px-6 py-12">
            <div className="mb-12">
                <h1 className="font-serif text-[52px] font-medium leading-[1.2] text-[#141413]">
                    Indeed Job Evaluator
                </h1>
                <p className="font-sans text-[17px] leading-[1.6] text-[#5e5d59] mt-4 max-w-2xl">
                    Fetch the latest Indeed job alert email, extract the job link, scrape the JD, and evaluate against your default resume.
                </p>
            </div>

            {/* Controls */}
            <div className="bg-[#faf9f5] border border-[#f0eee6] rounded-2xl p-6 mb-10 shadow-[0px_4px_24px_rgba(0,0,0,0.05)]">
                <div className="flex flex-col sm:flex-row gap-4 items-end">
                    <div className="flex-1">
                        <label className="block font-sans text-[14px] font-medium text-[#4d4c48] mb-1">
                            Gmail search query (default: Indeed job/internship alerts)
                        </label>
                        <input
                            type="text"
                            value={query}
                            onChange={(e) => setQuery(e.target.value)}
                            placeholder="e.g., subject:(job OR internship) from:indeed"
                            className="w-full px-4 py-2 bg-white border border-[#e8e6dc] rounded-xl font-sans text-[16px] text-[#141413] focus:outline-none focus:ring-2 focus:ring-[#3898ec] focus:border-transparent transition"
                        />
                        <p className="font-sans text-[12px] text-[#87867f] mt-1">
                            Uses LLM to extract Indeed link from email, then Firecrawl to scrape JD.
                        </p>
                    </div>
                    <button
                        onClick={handleEvaluate}
                        disabled={loading}
                        className="bg-[#c96442] hover:bg-[#d97757] text-[#faf9f5] font-sans text-[16px] font-medium px-6 py-2.5 rounded-xl transition disabled:opacity-50 disabled:cursor-not-allowed shadow-[0px_0px_0px_1px_#c96442]"
                    >
                        {loading ? (
                            <span className="flex items-center gap-2">
                                <svg className="animate-spin h-4 w-4 text-white" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
                                    <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                                    <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                                </svg>
                                Fetching, scraping & evaluating...
                            </span>
                        ) : (
                            "Fetch latest Indeed job & evaluate"
                        )}
                    </button>
                </div>
            </div>

            {error && (
                <div className="bg-[#b53333]/10 border-l-4 border-[#b53333] p-4 rounded-lg mb-8">
                    <p className="font-sans text-[#b53333]">{error}</p>
                </div>
            )}

            {result && (
                <div className="space-y-8">
                    {/* Email metadata card */}
                    <div className="bg-[#faf9f5] border border-[#f0eee6] rounded-2xl p-6">
                        <h3 className="font-serif text-[20px] font-medium text-[#141413] mb-3">Email details</h3>
                        <div className="space-y-2 text-sm">
                            <p><span className="font-medium">Subject:</span> {result.email_subject || 'N/A'}</p>
                            <p><span className="font-medium">From:</span> {result.email_sender || 'N/A'}</p>
                            <p><span className="font-medium">Date:</span> {result.email_date || 'N/A'}</p>
                            {result.indeed_url && (
                                <p className="truncate"><span className="font-medium">Indeed URL:</span> <a href={result.indeed_url} target="_blank" rel="noopener noreferrer" className="text-[#c96442] hover:underline">{result.indeed_url}</a></p>
                            )}
                        </div>
                    </div>

                    {/* Score card */}
                    <div className="bg-[#faf9f5] border border-[#f0eee6] rounded-2xl p-6 shadow-sm">
                        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
                            <div>
                                <h2 className="font-serif text-[32px] font-medium leading-[1.2] text-[#141413]">
                                    Overall Score: <span className="text-[#c96442]">{result.evaluation_score}</span>
                                </h2>
                                <p className="font-sans text-[16px] text-[#5e5d59] mt-1">
                                    Grade: <span className="font-semibold">{result.evaluation_grade}</span>
                                </p>
                            </div>
                            <div className="bg-white rounded-xl px-4 py-2 border border-[#e8e6dc]">
                                <p className="font-sans text-[14px] text-[#87867f]">Best match</p>
                                <p className="font-serif text-[20px] font-medium text-[#141413]">{result.winner_name}</p>
                            </div>
                        </div>
                        <div className="mt-6 pt-6 border-t border-[#f0eee6]">
                            <h3 className="font-serif text-[25px] font-medium text-[#141413] mb-2">Summary</h3>
                            <p className="font-sans text-[16px] leading-[1.6] text-[#4d4c48]">{result.evaluation_summary}</p>
                            <p className="font-sans text-[15px] text-[#c96442] mt-3">{result.evaluation_advice}</p>
                        </div>
                    </div>

                    {/* Criteria breakdown */}
                    <div className="bg-[#faf9f5] border border-[#f0eee6] rounded-2xl p-6">
                        <h3 className="font-serif text-[25px] font-medium text-[#141413] mb-4">Evaluation criteria</h3>
                        <div className="space-y-4">
                            {result.evaluation_criteria.map((criterion, idx) => (
                                <div key={idx} className="border-b border-[#f0eee6] pb-3 last:border-0">
                                    <div className="flex justify-between items-baseline flex-wrap gap-2">
                                        <span className="font-sans font-medium text-[#141413]">{criterion.name}</span>
                                        <span className="font-sans text-[#c96442] font-semibold">
                                            Score: {criterion.score}/{criterion.weight}
                                        </span>
                                    </div>
                                    <div className="w-full bg-[#e8e6dc] rounded-full h-1.5 mt-1">
                                        <div
                                            className="bg-[#c96442] h-1.5 rounded-full"
                                            style={{ width: `${(criterion.score / criterion.weight) * 100}%` }}
                                        ></div>
                                    </div>
                                    <p className="font-sans text-[14px] text-[#5e5d59] mt-1">{criterion.reason}</p>
                                </div>
                            ))}
                        </div>
                    </div>

                    {/* Suggested resumes */}
                    {result.suggested_resumes && result.suggested_resumes.length > 0 && (
                        <div className="bg-[#faf9f5] border border-[#f0eee6] rounded-2xl p-6">
                            <h3 className="font-serif text-[25px] font-medium text-[#141413] mb-3">Suggested resumes</h3>
                            <div className="flex flex-wrap gap-2">
                                {result.suggested_resumes.map((resume) => (
                                    <span
                                        key={resume.id}
                                        className="bg-white border border-[#e8e6dc] rounded-full px-3 py-1 font-sans text-[14px] text-[#4d4c48]"
                                    >
                                        {resume.name}
                                    </span>
                                ))}
                            </div>
                        </div>
                    )}

                    {/* Raw scraped JD (collapsible) */}
                    <details className="bg-[#faf9f5] border border-[#f0eee6] rounded-2xl p-6">
                        <summary className="font-serif text-[20px] font-medium text-[#141413] cursor-pointer">
                            Scraped job description (click to expand)
                        </summary>
                        <pre className="mt-4 p-3 bg-[#141413] text-[#b0aea5] rounded-xl overflow-x-auto text-sm font-mono whitespace-pre-wrap">
                            {typeof result.job_description === 'string'
                                ? result.job_description.substring(0, 3000)
                                : JSON.stringify(result.job_description, null, 2).substring(0, 3000)}
                            {((typeof result.job_description === 'string' ? result.job_description.length : JSON.stringify(result.job_description).length) > 3000) && '…'}
                        </pre>
                    </details>
                </div>
            )}
        </div>
    );
}