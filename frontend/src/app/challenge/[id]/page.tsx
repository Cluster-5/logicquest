import { notFound } from "next/navigation";
import { ChallengeHeader } from "@/components/challenge/ChallengeHeader";
import { ProblemPanel } from "@/components/challenge/ProblemPanel";
import { ChallengeWorkspace } from "@/components/challenge/ChallengeWorkspace";
import { getMockChallenge } from "@/data/mock-challenges";
import { findMapNode, mockUser } from "@/data/mock-game";

// Where "back" can go, by the ?from= value in the URL
const backTargets = {
  map: { href: "/map", label: "Map" },
  practice: { href: "/practice", label: "Practice" },
  dashboard: { href: "/", label: "Dashboard" },
};

interface ChallengePageProps {
  params: Promise<{ id: string }>;
  searchParams: Promise<{ from?: string }>;
}

export default async function ChallengePage({ params, searchParams }: ChallengePageProps) {
  const { id } = await params;
  const { from } = await searchParams;

  const challenge = getMockChallenge(id);
  if (!challenge) notFound();

  // Unknown or missing ?from= → back to the map
  const back =
    from === "practice" || from === "dashboard" ? backTargets[from] : backTargets.map;

  const location = findMapNode(id);
  const breadcrumb = location
    ? `World ${location.world.number} · Level ${location.level.number} · Question ${location.node.order}`
    : "";

  return (
    <>
      <ChallengeHeader breadcrumb={breadcrumb} user={mockUser} back={back} />

      <main className="mx-auto grid max-w-7xl gap-6 p-4 md:p-6 lg:grid-cols-[340px_1fr] lg:items-start">
        <ProblemPanel challenge={challenge} />
        <ChallengeWorkspace challenge={challenge} />
      </main>
    </>
  );
}