/**
 * Shared helper for rendering a personnel display name with rank attached,
 * matching the desktop client's `utils/personnel_display.py` formatting so
 * both clients show "<rank> <name>" (e.g. "Capt Jane Smith") consistently.
 */

// Some existing personnel records still store the old "<code> - <name>"
// combo (e.g. "CPT - Captain") from before the rank catalog's short display
// was enforced everywhere. Collapse that down to just the short code so a
// stale/unmigrated record never renders the long form.
const CODE_NAME_PATTERN = /^(\S+)\s+-\s+.+$/;

function shortenRank(rank: string): string {
  const match = CODE_NAME_PATTERN.exec(rank);
  return match ? match[1] : rank;
}

export function formatNameWithRank(name: string | null | undefined, rank: string | null | undefined): string {
  const cleanName = (name ?? "").trim();
  const cleanRank = shortenRank((rank ?? "").trim());
  if (!cleanRank) return cleanName;
  if (!cleanName) return cleanRank;
  if (cleanName.toLowerCase().startsWith(`${cleanRank.toLowerCase()} `)) return cleanName;
  return `${cleanRank} ${cleanName}`;
}
