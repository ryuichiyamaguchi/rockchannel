import { getAllViews } from "@/lib/gyms";
import { prefecturesInData } from "@/lib/prefectures";
import HomeExplorer from "@/components/HomeExplorer";

// Server Component: prepare trimmed data at build time and hand it to the
// client-side explorer (filters + map).
export default function Home() {
  const gyms = getAllViews();
  const prefectures = prefecturesInData(gyms);

  return (
    <div className="pb-8">
      <section className="bg-gradient-to-b from-green-50 to-background">
        <div className="mx-auto max-w-6xl px-4 py-10 text-center sm:px-6 sm:py-14">
          <h1 className="text-2xl font-extrabold leading-snug text-gray-800 sm:text-3xl">
            はじめての<span className="nb">クライミングジム</span>探しを、
            <br className="hidden sm:block" />
            <span className="text-green-600">地図で。</span>
          </h1>
          <p className="mx-auto mt-3 max-w-xl text-sm text-gray-500 sm:text-base">
            全国 {gyms.length} 件のクライミングジムを掲載中。
            <br className="sm:hidden" />
            お近くのボルダリング・リードのジムを見つけよう。
          </p>
        </div>
      </section>

      <div className="mt-2">
        <HomeExplorer gyms={gyms} prefectures={prefectures} />
      </div>
    </div>
  );
}
