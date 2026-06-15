import Link from "next/link";

// Shared site header: logo, title, catchphrase.
export default function Header() {
  return (
    <header className="sticky top-0 z-[1100] border-b border-black/5 bg-white/90 backdrop-blur">
      <div className="mx-auto flex max-w-6xl items-center gap-3 px-4 py-3 sm:px-6">
        <Link href="/" className="flex items-center gap-2.5 no-underline">
          <span
            aria-hidden
            className="flex h-9 w-9 items-center justify-center rounded-xl bg-green-600 text-lg shadow-sm"
          >
            🧗
          </span>
          <span className="flex flex-col leading-tight">
            <span className="text-lg font-bold text-gray-800">RockChannel</span>
            <span className="text-[11px] font-medium text-gray-500">全国クライミングジム検索</span>
          </span>
        </Link>
      </div>
    </header>
  );
}
