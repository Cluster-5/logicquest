"use client";

import { useState } from "react";
import Link from "next/link";
import { Check } from "lucide-react";
import { Badge } from "@/components/ui/Badge";
import { Card } from "@/components/ui/Card";
import { cn } from "@/lib/cn";
import type { ChallengeSummary, Difficulty } from "@/types/challenge";

const difficultyTone: Record<Difficulty, "success" | "sun" | "danger"> = {
  easy: "success",
  medium: "sun",
  hard: "danger",
};

interface PracticeListProps {
  challenges: ChallengeSummary[];
}

export function PracticeList({ challenges }: PracticeListProps) {
  const [topic, setTopic] = useState("all");
  const [hideSolved, setHideSolved] = useState(false);

  // "all" + every topic, each once
  const topics = ["all", ...new Set(challenges.map((c) => c.topic))];

  const visible = challenges.filter(
    (c) => (topic === "all" || c.topic === topic) && !(hideSolved && c.solved)
  );

  return (
    <div className="space-y-5">
      {/* Filters */}
      <div className="flex flex-wrap items-center gap-2">
        {topics.map((t) => (
          <button
            key={t}
            type="button"
            aria-pressed={topic === t}
            onClick={() => setTopic(t)}
            className={cn(
              "rounded-full border-2 border-ink px-4 py-1.5 text-sm font-bold uppercase tracking-wide transition",
              topic === t ? "bg-ink text-paper" : "bg-paper hover:bg-cream"
            )}
          >
            {t}
          </button>
        ))}
        <label className="ml-auto flex items-center gap-2 text-sm font-bold">
          <input
            type="checkbox"
            checked={hideSolved}
            onChange={(e) => setHideSolved(e.target.checked)}
            className="h-4 w-4 accent-brand"
          />
          Hide solved
        </label>
      </div>

      {/* Results */}
      {visible.length === 0 ? (
        <Card>
          <p className="font-bold">Nothing here</p>
          <p className="text-sm">Try another topic, or show solved challenges.</p>
        </Card>
      ) : (
        <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {visible.map((c) => (
            <li key={c.id}>
              <Link
                href={`/challenge/${c.id}?from=practice`}
                className="block h-full rounded-card transition hover:-translate-y-0.5 focus-visible:outline-none focus-visible:ring-4 focus-visible:ring-brand"
              >
                <Card className="flex h-full flex-col">
                  <div className="flex flex-wrap gap-2">
                    <Badge tone="soft">{c.topic}</Badge>
                    <Badge tone={difficultyTone[c.difficulty]}>{c.difficulty}</Badge>
                  </div>
                  <p className="mt-3 flex-1 text-lg font-bold">{c.title}</p>
                  <div className="mt-3 flex items-center justify-between text-sm font-bold">
                    <span>+{c.xpReward} XP</span>
                    {c.solved && (
                      <span className="flex items-center gap-1 text-success">
                        <Check className="h-4 w-4" strokeWidth={3} aria-hidden="true" />
                        Solved
                      </span>
                    )}
                  </div>
                </Card>
              </Link>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}