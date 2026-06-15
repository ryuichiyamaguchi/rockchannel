import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { getAllSlugs, getGymBySlug, getNearbyGyms, toView } from "@/lib/gyms";
import { getPrefecture } from "@/lib/prefectures";
import type { GymMarker } from "@/lib/types";
import ClimbingTypeBadge from "@/components/ClimbingTypeBadge";
import DetailMap from "@/components/DetailMap";
import GymPhoto from "@/components/GymPhoto";

// Only build pages for known slugs; anything else 404s.
export const dynamicParams = false;

export function generateStaticParams() {
  return getAllSlugs().map((slug) => ({ slug }));
}

type Params = { params: Promise<{ slug: string }> };

// At static-export runtime the route param arrives URL-encoded (e.g. Japanese
// slugs become %E5%85%A5...). Decode before lookup so non-ASCII slugs match
// the keys produced by generateStaticParams. Slugs never contain a literal '%'
// (they are prefecture_code-name), so decode is safe and idempotent.
async function resolveSlug(params: Params["params"]): Promise<string> {
  const { slug } = await params;
  return decodeURIComponent(slug);
}

export async function generateMetadata({ params }: Params): Promise<Metadata> {
  const slug = await resolveSlug(params);
  const gym = getGymBySlug(slug);
  if (!gym) return { title: "ジムが見つかりません" };
  const view = toView(gym);
  const pref = view.prefecture_name ?? "";
  return {
    title: view.name,
    description: `${view.name}（${pref}${view.city}）のクライミングジム情報。住所・営業時間・地図・近隣のジムを掲載。`,
    openGraph: {
      title: view.name,
      description: `${view.name}（${pref}${view.city}）のクライミングジム情報`,
      images: view.photo_url ? [{ url: view.photo_url }] : undefined,
    },
  };
}

export default async function GymDetailPage({ params }: Params) {
  const slug = await resolveSlug(params);
  const gym = getGymBySlug(slug);
  if (!gym) notFound();

  const view = toView(gym);
  const nearby = getNearbyGyms(gym, 5);
  const pref = getPrefecture(view.prefecture_code);

  const marker: GymMarker = {
    slug: view.slug,
    name: view.name,
    address: view.address,
    lat: view.lat,
    lng: view.lng,
    climbing_types: view.climbing_types,
    photo_url: view.photo_url,
  };

  return (
    <div className="mx-auto max-w-4xl px-4 py-6 sm:px-6">
      <Link href="/" className="inline-flex items-center gap-1 text-sm font-medium text-green-700 hover:underline">
        ← トップへ戻る
      </Link>

      {/* Hero */}
      <div className="relative mt-3 h-52 overflow-hidden rounded-2xl bg-gradient-to-br from-green-100 to-amber-100 sm:h-64">
        {view.photo_url ? (
          <GymPhoto src={view.photo_url} alt={view.name} className="h-full w-full object-cover" />
        ) : null}
        <span
          aria-hidden
          className="pointer-events-none absolute inset-0 flex items-center justify-center text-6xl opacity-70"
        >
          🧗
        </span>
      </div>

      {/* Header block */}
      <div className="mt-5">
        <div className="flex flex-wrap items-center gap-2">
          {view.climbing_types.map((t) => (
            <ClimbingTypeBadge key={t} type={t} />
          ))}
          {view.google_rating != null && (
            <span className="inline-flex items-center gap-1 text-sm font-semibold text-amber-600">
              ★ {view.google_rating.toFixed(1)}
              {view.google_rating_count != null && (
                <span className="font-normal text-gray-400">（{view.google_rating_count}件）</span>
              )}
            </span>
          )}
        </div>
        <h1 className="mt-2 text-2xl font-extrabold leading-snug text-gray-800">{view.name}</h1>
        <p className="mt-1 text-sm text-gray-500">
          {pref?.name ?? view.prefecture_name ?? ""}
          {view.city} ・ {view.address ?? "住所情報なし"}
        </p>
      </div>

      <div className="mt-6 grid gap-6 sm:grid-cols-2">
        {/* Contact */}
        <section className="rounded-2xl border border-black/5 bg-white p-5 shadow-sm">
          <h2 className="text-sm font-bold text-gray-700">連絡先・リンク</h2>
          <ul className="mt-3 space-y-2 text-sm">
            {view.phone && (
              <li>
                <a href={`tel:${view.phone}`} className="text-green-700 hover:underline">
                  📞 {view.phone}
                </a>
              </li>
            )}
            {view.website && (
              <li>
                <a
                  href={view.website}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="break-all text-green-700 hover:underline"
                >
                  🌐 公式サイト
                </a>
              </li>
            )}
            {view.instagram && (
              <li>
                <a
                  href={view.instagram}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="text-green-700 hover:underline"
                >
                  📷 Instagram
                </a>
              </li>
            )}
            {view.google_maps_url && (
              <li>
                <a
                  href={view.google_maps_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="text-green-700 hover:underline"
                >
                  🗺️ Google マップで開く
                </a>
              </li>
            )}
            {!view.phone && !view.website && !view.instagram && !view.google_maps_url && (
              <li className="text-gray-400">連絡先情報は登録されていません</li>
            )}
          </ul>
        </section>

        {/* Hours */}
        <section className="rounded-2xl border border-black/5 bg-white p-5 shadow-sm">
          <h2 className="text-sm font-bold text-gray-700">営業時間</h2>
          {view.hours ? (
            <ul className="mt-3 space-y-1 text-sm text-gray-600">
              {view.hours.map((h, i) => (
                <li key={i}>{h}</li>
              ))}
            </ul>
          ) : (
            <p className="mt-3 text-sm text-gray-400">営業時間情報は登録されていません</p>
          )}
        </section>
      </div>

      {/* Map */}
      <section className="mt-6">
        <h2 className="mb-2 text-sm font-bold text-gray-700">地図</h2>
        <div className="h-72 overflow-hidden rounded-2xl border border-black/5 shadow-sm">
          <DetailMap marker={marker} />
        </div>
      </section>

      {/* Nearby */}
      {nearby.length > 0 && (
        <section className="mt-6">
          <h2 className="mb-2 text-sm font-bold text-gray-700">近くのジム</h2>
          <ul className="grid gap-2 sm:grid-cols-2">
            {nearby.map((n) => (
              <li key={n.slug}>
                <Link
                  href={`/gyms/${n.slug}`}
                  className="flex items-center justify-between rounded-xl border border-black/5 bg-white px-4 py-3 text-sm no-underline shadow-sm transition hover:ring-1 hover:ring-green-200"
                >
                  <span className="truncate font-medium text-gray-700">{n.name}</span>
                  <span className="ml-3 shrink-0 text-xs text-gray-400">
                    {n.distance_m < 1000
                      ? `${n.distance_m}m`
                      : `${(n.distance_m / 1000).toFixed(1)}km`}
                  </span>
                </Link>
              </li>
            ))}
          </ul>
        </section>
      )}
    </div>
  );
}
