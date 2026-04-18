import React from "react"
import { Search, Folder, Users, Plus } from "lucide-react"
import { cn } from "../lib/utils"
import { Button } from "./ui/button"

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
        "flex items-center gap-2.5 px-2 py-1.5 rounded-lg cursor-pointer transition-all duration-200 group",
        isActive ? "bg-secondary text-foreground" : "text-muted-foreground hover:bg-secondary/50 hover:text-foreground"
      )}
    >
      <div className={cn(
        "w-8 h-8 rounded-md flex items-center justify-center bg-background border border-white/5",
        isActive ? "bg-background" : "group-hover:bg-background"
      )}>
        {icon || <Folder className="w-4 h-4 opacity-70" />}
      </div>
      <div className="flex flex-col overflow-hidden">
        <span className="text-[13px] font-semibold truncate leading-tight tracking-tight">{title}</span>
        <span className="text-[9px] font-bold opacity-30 uppercase tracking-[0.05em]">{date}</span>
      </div>
    </div>
  )
}

export function Sidebar() {
  return (
    <aside className="w-64 h-screen bg-[#09090b] border-r border-white/5 flex flex-col p-3 space-y-5">
      <div className="flex items-center gap-2 px-1">
        <div className="w-7 h-7 rounded-lg bg-primary flex items-center justify-center font-black text-primary-foreground text-sm">
          A
        </div>
        <span className="font-bold text-base tracking-tighter">Apply-Ease</span>
        <span className="text-[9px] bg-secondary/50 px-1.5 py-0.5 rounded-md text-muted-foreground/50 border border-white/5 ml-auto uppercase font-black tracking-widest">Alpha</span>
      </div>

      <div className="bg-secondary/30 p-0.5 rounded-lg flex">
        <Button variant="secondary" className="flex-1 rounded-[6px] h-7 text-[10px] font-bold gap-1.5" size="sm">
          <Folder className="w-3 h-3" />
          Evaluations
        </Button>
        <Button variant="ghost" className="flex-1 rounded-[6px] h-7 text-[10px] font-bold gap-1.5 text-muted-foreground hover:text-foreground" size="sm">
          <Users className="w-3 h-3" />
          Shared
        </Button>
      </div>

      <div className="relative group">
        <Search className="absolute left-2.5 top-1/2 -translate-y-1/2 w-3.5 h-3.5 text-muted-foreground/40 group-focus-within:text-primary transition-colors" />
        <input 
          type="text" 
          placeholder="Search..." 
          className="w-full bg-secondary/30 border border-white/5 rounded-lg py-1.5 pl-8 pr-3 text-[11px] font-medium placeholder:text-muted-foreground/20 focus:outline-none focus:ring-1 focus:ring-primary/30 transition-all"
        />
      </div>

      <div className="flex-1 overflow-y-auto space-y-5 custom-scrollbar pr-1">
        <div className="space-y-1">
          <h3 className="text-[9px] font-black text-muted-foreground/40 uppercase tracking-[0.15em] px-2 mb-2">Last 30 days</h3>
          <SidebarItem title="Senior React Developer" date="Apr 18, 2026" isActive />
          <SidebarItem title="Product Manager Lead" date="Apr 15, 2026" />
        </div>

        <div className="space-y-1">
          <h3 className="text-[9px] font-black text-muted-foreground/40 uppercase tracking-[0.15em] px-2 mb-2">This Year</h3>
          <SidebarItem title="Backend Engineer (Python)" date="Mar 7, 2026" />
          <SidebarItem title="Frontend Architect" date="Feb 24, 2026" />
          <SidebarItem title="Data Scientist Role" date="Feb 2, 2026" />
        </div>
      </div>
      
      <div className="pt-3 border-t border-white/5">
        <Button variant="outline" className="w-full rounded-lg gap-2 h-9 border-white/5 hover:bg-secondary/50 text-[11px] font-bold opacity-70 hover:opacity-100 transition-all">
          <Plus className="w-3.5 h-3.5" />
          New Evaluation
        </Button>
      </div>
    </aside>
  )
}
