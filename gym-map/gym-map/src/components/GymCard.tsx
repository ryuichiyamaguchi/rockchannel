import Link from "next/link";
import type { GymView } from "@/lib/types";
import ClimbingTypeBadge from "./ClimbingTypeBadge";

// List card: photo (or placeholder) + name + address + type badges + rating.
export default function GymCard({ gym }: { gym: GymView }) {
  return (
    <Link
      href={`/gyms/${gym.slug}`}
      className="group flex gap-3 rounded-2xl border border-black/5 bg-white p-3 no-underline shadow-sm transition hover:shadow-md hover:ring-1 hover:ring-green-200"
    >
      <div className="relative h-20 w-20 shrink-0 overflow-hidden rounded-xl bg-gradient-to-br from-green-50 to-amber-50">
        {gym.photo_url ? (
          // External photos can rot; the placeholder layer below shows through on error.
          // Plain <img> (not next/image) is intentional for static export + onError fallback.
          // eslint-disable-next-line @next/next/no-img-element
          <img
            src={gym.photo_url}
            alt={gym.name}
            loading="lazy"
            className="h-full w-full object-cover"
            onError={(e) => {
              e.currentTarget.style.display = "none";
            }}
          />
        ) : null}
        <span
          aria-hidden
          className="pointer-events-none absolute inset-0 -z-0 flex items-center justify-center text-2xl"
        >
          🧗
        </span>
      </div>

      <div className="flex min-w-0 flex-1 flex-col gap-1">
        <h3 className="truncate text-sm font-bold text-gray-800 group-hover:text-green-700">
          {gym.name}
        </h3>
        <p className="line-clamp-2 text-xs text-gray-500">{gym.address ?? "住所情報なし"}</p>
        <div className="mt-auto flex flex-wrap items-center gap-1.5 pt-1">
          {gym.climbing_types.map((t) => (
            <ClimbingTypeBadge key={t} type={t} />
          ))}
          {gym.google_rating != null && (
            <span className="ml-auto inline-flex items-center gap-0.5 text-xs font-semibold text-amber-600">
              ★ {gym.google_rating.toFixed(1)}
              {gym.google_rating_count != null && (
                <span className="font-normal text-gray-400">({gym.google_rating_count})</span>
              )}
            </span>
          )}
        </div>
      </div>
    </Link>
  );
}
