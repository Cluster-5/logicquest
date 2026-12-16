import { WorldHeader } from "@/components/map/WorldHeader";
import { LevelPath } from "@/components/map/LevelPath";
import { CurrentQuestionCard } from "@/components/map/CurrentQuestionCard";
import { mockWorlds } from "@/data/mock-game";

export default function MapPage() {
  // await new Promise((resolve) => setTimeout(resolve, 2000));
  const world = mockWorlds[0];
  const level = world.levels[0];
  const current = level.nodes.find((n) => n.status === "current");

  return (
    <main className="p-4 md:p-8">
      <div className="mx-auto grid max-w-5xl gap-8 lg:grid-cols-[360px_1fr] lg:items-start">
        {/* Side panel: on top for phones, left column for desktop */}
        <aside className="space-y-6 lg:sticky lg:top-24">
          <WorldHeader world={world} level={level} />
          {current && (
            <div className="hidden lg:block">
              <CurrentQuestionCard node={current} total={level.nodes.length} />
            </div>
          )}
        </aside>

        <LevelPath nodes={level.nodes} />
      </div>
    </main>
  );
}