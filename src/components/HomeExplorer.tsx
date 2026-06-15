"use client";

import { useMemo, useState } from "react";
import dynamic from "next/dynamic";
import type { ClimbingType, GymMarker, GymView } from "@/lib/types";
import type { Prefecture } from "@/lib/prefectures";
import GymCard from "./GymCard";
import ClimbingTypeBadge from "./ClimbingTypeBadge";

// ssr:false dynamic import lives in this Client Component (not allowed in Server Components).
const MapView = dynamic(() => import("./MapView"), {
  ssr: false,
  loading: () => (
    <div className="flex h-full w-full items-center justify-center bg-green-50 text-sm text-gray-400">
      地図を読み込み中…
    </div>
  ),
});

const TYPE_OPTIONS: { value: ClimbingType; label: string }[] = [
  { value: "bouldering", label: "ボルダリング" },
  { value: "lead", label: "リード" },
];

interface Props {
  gyms: GymView[];
  prefectures: Prefecture[];
}

export default function HomeExplorer({ gyms, prefectures }: Props) {
  const [prefCode, setPrefCode] = useState<number | null>(null);
  const [types, setTypes] = useState<Set<ClimbingType>>(new Set());
  const [query, setQuery] = useState("");

  // applyFilters: prefecture match, type some-match, name/address substring match.
  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return gyms.filter((g) => {
      if (prefCode != null && g.prefecture_code !== prefCode) return false;
      if (types.size > 0 && !g.climbing_types.some((t) => types.has(t))) return false;
      if (q && !`${g.name} ${g.address ?? ""} ${g.city}`.toLowerCase().includes(q)) return false;
      return true;
    });
  }, [gyms, prefCode, types, query]);

  const markers = useMemo<GymMarker[]>(
    () =>
      filtered.map((g) => ({
        slug: g.slug,
        name: g.name,
        address: g.address,
        lat: g.lat,
        lng: g.lng,
        climbing_types: g.climbing_types,
        photo_url: g.photo_url,
      })),
    [filtered],
  );

  function toggleType(t: ClimbingType) {
    setTypes((prev) => {
      const next = new Set(prev);
      if (next.has(t)) next.delete(t);
      else next.add(t);
      return next;
    });
  }

  return (
    <div className="mx-auto max-w-6xl px-4 sm:px-6">
      {/* Filters */}
      <div className="rounded-2xl border border-black/5 bg-white p-4 shadow-sm">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
          <input
            type="search"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="ジム名・住所で検索"
            className="w-full rounded-xl border border-gray-200 bg-gray-50 px-4 py-2.5 text-sm text-gray-800 outline-none transition focus:border-green-400 focus:bg-white focus:ring-2 focus:ring-green-100 sm:max-w-xs"
          />
          <select
            value={prefCode ?? ""}
            onChange={(e) => setPrefCode(e.target.value ? Number(e.target.value) : null)}
            className="w-full rounded-xl border border-gray-200 bg-gray-50 px-4 py-2.5 text-sm text-gray-800 outline-none transition focus:border-green-400 focus:bg-white focus:ring-2 focus:ring-green-100 sm:max-w-[12rem]"
          >
            <option value="">すべての都道府県</option>
            {prefectures.map((p) => (
              <option key={p.code} value={p.code}>
                {p.name}
              </option>
            ))}
          </select>
          <div className="flex gap-2">
            {TYPE_OPTIONS.map((opt) => {
              const active = types.has(opt.value);
              return (
                <button
                  key={opt.value}
                  type="button"
                  onClick={() => toggleType(opt.value)}
                  aria-pressed={active}
                  className={`rounded-full px-3.5 py-1.5 text-xs font-semibold ring-1 ring-inset transition ${
                    active
                      ? opt.value === "bouldering"
                        ? "bg-green-600 text-white ring-green-600"
                        : "bg-blue-600 text-white ring-blue-600"
                      : "bg-white text-gray-600 ring-gray-200 hover:bg-gray-50"
                  }`}
                >
                  {opt.label}
                </button>
              );
            })}
          </div>
        </div>
        <p className="mt-3 text-sm text-gray-500">
          <span className="font-bold text-green-700">{filtered.length}</span> 件のジムが見つかりました
        </p>
      </div>

      {/* List + Map */}
      <div className="mt-4 grid gap-4 lg:grid-cols-2">
        <div className="order-2 flex flex-col gap-3 lg:order-1">
          {filtered.length === 0 ? (
            <div className="rounded-2xl border border-dashed border-gray-200 bg-white p-10 text-center text-sm text-gray-400">
              条件に合うジムが見つかりませんでした。
              <br />
              フィルターを変えてお試しください。
            </div>
          ) : (
            filtered.map((g) => <GymCard key={g.slug} gym={g} />)
          )}
        </div>

        <div className="order-1 lg:order-2">
          <div className="sticky top-20 h-[420px] overflow-hidden rounded-2xl border border-black/5 shadow-sm lg:h-[calc(100vh-7rem)]">
            <MapView markers={markers} />
          </div>
        </div>
      </div>

      <div className="mt-4 flex items-center justify-center gap-3 pb-2 text-xs text-gray-400">
        <span className="inline-flex items-center gap-1.5">
          <ClimbingTypeBadge type="bouldering" /> 緑のピン
        </span>
        <span className="inline-flex items-center gap-1.5">
          <ClimbingTypeBadge type="lead" /> 青のピン
        </span>
      </div>
    </div>
  );
}
