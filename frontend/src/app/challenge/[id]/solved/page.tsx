import Link from "next/link";
import { notFound } from "next/navigation";
import { Star, X } from "lucide-react";
import { Card } from "@/components/ui/Card";
import { Button, buttonClasses } from "@/components/ui/Button";
import { ProgressBar } from "@/components/ui/ProgressBar";
import { RobotIcon } from "@/components/ui/RobotIcon";
import { cn } from "@/lib/cn";
import { calculateReward } from "@/lib/rewards";
import { getMockChallenge } from "@/data/mock-challenges";
import { findMapNode, mockUser } from "@/data/mock-game";
import { getLevelInfo, XP_PER_LEVEL } from "@/lib/levels";

interface SolvedPageProps {
  params: Promise<{ id: string }>;
  searchParams: Promise<{ hints?: string }>;
}

export default async function SolvedPage({ params, searchParams }: SolvedPageProps) {
  const { id } = await params;
  const { hints } = await searchParams;

  const challenge = getMockChallenge(id);
  if (!challenge) notFound();

  // Never trust the URL: keep hints between 0 and the number of hints
  const hintsUsed = Math.min(challenge.hints.length, Math.max(0, Number(hints) || 0));
  const reward = calculateReward(challenge.xpReward, hintsUsed, challenge.hintCostPercent);

  const newXp = mockUser.xp + reward.xpEarned;
  const { level, xpIntoLevel } = getLevelInfo(newXp);

  // The next question on the map
  const location = findMapNode(id);
  const nextNode = location?.level.nodes.find((n) => n.order === location.node.order + 1);

  // MOCK: these will come from the Gamification Service
  const streakDays = mockUser.streakDays + 1;
  const newBadge = { name: "Bug Hunter", description: "Fixed a failed submit" };

  return (
    <main className="mx-auto max-w-xl space-y-5 p-4 md:p-8">
      <Link
        href="/map"
        aria-label="Close and go to the map"
        className={buttonClasses("white", "h-12 w-12 p-0")}
      >
        <X className="h-6 w-6" strokeWidth={3} aria-hidden="true" />
      </Link>

      {/* SOLVED! */}
      <Card className="text-center">
        <span className="mx-auto flex h-16 w-16 items-center justify-center rounded-2xl border-2 border-ink bg-brand text-paper">
          <RobotIcon className="h-10 w-10" />
        </span>
        <h1 className="mt-4 text-5xl font-bold">SOLVED!</h1>
        <p className="mt-1 font-medium">{challenge.title}</p>

        <div className="mt-4 flex justify-center gap-2" aria-label={`${reward.stars} of 3 stars`}>
          {[1, 2, 3].map((s) => (
            <Star
              key={s}
              aria-hidden="true"
              strokeWidth={2}
              className={cn("h-10 w-10 stroke-ink", s <= reward.stars ? "fill-sun" : "fill-paper")}
            />
          ))}
        </div>

        <p className="mt-3 text-sm">
          {hintsUsed === 0
            ? "No hints used. Perfect!"
            : `${hintsUsed} hint${hintsUsed > 1 ? "s" : ""} used · solve with no hints for 3 stars`}
        </p>
      </Card>

      {/* XP */}
      <Card tone="brand">
        <div className="flex items-baseline justify-between gap-2">
          <p className="text-4xl font-bold">+{reward.xpEarned} XP</p>
          {reward.hintPenalty > 0 && (
            <p className="text-sm">
              {reward.baseXp} − {reward.hintPenalty} for hints
            </p>
          )}
        </div>
        <ProgressBar value={xpIntoLevel} max={XP_PER_LEVEL} tone="sun" className="mt-4" />
        <p className="mt-2 text-sm font-bold">
          Level {level} · {newXp.toLocaleString()} XP
        </p>
      </Card>

      {/* Streak + badge */}
      <div className="grid grid-cols-2 gap-4">
        <Card className="p-4">
          <p className="text-2xl font-bold">{streakDays} days</p>
          <p className="mt-1 text-sm">Streak! Keep it going tomorrow.</p>
        </Card>
        <Card tone="hot" className="p-4">
          <p className="text-xs font-bold uppercase tracking-wide">New badge</p>
          <p className="text-xl font-bold">{newBadge.name}</p>
          <p className="text-sm">{newBadge.description}</p>
        </Card>
      </div>

      {/* What next */}
      {nextNode && (
        <Link
          href={`/challenge/${nextNode.challengeId}`}
          className={buttonClasses("pink", "w-full py-4 text-lg")}
        >
          Next: {nextNode.title} →
        </Link>
      )}
      <Button variant="white" className="w-full" disabled title="Coming soon">
        See a clean solution
      </Button>
    </main>
  );
}