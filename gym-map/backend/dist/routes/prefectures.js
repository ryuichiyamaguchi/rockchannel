import { getGyms, PREFECTURES } from "../data.js";
export async function prefectureRoutes(app) {
    app.get("/prefectures", async () => {
        const gyms = getGyms();
        return {
            data: PREFECTURES.map((p) => ({
                code: String(p.code).padStart(2, "0"), name: p.name, name_en: p.name_en, region: p.region,
                gym_count: gyms.filter((g) => g.prefecture_code === p.code).length,
            })).filter((p) => p.gym_count > 0),
        };
    });
    app.get("/prefectures/:code/gyms", async (req, reply) => {
        const code = Number(req.params.code);
        const pref = PREFECTURES.find((p) => p.code === code);
        if (!pref)
            return reply.status(404).send({ error: { status: 404, code: "NOT_FOUND", message: "Prefecture not found" } });
        const q = req.query;
        let gyms = getGyms().filter((g) => g.prefecture_code === code);
        gyms.sort((a, b) => a.name.localeCompare(b.name, "ja"));
        const page = Math.max(1, Number(q.page) || 1);
        const perPage = Math.min(100, Number(q.per_page) || 20);
        const paginated = gyms.slice((page - 1) * perPage, page * perPage);
        return {
            data: paginated.map((g) => ({ id: g.google_place_id, slug: g.slug, name: g.name, city: g.city, address: g.address, lat: g.lat, lng: g.lng, google_rating: g.google_rating, phone: g.phone, website: g.website })),
            meta: { prefecture: { code: String(code).padStart(2, "0"), name: pref.name } },
            pagination: { page, per_page: perPage, total: gyms.length, total_pages: Math.ceil(gyms.length / perPage) },
        };
    });
}
