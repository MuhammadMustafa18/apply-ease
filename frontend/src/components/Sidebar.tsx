import React from "react"
import { Search, Folder, Users, Plus, FileText, LayoutDashboard, User } from "lucide-react"
import { cn } from "../lib/utils"
import { Button } from "./ui/button"
import { NavLink } from "react-router-dom"

interface SidebarItemProps {
  title: string
  date: string
  icon?: React.ReactNode
  isActive?: boolean
}

function SidebarItem({ title, date, icon, isActive }: SidebarItemProps) {
  return (
    <div
      className={cn(
        "flex items-center gap-2.5 px-2 py-1.5 rounded-claude-md cursor-pointer transition-all duration-200 group",
        isActive ? "bg-claude-darkSurface text-claude-warmSilver" : "text-claude-stoneGray hover:bg-claude-darkSurface/50 hover:text-claude-warmSilver"
      )}
    >
      <div className={cn(
        "w-8 h-8 rounded-claude-sm flex items-center justify-center bg-claude-nearBlack border border-white/5",
        isActive ? "bg-claude-nearBlack" : "group-hover:bg-claude-nearBlack"
      )}>
        {icon || <FileText className="w-4 h-4 opacity-70" />}
      </div>
      <div className="flex flex-col overflow-hidden">
        <span className="text-[13px] font-medium truncate leading-tight tracking-tight font-sans">{title}</span>
        <span className="text-[9px] font-bold opacity-30 uppercase tracking-[0.05em] font-sans">{date}</span>
      </div>
    </div>
  )
}

export function Sidebar() {
  return (
    <aside className="w-60 h-[calc(100vh-1.5rem)] m-3 rounded-claude-xl bg-claude-darkSurface border border-white/5 shadow-[0_0_0_1px_rgba(255,255,255,0.05),0_8px_32px_rgba(0,0,0,0.4)] flex flex-col p-3 space-y-6">

      <div className="flex items-center gap-2.5 px-2 mb-1">
        <div className="w-7 h-7 rounded-claude-md bg-claude-terracotta flex items-center justify-center shadow-lg">
          <Folder className="w-3.5 h-3.5 text-white" />
        </div>
        <span className="text-base font-medium tracking-tight text-claude-warmSilver font-serif">Apply-Ease</span>
      </div>

      {/* Primary Navigation */}
      <div className="space-y-1">
        <NavLink to="/">
          {({ isActive }) => (
            <Button
              variant="ghost"
              className={cn(
                "w-full justify-start rounded-claude-lg h-9 text-[10px] font-black uppercase tracking-widest gap-2.5 px-3 transition-all duration-300",
                isActive ? "bg-white text-claude-nearBlack shadow-lg" : "text-claude-oliveGray hover:bg-white/5 hover:text-claude-warmSilver"
              )}
            >
              <LayoutDashboard className="w-3.5 h-3.5" />
              Evaluations
            </Button>
          )}
        </NavLink>
        <NavLink to="/resumes" target="_blank">
          {({ isActive }) => (
            <Button
              variant="ghost"
              className={cn(
                "w-full justify-start rounded-claude-lg h-9 text-[10px] font-black uppercase tracking-widest gap-2.5 px-3 transition-all duration-300",
                isActive ? "bg-white text-claude-nearBlack shadow-lg" : "text-claude-oliveGray hover:bg-white/5 hover:text-claude-warmSilver"
              )}
            >
              <FileText className="w-3.5 h-3.5" />
              Resumes
            </Button>
          )}
        </NavLink>
        <NavLink to="/profile">
          {({ isActive }) => (
            <Button
              variant="ghost"
              className={cn(
                "w-full justify-start rounded-claude-lg h-9 text-[10px] font-black uppercase tracking-widest gap-2.5 px-3 transition-all duration-300",
                isActive ? "bg-white text-claude-nearBlack shadow-lg" : "text-claude-oliveGray hover:bg-white/5 hover:text-claude-warmSilver"
              )}
            >
              <User className="w-3.5 h-3.5" />
              profile.md
            </Button>
          )}
        </NavLink>
        <NavLink to="/gmail-evaluate">
          {({ isActive }) => (
            <Button
              variant="ghost"
              className={cn(
                "w-full justify-start rounded-claude-lg h-9 text-[10px] font-black uppercase tracking-widest gap-2.5 px-3 transition-all duration-300",
                isActive ? "bg-white text-claude-nearBlack shadow-lg" : "text-claude-oliveGray hover:bg-white/5 hover:text-claude-warmSilver"
              )}
            >
              <User className="w-3.5 h-3.5" />
              Gmail Evaluate
            </Button>
          )}
        </NavLink>
        <NavLink to="/indeed-evaluate">
          {({ isActive }) => (
            <Button
              variant="ghost"
              className={cn(
                "w-full justify-start rounded-claude-lg h-9 text-[10px] font-black uppercase tracking-widest gap-2.5 px-3 transition-all duration-300",
                isActive ? "bg-white text-claude-nearBlack shadow-lg" : "text-claude-oliveGray hover:bg-white/5 hover:text-claude-warmSilver"
              )}
            >
              <User className="w-3.5 h-3.5" />
              Indeed Evaluate
            </Button>
          )}
        </NavLink>
      </div>

      <div className="relative group px-0.5">
        <Search className="absolute left-3.5 top-1/2 -translate-y-1/2 w-3.5 h-3.5 text-claude-stoneGray/40 group-focus-within:text-claude-terracotta transition-colors" />
        <input
          type="text"
          placeholder="Search..."
          className="w-full bg-claude-nearBlack/50 border border-white/5 rounded-claude-lg py-1.5 pl-9 pr-3 text-[11px] font-medium placeholder:text-claude-stoneGray/20 focus:outline-none focus:ring-1 focus:ring-claude-terracotta/40 transition-all font-sans shadow-inner"
        />
      </div>

      {/* History - Bottom Aligned */}
      <div className="flex-1 overflow-y-auto space-y-5 custom-scrollbar pr-1 flex flex-col justify-end">
        <div className="mt-auto space-y-5">
          <div className="space-y-1.5">
            <h3 className="text-[9px] font-black text-claude-stoneGray/60 uppercase tracking-[0.2em] px-2.5 font-sans">Recent</h3>
            <SidebarItem title="Senior React Developer" date="Apr 18, 2026" isActive />
            <SidebarItem title="Product Manager Lead" date="Apr 15, 2026" />
          </div>

          <div className="space-y-1.5">
            <h3 className="text-[9px] font-black text-claude-stoneGray/60 uppercase tracking-[0.2em] px-2.5 font-sans">Library</h3>
            <SidebarItem title="Backend Engineer (Python)" date="Mar 7, 2026" />
          </div>
        </div>
      </div>

      <div className="pt-3 border-t border-white/5">
        <Button className="w-full rounded-claude-lg gap-2 h-9 bg-claude-terracotta hover:bg-claude-terracotta/90 text-white text-[10px] font-black uppercase tracking-widest shadow-[0_4px_12px_rgba(201,100,66,0.3)] hover:scale-[1.02] active:scale-95 transition-all">
          <Plus className="w-3.5 h-3.5" />
          New Evaluation
        </Button>
      </div>
    </aside>
  )
}



