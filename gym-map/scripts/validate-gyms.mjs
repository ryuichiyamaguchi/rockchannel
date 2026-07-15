#!/usr/bin/env node
/**
 * Validate collected gym data against CLIMBERS verified list.
 * Flags non-climbing facilities for removal.
 */

import { readFileSync, writeFileSync } from "fs";
import { resolve, dirname } from "path";
import { fileURLToPath } from "url";

const __dirname = dirname(fileURLToPath(import.meta.url));
const DATA_DIR = resolve(__dirname, "../data");

// CLIMBERS verified gym names (extracted from climbers-web.jp)
const CLIMBERS_GYMS = [
  "And Energy Bouldering", "livedoor URBAN SPORTS PARK", "ノバリアクライミングジム",
  "ディーボルダリングプラス石垣", "ボルダリングジム クローク", "アソボル",
  "ボルダリングジム leTruss", "クライミングジム Jプラス", "ディーボルダリング田町",
  "Base Camp Tokyo", "Boulder Park Base Camp", "Urban Base Camp",
  "ディーボルダリングプラスリード立川", "ディーボルダリングプラスリード春日部",
  "PERI.Garden", "ウィルダカイサ", "ボルダリングパークPOPROCK", "P.G bouldering",
  "ベルクライミングジム", "キーボルダリング", "KaChill", "climbing field High-Land",
  "クライミングジム＆コンディショニングAIDPIT", "PRIME CLIMBING",
  "ディーボルダリングプラスリード なんば", "ボルダリングジム route f",
  "クライミングジムScelta", "ボルダリングジム フライハイト", "OWL Line & Wall",
  "ディーボルダリング本厚木", "ボルダリングスペース ペトリコール", "RUB A DUB",
  "Urban Base Camp 新宿", "スポーツクライミングジム cocomo", "Climbing Gym Cocomo",
  "bouldering garage FUNNY", "ボルダリングジム ゾーン", "ボルダリング sommet",
  "Edge and Sofa", "ディーボルダリング沖縄豊崎", "Forge bouldering",
  "葛飾区東金町運動場 スポーツクライミングセンター", "Climbing Space M's Cave",
  "&WALL", "ディーボルダリングプラス西八王子", "ディーボルダリング釧路",
  "ディーボルダリング綱島", "ディーボルダリング八王子OPA",
  "ボルダリングジム＆コミュニティスペースIL", "クライミングパーク神怡舘",
  "池田町立クライミングウオール", "クライミングハウス オックロック",
  "CLIMBING GYM CLUTCH", "グラビティリサーチ", "Bucket List", "PUSH THE LIMIT",
  "Climbing GYM Penguin", "ボルダリングルームねこのて", "CEEKER'S climbing gym",
  "マッドロック", "コミュニティパーク大津京", "コクーンアスレチックス",
  "コミュニティパーク八潮", "CLIMBING GYM GANBA", "ボルダリングパーク レッド・ロック",
  "Crager's", "PARABELLUM", "VILLARS climbing", "クライミング ウィステリア",
  "BOULCOM", "Blue Bird", "10 O'CLOCK", "SONIC ClimbingGarage", "BANJAT bouldering",
  "CAMP & CLIMBING FREAKY", "クライミングジム ピラニア", "ボルダリングパークやくらいWALL",
  "ボルダリングジム NOBORUBA", "グラビティリサーチ岸和田", "ライオットクライミング",
  "Bear's Rock", "jackarope climbing", "Bouldering Club FT", "Bouldering Gym Style",
  "Rocky", "ボルダサイズ", "荒神山スポーツ公園", "Cronico", "La Content",
  "カラフルロック", "ボルダTO9", "ミズノスポーツプラザ", "MINORITÉ",
  "クライミングパーク東広島", "ボルダリングハウスノット", "WAGOMU Climbing Gym",
  "グラビティリサーチミント神戸", "ボルダリングジム登攀道場", "Mur d'escalade Varappe",
  "CLIMBING BUM", "ボルダリングジム roca", "クライミングジム ガレーラ",
  "Luvrock", "ClibmingBox FunC2", "ナカガイクライミングジム", "クラックス大阪",
  "Higurashi", "グレイスクライミングジム", "リバストーン", "キオラブロズ",
  "スハラクライミングジム", "ボルダリングライフ", "グラビティリサーチ姫路",
  "ボルダリングスペース バロック", "ボルダリングスタジオ ボラーレ",
  "GRAND WAZOO", "フリーズケイブ", "グラビティリサーチ梅田",
  "クライミングスペース BOLD", "マッシュルーミング", "クライミングジム 6SPIDER",
  "クライミングジムシエスタ", "ロックオン クライミングジム", "ドーンクライミングジム",
  "ボルダリングステージ be colorful", "BOSSA Climbing Gym", "MAHOROBA FOREST",
  "クライミングジムTOBITO", "ノボリバ", "ロックスタークライミングジム",
  "ボルダリングジム ロッケストラ", "湯原クライミングセンター", "ヘルスピア倉敷",
  "Bon climbing gym", "rocks CLIMBING GYM", "BoulderGarden SaBo",
  "Climbing Space Lism", "rocks BOULDERING GYM", "MONKEY POD climbing gym",
  "クライミングジム 壁屋", "クライミングスタジオ", "クライミングジム M-WALL",
  "ボルダリングジム K-Climb", "タイタンウォール", "bee mee nee WaBo",
  "UP Climbing Gym", "fellows climbing", "クライミングジム ノボリコ",
  "クライミングジム あをがき", "シティロックジム", "サンヨークライミングジム",
  "クライミングジム ルカ・ラ・ガーム", "クライミングジム＆ヨガスタジオ アートマン",
  "クライミングジム ロシェ・マキシマ", "noah climbing", "クライミングジム ADSUMMUM",
  "クライミングジム ケルン", "グッぼる", "カラーズクライミングジム", "KO-WALL",
  "Sunny Dipper", "BAMBOO Bouldering", "クライミングガレージ ペンタゴン",
  "BBB クライミングジム", "ボルダリングジム ハンピ", "CLIMBING GYM FULL TONES",
  "クライミングジム おもしろっく", "クライミングジム NO LIMIT", "クオーレ",
  "ズットン", "クライミングボックス キューブ", "bolsta Climbing Gym",
  "クライミングジムaim", "サムズアップ", "ぴなくる", "PlayMountain!",
  "ボルダリング　ロックドランカー", "イボルブ ファクトリー", "Sunny Space 岩んちゅ",
  "cactus2", "クライミングジム Dio", "クライミングジム自由人",
  "クライミングジム ソレイユ", "クライミングジム・ボルダT09", "ぼるだ～本舗",
  "クライミングジム Bumpy", "ボルダー&クライミング ピークン", "ティールクライミング",
  "魚動クライミングジム", "クライミングジム ピッコロッチャ", "Boulderingたきび",
  "サニーロック", "CRAGクライミングジム", "スクエア クライミングセンター",
  "Climbing JAM", "クライミングストリートB★SPOT", "プラネット クライミングジム",
  "QRiMo", "クライミングフィールド グラニット", "クライミングジムBUBU",
  "クライミングジム High-Mount", "クライミングクラブ ボンクラージュ",
  "クライミングジム ナトゥーラ", "R&F", "クライミングパーク Zig's Rock",
  "小布施オープンオアシス", "ボルダリングパーク Edge and Sofa",
  "Climbing Gym SORANI", "佐久平ロッククライミングセンター",
  "クライミングジム HANDJAM", "クライミングセンター アートウォール",
  "ボルダリングジム GRAPPA", "ロックスケイプ", "スポーツクラブ ヴィテンののいち",
  "StepBOULDERING", "金沢クライミングウォール", "クライミングジム ON THE ROCK",
  "フリークライミングジム Gecko", "FCS", "リッジライン", "ハットウォール",
  "Cloud Nine", "CAMP4", "リトルフォレスト", "ボルダリングスペースHAT",
  "クライミングジム攀", "クライミングパーク ストーンマジック",
  "クライミング・ボルダリングジム J-Wall", "Rock&Wall", "クライミングジム サイファー",
  "クライミングスペース　レッジ", "クライミングジムHANN2", "クライミングジム ライズ",
  "ボルダリングジム スピーディー", "MAMMUT BOULDERING GYM",
  "ボルダリングジム ビッグロック", "Bouldering Gym Share",
  "クライミングジム アラジン", "グリムロック", "クライミングジム プロジェクト",
  "B-PUMP", "PUMP2", "DOGWOODクライミングジム", "クエール・クライミングジム",
  "ICI石井スポーツ", "クライミングジム NICO", "ヘッドロック クライミングジム",
  "UNDER GROUND", "クライミングスクール・ジム J&S", "NOBOROCK",
  "B-PUMP TOKYO", "スポドリ！", "Rock Climbing 三鷹ジム",
  "クライミングジム MABOO", "ウエストロック", "the FACTORY",
  "クライミングジム ドラセナ", "hangout", "クライミングジムNOSE",
  "フィッツクライミングジム", "ボルダリングジム J&S", "ボルダリングジムPOP IN",
  "ボルダリングジム グラニー", "Climbing Gym GIRI.GIRI", "クライミングフロント カランバ",
  "クライミングジム セル", "フィットネスクライミングスタジオ ラーゴ",
  "B-PUMP 荻窪", "Bouldering space BLEAU", "Ever Free Climbing Gym",
  "エスカラードクライミングジム", "ベータクライミングジム", "カメロパルダリス",
  "Climb Park Base Camp", "クライムセンターCERO", "クライミングジム ピュアグリーン",
  "pb climbing", "オレンジ ボルダリング スペース", "福山クライミングジムSORA",
  "BOULDERiNG SPACE KOKOPELLi", "ボルダリングジム UNITY",
  "CLIMBING GYM & SHOP LABO", "Bouldering Spot 9A", "香川クライミングジム iTTE",
  "Climbing & Woodwork Space MINA", "クライミングジム DanDan",
  "愛媛クライミングジム iTTE", "Bouldering Gym Rampid", "Climbing Studio BRAVE",
  "ALLEZ", "Jungle Gym", "クライミングジム JOYWALL", "インパクト久留米",
  "CLIMBING GYM & SHOP OD1", "ボルダリングジム ジップロック", "STUMP Climbing",
  "CLIMBING SUN WALL", "MORIPARK Sports Wall", "J&Sボルダリングジム 恵比寿",
  "CLIMBING AT WALL", "ブラボークライミング", "ジャムセッション三鷹",
  "クライミングジム ランナウト", "ボルダリングジムマシラ",
  // Manually verified (web search 2026-03-25)
  "ロッククラフト川越", "ベアーズロック", "THE STONE SESSION TOKYO",
  "モリパークスポーツ ウォール＆スタジオ", "MORIPARK",
  "カルチェロッシュ", "マホロバフォレスト", "MAHOROBA FOREST",
  "マグレブエスト", "ROCK ON",
  // Additional known climbing gyms not in CLIMBERS list
  "Setouchi Climbing", "A-climbing", "climbingcaffe ISARA",
  "JETSET climbing gym", "T-WALL", "ロックランズ",
  "ジャムセッション", "Whipper Snapper", "ボルダハウス",
];

// Normalize name for fuzzy matching
function normalize(name) {
  return name
    .toLowerCase()
    .replace(/[\s　・＆&]+/g, "")
    .replace(/[（）()【】\[\]「」]/g, "")
    .replace(/店$/, "")
    .replace(/[０-９]/g, (c) => String.fromCharCode(c.charCodeAt(0) - 0xFEE0));
}

function isVerifiedClimbing(gymName) {
  const norm = normalize(gymName);

  // Check against CLIMBERS list (fuzzy)
  for (const verified of CLIMBERS_GYMS) {
    const vNorm = normalize(verified);
    if (norm.includes(vNorm) || vNorm.includes(norm)) return true;
    // Partial match: at least 6 chars overlap
    if (vNorm.length >= 6 && norm.includes(vNorm.slice(0, 6))) return true;
    if (norm.length >= 6 && vNorm.includes(norm.slice(0, 6))) return true;
  }

  // Strong climbing keywords in name
  const strongKeywords = [
    "クライミング", "ボルダリング", "climbing", "bouldering", "boulder",
    "ボルダー", "クライム", "ロッククライミング",
  ];
  if (strongKeywords.some((kw) => norm.includes(kw.toLowerCase()))) return true;

  return false;
}

// Main
const rawGyms = JSON.parse(readFileSync(resolve(DATA_DIR, "gyms-raw.json"), "utf-8"));

const verified = [];
const rejected = [];

for (const gym of rawGyms) {
  if (gym.business_status === "CLOSED_PERMANENTLY") {
    rejected.push({ ...gym, reject_reason: "permanently_closed" });
    continue;
  }
  if (isVerifiedClimbing(gym.name)) {
    verified.push(gym);
  } else {
    rejected.push({ ...gym, reject_reason: "not_climbing_gym" });
  }
}

// Save results
writeFileSync(resolve(DATA_DIR, "gyms-verified.json"), JSON.stringify(verified, null, 2));
writeFileSync(resolve(DATA_DIR, "gyms-rejected.json"), JSON.stringify(rejected, null, 2));

console.log(`=== Gym Validation Results ===`);
console.log(`Total raw:    ${rawGyms.length}`);
console.log(`Verified:     ${verified.length}`);
console.log(`Rejected:     ${rejected.length}`);
console.log(`  - Closed:   ${rejected.filter((g) => g.reject_reason === "permanently_closed").length}`);
console.log(`  - Not climbing: ${rejected.filter((g) => g.reject_reason === "not_climbing_gym").length}`);
console.log(`\nOutput: data/gyms-verified.json`);

console.log(`\n--- Rejected (not climbing) ---`);
rejected
  .filter((g) => g.reject_reason === "not_climbing_gym")
  .forEach((g) => console.log(`  ✗ ${g.name}`));

console.log(`\n--- Sample verified ---`);
verified.slice(0, 10).forEach((g) => console.log(`  ✓ ${g.name}`));
