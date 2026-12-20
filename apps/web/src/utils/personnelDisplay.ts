/**
 * Shared helper for rendering a personnel display name with rank attached,
 * matching the desktop client's `utils/personnel_display.py` formatting so
 * both clients show "<rank> <name>" (e.g. "Capt Jane Smith") consistently.
 */
export function formatNameWithRank(name: string | null | undefined, rank: string | null | undefined): string {
  const cleanName = (name ?? "").trim();
  const cleanRank = (rank ?? "").trim();
  if (!cleanRank) return cleanName;
  if (!cleanName) return cleanRank;
  if (cleanName.toLowerCase().startsWith(`${cleanRank.toLowerCase()} `)) return cleanName;
  return `${cleanRank} ${cleanName}`;
}
