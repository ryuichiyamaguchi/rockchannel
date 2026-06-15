"use client";

import dynamic from "next/dynamic";
import type { GymMarker } from "@/lib/types";

// Client wrapper so the detail (Server) page can render a single-pin map.
// The ssr:false dynamic import must live inside a Client Component.
const MapView = dynamic(() => import("./MapView"), {
  ssr: false,
  loading: () => (
    <div className="flex h-full w-full items-center justify-center bg-green-50 text-sm text-gray-400">
      地図を読み込み中…
    </div>
  ),
});

export default function DetailMap({ marker }: { marker: GymMarker }) {
  return <MapView markers={[marker]} selectedSlug={marker.slug} single />;
}
