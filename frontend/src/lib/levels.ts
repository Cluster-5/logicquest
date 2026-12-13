export const XP_PER_LEVEL = 200;

export function getLevelInfo(xp: number) {
  const xpIntoLevel = xp % XP_PER_LEVEL;
  return {
    level: Math.floor(xp / XP_PER_LEVEL) + 1,
    xpIntoLevel,                          // progress inside this level
    xpToNext: XP_PER_LEVEL - xpIntoLevel, // how much is left
  };
}