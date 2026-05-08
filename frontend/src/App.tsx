import React from "react"
import { Routes, Route } from "react-router-dom"
import { Sidebar } from "./components/Sidebar"
import { EvaluationsPage } from "./EvaluationsPage"
import { ResumesPage } from "./ResumesPage"
import { ProfilePage } from "./ProfilePage"
import ApplicationsPage from "./ApplicationsPage"
import GmailEvaluationPage from "./components/GmailEvaluationPage";
import IndeedEvaluationPage from "./components/IndeedEvaluationPage";

export default function App() {
  return (
    <div className="flex bg-claude-nearBlack text-claude-warmSilver h-screen overflow-hidden selection:bg-claude-terracotta/30 antialiased font-sans">
      <Sidebar />

      <main className="flex-1 h-screen overflow-y-auto dot-grid relative flex flex-col items-center custom-scrollbar">
        {/* Header toolbar */}
        <header className="w-full h-16 flex items-center justify-end px-8 sticky top-0 z-20 bg-gradient-to-b from-claude-nearBlack via-claude-nearBlack/80 to-transparent">
          <nav className="flex items-center gap-6">
            {/* Profile removed */}
          </nav>
        </header>

        <Routes>
          <Route path="/" element={<EvaluationsPage />} />
          <Route path="/resumes" element={<ResumesPage />} />
          <Route path="/profile" element={<ProfilePage />} />
          <Route path="/applications" element={<ApplicationsPage />} />
          <Route path="/gmail-evaluate" element={<GmailEvaluationPage />} />
          <Route path="/indeed-evaluate" element={<IndeedEvaluationPage />} />

        </Routes>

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

