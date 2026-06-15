"use client";

// Leaflet map. Must be client-only and loaded via next/dynamic(ssr:false)
// because react-leaflet/leaflet require `window`.
//
// We use CSS divIcon markers (not Leaflet's default PNG marker) so the map
// works correctly under a basePath without 404ing on marker image assets.

import { useEffect, useMemo } from "react";
import { MapContainer, TileLayer, Marker, Popup, useMap } from "react-leaflet";
import L from "leaflet";
import "leaflet/dist/leaflet.css";
import type { GymMarker } from "@/lib/types";

const COLORS = {
  bouldering: "#16a34a", // green
  lead: "#2563eb", // blue
} as const;

// Build a small CSS circle icon colored by primary discipline.
function makeIcon(types: GymMarker["climbing_types"], selected: boolean): L.DivIcon {
  const color = types.includes("lead") && !types.includes("bouldering") ? COLORS.lead : COLORS.bouldering;
  const size = selected ? 16 : 12;
  const ring = selected ? "3px solid #f59e0b" : "2px solid #fff";
  return L.divIcon({
    className: "",
    html: `<div style="width:${size}px;height:${size}px;background:${color};border:${ring};border-radius:50%;box-shadow:0 1px 3px rgba(0,0,0,0.35);"></div>`,
    iconSize: [size, size],
    iconAnchor: [size / 2, size / 2],
  });
}

// Fits the map to the given markers whenever they change.
function FitBounds({ markers, single }: { markers: GymMarker[]; single: boolean }) {
  const map = useMap();
  useEffect(() => {
    if (markers.length === 0) return;
    if (single || markers.length === 1) {
      map.setView([markers[0].lat, markers[0].lng], 15);
      return;
    }
    const bounds = L.latLngBounds(markers.map((m) => [m.lat, m.lng] as [number, number]));
    map.fitBounds(bounds, { padding: [30, 30] });
  }, [map, markers, single]);
  return null;
}

export interface MapViewProps {
  markers: GymMarker[];
  selectedSlug?: string | null;
  // Single-pin mode used on detail pages (no popups, fixed zoom).
  single?: boolean;
  className?: string;
}

export default function MapView({ markers, selectedSlug, single = false, className }: MapViewProps) {
  // Default center: roughly central Japan, only used before fitBounds kicks in.
  const center = useMemo<[number, number]>(() => {
    if (markers.length > 0) return [markers[0].lat, markers[0].lng];
    return [36.2048, 138.2529];
  }, [markers]);

  return (
    <MapContainer
      center={center}
      zoom={single ? 15 : 6}
      scrollWheelZoom
      className={className ?? "h-full w-full"}
      style={{ height: "100%", width: "100%" }}
    >
      <TileLayer
        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
        url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        maxZoom={18}
      />
      {markers.map((m) => (
        <Marker
          key={m.slug}
          position={[m.lat, m.lng]}
          icon={makeIcon(m.climbing_types, m.slug === selectedSlug)}
        >
          {!single && (
            <Popup>
              <div style={{ maxWidth: 200, fontSize: 12 }}>
                {m.photo_url && (
                  // eslint-disable-next-line @next/next/no-img-element
                  <img
                    src={m.photo_url}
                    alt={m.name}
                    style={{
                      width: "100%",
                      height: 90,
                      objectFit: "cover",
                      borderRadius: 6,
                      marginBottom: 4,
                    }}
                    onError={(e) => {
                      (e.currentTarget as HTMLImageElement).style.display = "none";
                    }}
                  />
                )}
                <strong>{m.name}</strong>
                <br />
                <span style={{ color: "#666" }}>{m.address ?? "住所情報なし"}</span>
                <br />
                <a href={`/gym-map/gyms/${m.slug}/`} style={{ color: "#16a34a", fontWeight: 600 }}>
                  詳細を見る →
                </a>
              </div>
            </Popup>
          )}
        </Marker>
      ))}
      <FitBounds markers={markers} single={single} />
    </MapContainer>
  );
}
