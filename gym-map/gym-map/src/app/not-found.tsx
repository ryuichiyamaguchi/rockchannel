import Link from "next/link";

export default function NotFound() {
  return (
    <div className="mx-auto flex max-w-md flex-col items-center px-6 py-24 text-center">
      <span className="text-5xl" aria-hidden>
        🧗
      </span>
      <h1 className="mt-4 text-2xl font-bold text-gray-800">ページが見つかりません</h1>
      <p className="mt-2 text-sm text-gray-500">
        お探しのジムまたはページは存在しないか、移動した可能性があります。
      </p>
      <Link
        href="/"
        className="mt-6 rounded-xl bg-green-600 px-5 py-2.5 text-sm font-semibold text-white no-underline shadow-sm transition hover:bg-green-700"
      >
        トップへ戻る
      </Link>
    </div>
  );
}
