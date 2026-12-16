// One row of the example table
export interface Example {
  input: string;   // "121"
  output: string;  // "Palindrome"
}

export interface Hint {
  order: number;   // 1, 2, 3
  text: string;
}

export interface Challenge {
  id: string;
  title: string;          // "Palindrome Number"
  topic: string;          // "loops"
  xpReward: number;       // 15
  description: string;
  examples: Example[];
  rules: string[];        // ["No str() or [::-1]. Use % and //."]
  starterCode: string;    // the code shown when the editor opens
  hints: Hint[];
  hintCostPercent: number; // 10
}

// The result of one test after Run / Submit
export interface TestResult {
  id: string;
  passed: boolean;
  hidden: boolean;          // hidden tests don't show their details
  input?: string;           // "121"
  expectedOutput?: string;  // "Palindrome"
  actualOutput?: string;    // "Not Palindrome"
}

export interface SubmissionResult {
  challengeId: string;
  results: TestResult[];
}

// The result of pressing Run once
export interface RunResult {
  stdout: string;    // what print() wrote
  stderr: string;    // error messages, empty if none
  isSample: boolean; // true while the output is faked (no engine yet)
}

export type Difficulty = "easy" | "medium" | "hard";

// A short version of a challenge, for lists (no description, code or hints)
export interface ChallengeSummary {
  id: string;
  title: string;
  topic: string;
  difficulty: Difficulty;
  xpReward: number;
  solved: boolean;
}