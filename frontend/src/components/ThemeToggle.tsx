"use client";
import { useSyncExternalStore } from "react";
import { Moon, Sun } from "lucide-react";
import { choose, current, watch } from "@/lib/theme";
import { Button } from "./ui/button";

export function ThemeToggle() {
  const theme = useSyncExternalStore(watch, current, () => "dark" as const);
  const next = theme === "dark" ? "light" : "dark";
  return (
    <Button
      variant="ghost"
      className="theme-toggle"
      aria-label={next === "light" ? "Light mode" : "Dark mode"}
      onClick={() => choose(next)}
    >
      {next === "light" ? <Sun /> : <Moon />}
    </Button>
  );
}
