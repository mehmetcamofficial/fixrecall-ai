"use client";
import{useEffect,useState}from"react";
type Theme="light"|"dark";
export function ThemeToggle(){const[theme,setTheme]=useState<Theme>("light");useEffect(()=>{setTheme(document.documentElement.dataset.theme as Theme||"light")},[]);function toggle(){const next=theme==="light"?"dark":"light";setTheme(next);document.documentElement.dataset.theme=next;localStorage.setItem("fixrecall-theme",next)}return <button onClick={toggle} className="grid h-9 w-9 place-items-center rounded-xl border" style={{borderColor:"var(--line)",background:"var(--surface)"}} aria-label={`Switch to ${theme==="light"?"dark":"light"} mode`} title={`Switch to ${theme==="light"?"dark":"light"} mode`}>{theme==="light"?"☾":"☀"}</button>}
