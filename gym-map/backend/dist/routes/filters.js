import { getGyms, PREFECTURES } from "../data.js";
export async function filterRoutes(app) {
    app.get("/filters", async () => {
        const gyms = getGyms();
        const cc = {};
        for (const g of gyms)
            for (const t of g.climbing_types)
                cc[t] = (cc[t] || 0) + 1;
        const regionMap = new Map();
        for (const p of PREFECTURES) {
            const count = gyms.filter((g) => g.prefecture_code === p.code).length;
            if (!count)
                continue;
            if (!regionMap.has(p.region))
                regionMap.set(p.region, { prefectures: [] });
            regionMap.get(p.region).prefectures.push({ code: String(p.code).padStart(2, "0"), name: p.name, count });
        }
        return {
            data: {
                climbing_types: [
                    { value: "bouldering", label: "ボルダリング", count: cc["bouldering"] || 0 },
                    { value: "lead", label: "リード", count: cc["lead"] || 0 },
                    { value: "speed", label: "スピード", count: cc["speed"] || 0 },
                ],
                regions: Array.from(regionMap.entries()).map(([k, v]) => ({
                    value: k, label: k,
                    count: v.prefectures.reduce((s, p) => s + p.count, 0),
                    prefectures: v.prefectures,
                })),
                total_gyms: gyms.length,
            },
        };
    });
}
