"use client";

// Client component: an external photo that hides itself on load error,
// revealing the placeholder layer behind it. onError handlers require a
// Client Component (cannot be passed from a Server Component).
export default function GymPhoto({
  src,
  alt,
  className,
}: {
  src: string;
  alt: string;
  className?: string;
}) {
  return (
    // eslint-disable-next-line @next/next/no-img-element
    <img
      src={src}
      alt={alt}
      loading="lazy"
      className={className}
      onError={(e) => {
        e.currentTarget.style.display = "none";
      }}
    />
  );
}
