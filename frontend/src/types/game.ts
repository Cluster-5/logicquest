// Where a question is on the map
export type NodeStatus = "done" | "current" | "locked";

// A question can earn 0 to 3 stars
export type Stars = 0 | 1 | 2 | 3;

export interface User {
  id: string;
  name: string;
  xp: number;          // 1240
  level: number;       // 7
  streakDays: number;  // 6
}

// One circle on the map
export interface MapNode {
  challengeId: string; // which challenge it opens
  title: string;       // "Palindrome Number"
  order: number;       // 3 (its position: Question 3)
  xpReward: number;    // 15
  status: NodeStatus;
  stars: Stars;
}

export interface Level {
  id: string;
  number: number;             // 2
  nodes: MapNode[];           // the questions in this level
  solveToUnlockNext: number;  // 7
}

export interface World {
  id: string;
  number: number;   // 2
  title: string;    // "Loops"
  levels: Level[];
}

// A badge a student can earn
export interface Achievement {
  id: string;
  name: string;          // "Bug Hunter"
  description: string;   // how to earn it
  earnedOn?: string;     // "2026-12-07" (ISO date); missing = not earned yet
}