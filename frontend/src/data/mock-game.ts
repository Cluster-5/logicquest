import type { Achievement, User, World } from "@/types/game";

export const mockUser: User = {
  id: "u1",
  name: "Rishi",
  xp: 1240,
  level: 7,
  streakDays: 6,
};

export const mockWorlds: World[] = [
  {
    id: "w2",
    number: 2,
    title: "Loops",
    levels: [
      {
        id: "w2-l2",
        number: 2,
        solveToUnlockNext: 7,
        nodes: [
          { challengeId: "count-down",     title: "Count Down",          order: 1,  xpReward: 10, status: "done",    stars: 3 },
          { challengeId: "sum-to-n",       title: "Sum 1 to N",          order: 2,  xpReward: 10, status: "done",    stars: 3 },
          { challengeId: "palindrome",     title: "Palindrome Number",   order: 3,  xpReward: 15, status: "current", stars: 0 },
          { challengeId: "sum-of-digits",  title: "Sum of Digits",       order: 4,  xpReward: 15, status: "locked",  stars: 0 },
          { challengeId: "reverse-number", title: "Reverse a Number",    order: 5,  xpReward: 15, status: "locked",  stars: 0 },
          { challengeId: "count-digits",   title: "Count Digits",        order: 6,  xpReward: 15, status: "locked",  stars: 0 },
          { challengeId: "factorial",      title: "Factorial",           order: 7,  xpReward: 20, status: "locked",  stars: 0 },
          { challengeId: "times-table",    title: "Multiplication Table", order: 8, xpReward: 20, status: "locked",  stars: 0 },
          { challengeId: "fizzbuzz",       title: "FizzBuzz",            order: 9,  xpReward: 20, status: "locked",  stars: 0 },
          { challengeId: "armstrong",      title: "Armstrong Number",    order: 10, xpReward: 25, status: "locked",  stars: 0 },
        ],
      },
    ],
  },
];

// Find where a challenge sits on the map
export function findMapNode(challengeId: string) {
  for (const world of mockWorlds) {
    for (const level of world.levels) {
      const node = level.nodes.find((n) => n.challengeId === challengeId);
      if (node) return { world, level, node };
    }
  }
  return undefined;
}

export const mockAchievements: Achievement[] = [
  { id: "first-steps", name: "First Steps", description: "Solve your first challenge", earnedOn: "2026-12-01" },
  { id: "loop-learner", name: "Loop Learner", description: "Finish 2 loop challenges", earnedOn: "2026-12-05" },
  { id: "bug-hunter", name: "Bug Hunter", description: "Fix a failed submission", earnedOn: "2026-12-07" },
  { id: "no-hints", name: "Solo Solver", description: "Solve 5 challenges without hints" },
  { id: "streak-7", name: "On Fire", description: "Keep a 7-day streak" },
  { id: "visualizer", name: "Code Detective", description: "Watch your code run 10 times" },
  { id: "world-2", name: "Loop Master", description: "Finish every level in World 2" },
  { id: "perfect", name: "Perfectionist", description: "Get 3 stars on 10 challenges" },
];