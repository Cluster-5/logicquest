import type { ReactNode } from "react";
import { cn } from "@/lib/cn";

// One grey pulsing placeholder shape
export function Skeleton({ className }: { className?: string }) {
  return (
    <div
      aria-hidden="true"
      className={cn("animate-pulse border-2 border-ink/10 bg-paper/60", className)}
    />
  );
}

// A grey bar for headings and text
export function SkeletonText({ className }: { className?: string }) {
  return <div aria-hidden="true" className={cn("animate-pulse rounded-lg bg-ink/10", className)} />;
}

// Wraps a skeleton page and tells screen readers it is loading
export function SkeletonPage({ children, className }: { children: ReactNode; className?: string }) {
  return (
    <main aria-busy="true" className={cn("mx-auto max-w-5xl space-y-6 p-4 md:p-8", className)}>
      <p className="sr-only">Loading…</p>
      {children}
    </main>
  );
}