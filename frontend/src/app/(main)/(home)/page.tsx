import Link from "next/link";
import { Flame, Star, Trophy } from "lucide-react";
import { Card } from "@/components/ui/Card";
import { ProgressBar } from "@/components/ui/ProgressBar";
import { buttonClasses } from "@/components/ui/Button";
import { WorldHeader } from "@/components/map/WorldHeader";
import { CurrentQuestionCard } from "@/components/map/CurrentQuestionCard";
import { getLevelInfo, XP_PER_LEVEL } from "@/lib/levels";
import { mockUser, mockWorlds } from "@/data/mock-game";

export default  function DashboardPage() {
  // await new Promise((resolve) => setTimeout(resolve, 2000));
  const user = mockUser;
  const world = mockWorlds[0];
  const level = world.levels[0];
  const current = level.nodes.find((n) => n.status === "current");

  // Count every "done" question in every world and level
  const solvedCount = mockWorlds
    .flatMap((w) => w.levels)
    .flatMap((l) => l.nodes)
    .filter((n) => n.status === "done").length;

  const { level: userLevel, xpIntoLevel, xpToNext } = getLevelInfo(user.xp);

  return (
    <main className="mx-auto max-w-5xl space-y-6 p-4 md:p-8">
      <div>
        <p className="text-sm font-bold uppercase tracking-wide">Welcome back</p>
        <h1 className="text-3xl font-bold md:text-4xl">Hi, {user.name}!</h1>
      </div>

      {/* Stats */}
      <div className="grid gap-4 sm:grid-cols-3">
        <Card tone="brand">
          <p className="flex items-center gap-2 text-sm font-bold uppercase">
            <Star className="h-4 w-4 fill-paper" aria-hidden="true" /> Level {userLevel}
          </p>
          <p className="mt-1 text-3xl font-bold">{user.xp.toLocaleString()} XP</p>
          <ProgressBar value={xpIntoLevel} max={XP_PER_LEVEL} tone="sun" className="mt-3" />
          <p className="mt-2 text-sm">
            {xpToNext} XP to Level {userLevel + 1}
          </p>
        </Card>

        <Card>
          <p className="flex items-center gap-2 text-sm font-bold uppercase">
            <Flame className="h-4 w-4 fill-hot" aria-hidden="true" /> Streak
          </p>
          <p className="mt-1 text-3xl font-bold">{user.streakDays} days</p>
          <p className="mt-2 text-sm">Solve one challenge today to keep it going.</p>
        </Card>

        <Card>
          <p className="flex items-center gap-2 text-sm font-bold uppercase">
            <Trophy className="h-4 w-4 fill-sun" aria-hidden="true" /> Solved
          </p>
          <p className="mt-1 text-3xl font-bold">{solvedCount}</p>
          <p className="mt-2 text-sm">challenges across all worlds</p>
        </Card>
      </div>

      {/* Continue + world progress */}
      <div className="grid gap-6 lg:grid-cols-2 lg:items-start">
        {current ? (
          <CurrentQuestionCard node={current} total={level.nodes.length} from="dashboard" />
        ) : (
          <Card>
            <p className="text-xl font-bold">All caught up!</p>
            <p className="mt-1 text-sm">New challenges are on the way.</p>
          </Card>
        )}

        <div className="space-y-4">
          <WorldHeader world={world} level={level} />
          <Link href="/map" className={buttonClasses("white", "w-full")}>
            Open the map →
          </Link>
        </div>
      </div>
    </main>
  );
}