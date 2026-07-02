import clsx from "clsx";

interface ConfidenceBadgeProps {
  confidence: number | null;
}

/**
 * Renders an agent's confidence score as a colored badge. This exists because
 * the backend treats confidence as a first-class field on every AgentResult —
 * the UI should never hide it. Low confidence is shown honestly, not smoothed
 * over, so students learn to weight agent output appropriately.
 */
export function ConfidenceBadge({ confidence }: ConfidenceBadgeProps) {
  if (confidence === null) return null;

  const pct = Math.round(confidence * 100);
  const tier = pct >= 70 ? "high" : pct >= 40 ? "medium" : "low";

  return (
    <span
      className={clsx(
        "inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-medium",
        tier === "high" && "bg-emerald-50 text-emerald-700",
        tier === "medium" && "bg-amber-50 text-amber-700",
        tier === "low" && "bg-rose-50 text-rose-700"
      )}
      title="Agent confidence — low scores usually mean the heuristic fallback was used, not an LLM."
    >
      {pct}% confidence
    </span>
  );
}
