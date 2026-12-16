import type { Challenge, ChallengeSummary, RunResult, SubmissionResult } from "@/types/challenge";

export const mockChallenges: Challenge[] = [
  {
    id: "palindrome",
    title: "Palindrome Number",
    topic: "loops",
    xpReward: 15,
    description:
      "Read a number n. If it reads the same backwards, print Palindrome. Otherwise print Not Palindrome.",
    examples: [
      { input: "121", output: "Palindrome" },
      { input: "123", output: "Not Palindrome" },
    ],
    rules: ["No str() or [::-1]. Use % and //."],
    starterCode: `n = int(input())

# write your code here
`,
    hints: [
      { order: 1, text: "When the loop ends, what is n? Look at the line where you compare rev." },
      { order: 2, text: "The loop changes n until it becomes 0. Save a copy of n before the loop starts." },
      { order: 3, text: "Write original = n before the loop, then compare rev == original." },
    ],
    hintCostPercent: 10,
  },
];

// A fake result: what the backend might return after Submit
export const mockSubmissionResult: SubmissionResult = {
  challengeId: "palindrome",
  results: [
    { id: "t1", passed: false, hidden: false, input: "121", expectedOutput: "Palindrome", actualOutput: "Not Palindrome" },
    { id: "t2", passed: true,  hidden: false, input: "123", expectedOutput: "Not Palindrome", actualOutput: "Not Palindrome" },
    { id: "t3", passed: true,  hidden: true },
    { id: "t4", passed: false, hidden: true },
    { id: "t5", passed: false, hidden: true },
  ],
};

// A fake result where every test passes
export const mockPassingResult: SubmissionResult = {
  challengeId: "palindrome",
  results: [
    { id: "t1", passed: true, hidden: false, input: "121", expectedOutput: "Palindrome", actualOutput: "Palindrome" },
    { id: "t2", passed: true, hidden: false, input: "123", expectedOutput: "Not Palindrome", actualOutput: "Not Palindrome" },
    { id: "t3", passed: true, hidden: true },
    { id: "t4", passed: true, hidden: true },
    { id: "t5", passed: true, hidden: true },
  ],
};

// Find one challenge by its id (undefined if it doesn't exist)
export function getMockChallenge(id: string): Challenge | undefined {
  return mockChallenges.find((c) => c.id === id);
}

// TEMPORARY: pretends to run Python until the Execution Engine exists
export function mockRun(code: string, input: string): RunResult {
  if (input.trim() === "") {
    return {
      stdout: "",
      stderr: "ValueError: invalid literal for int() with base 10: ''",
      isSample: true,
    };
  }

  const digits = input.trim();
  const reallyPalindrome = digits === digits.split("").reverse().join("");
  const looksFixed = code.includes("original");

  // The buggy code always prints "Not Palindrome"; the fixed code gets it right
  const answer = looksFixed && reallyPalindrome ? "Palindrome" : "Not Palindrome";
  return { stdout: answer, stderr: "", isSample: true };
}

export const mockPracticeList: ChallengeSummary[] = [
  { id: "count-down", title: "Count Down", topic: "loops", difficulty: "easy", xpReward: 10, solved: true },
  { id: "sum-to-n", title: "Sum 1 to N", topic: "loops", difficulty: "easy", xpReward: 10, solved: true },
  { id: "palindrome", title: "Palindrome Number", topic: "loops", difficulty: "medium", xpReward: 15, solved: false },
  { id: "even-odd", title: "Even or Odd", topic: "conditions", difficulty: "easy", xpReward: 10, solved: true },
  { id: "leap-year", title: "Leap Year", topic: "conditions", difficulty: "medium", xpReward: 15, solved: false },
  { id: "vowel-count", title: "Count the Vowels", topic: "strings", difficulty: "easy", xpReward: 10, solved: false },
  { id: "fizzbuzz", title: "FizzBuzz", topic: "loops", difficulty: "medium", xpReward: 20, solved: false },
  { id: "armstrong", title: "Armstrong Number", topic: "loops", difficulty: "hard", xpReward: 25, solved: false },
];