import type { ClimbingType } from "@/lib/types";

const LABELS: Record<ClimbingType, string> = {
  bouldering: "ボルダリング",
  lead: "リード",
};

// Color-coded pill: green for bouldering, blue for lead.
const STYLES: Record<ClimbingType, string> = {
  bouldering: "bg-green-100 text-green-800 ring-green-200",
  lead: "bg-blue-100 text-blue-800 ring-blue-200",
};

export default function ClimbingTypeBadge({ type }: { type: ClimbingType }) {
  return (
    <span
      className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-semibold ring-1 ring-inset ${STYLES[type]}`}
    >
      {LABELS[type]}
    </span>
  );
}
