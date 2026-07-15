import { getGyms, getGymBySlug, distanceM } from "../data.js";
const DAY_MAP = {
    "Monday": "月曜日", "Tuesday": "火曜日", "Wednesday": "水曜日",
    "Thursday": "木曜日", "Friday": "金曜日", "Saturday": "土曜日", "Sunday": "日曜日",
};
function localizeHours(hours) {
    if (!hours)
        return null;
    return hours.map((h) => {
        let line = h;
        for (const [en, ja] of Object.entries(DAY_MAP)) {
            line = line.replace(en, ja);
        }
        line = line.replace("Closed", "定休日");
        // Convert 12h to 24h: "1:00 – 11:00 PM" → "13:00 – 23:00"
        line = line.replace(/(\d{1,2}):(\d{2})\s*(AM|PM)/gi, (_, h, m, ampm) => {
            let hour = parseInt(h);
            if (ampm.toUpperCase() === "PM" && hour !== 12)
                hour += 12;
            if (ampm.toUpperCase() === "AM" && hour === 12)
                hour = 0;
            return `${hour}:${m}`;
        });
        line = line.replace(" – ", "〜");
        return line;
    });
}
function toResponse(g, dist) {
    return {
        id: g.google_place_id, slug: g.slug, name: g.name,
        prefecture: g.prefecture_name, prefecture_code: g.prefecture_code,
        city: g.city, address: g.address, lat: g.lat, lng: g.lng,
        climbing_types: g.climbing_types,
        phone: g.phone, website: g.website,
        instagram: g.instagram, company: g.company, photo_url: g.photo_url,
        google_rating: g.google_rating, google_rating_count: g.google_rating_count,
        hours: localizeHours(g.hours_raw),
        ...(dist !== undefined ? { distance_m: Math.round(dist) } : {}),
    };
}
function paginate(items, query) {
    const page = Math.max(1, Number(query.page) || 1);
    const perPage = Math.min(100, Math.max(1, Number(query.per_page) || 20));
    return {
        items: items.slice((page - 1) * perPage, page * perPage),
        pagination: { page, per_page: perPage, total: items.length, total_pages: Math.ceil(items.length / perPage) },
    };
}
export async function gymRoutes(app) {
    app.get("/gyms", async (req) => {
        const q = req.query;
        let gyms = getGyms();
        if (q.prefecture) {
            const c = q.prefecture.split(",").map(Number);
            gyms = gyms.filter((g) => g.prefecture_code && c.includes(g.prefecture_code));
        }
        if (q.city)
            gyms = gyms.filter((g) => g.city.includes(q.city));
        if (q.climbing_types) {
            const t = q.climbing_types.split(",");
            gyms = gyms.filter((g) => t.some((tt) => g.climbing_types.includes(tt)));
        }
        if (q.q) {
            const s = q.q.toLowerCase();
            gyms = gyms.filter((g) => `${g.name} ${g.address} ${g.city}`.toLowerCase().includes(s));
        }
        if (q.bounds) {
            const [sLa, sLo, nLa, nLo] = q.bounds.split(",").map(Number);
            gyms = gyms.filter((g) => g.lat >= sLa && g.lat <= nLa && g.lng >= sLo && g.lng <= nLo);
        }
        if (q.sort === "rating")
            gyms.sort((a, b) => (b.google_rating || 0) - (a.google_rating || 0));
        else
            gyms.sort((a, b) => a.name.localeCompare(b.name, "ja"));
        const { items, pagination } = paginate(gyms, q);
        return { data: items.map((g) => toResponse(g)), pagination };
    });
    app.get("/gyms/nearby", async (req, reply) => {
        const q = req.query;
        const lat = Number(q.lat), lng = Number(q.lng);
        if (isNaN(lat) || isNaN(lng))
            return reply.status(400).send({ error: { status: 400, code: "INVALID_PARAMETER", message: "lat and lng required" } });
        const radius = Math.min(50000, Number(q.radius) || 5000);
        const results = getGyms().map((g) => ({ g, d: distanceM(lat, lng, g.lat, g.lng) })).filter((x) => x.d <= radius).sort((a, b) => a.d - b.d);
        const { items, pagination } = paginate(results, q);
        return { data: items.map((x) => toResponse(x.g, x.d)), meta: { center: { lat, lng }, radius }, pagination };
    });
    app.get("/gyms/search", async (req, reply) => {
        const q = req.query;
        if (!q.q || q.q.length < 2)
            return reply.status(400).send({ error: { status: 400, code: "INVALID_PARAMETER", message: "q must be >= 2 chars" } });
        const terms = q.q.toLowerCase().split(/\s+/);
        const results = getGyms().map((g) => {
            const txt = `${g.name} ${g.address} ${g.city}`.toLowerCase();
            return { g, score: terms.reduce((s, t) => s + (txt.includes(t) ? 1 : 0), 0) };
        }).filter((x) => x.score > 0).sort((a, b) => b.score - a.score);
        const { items, pagination } = paginate(results, q);
        return { data: items.map((x) => toResponse(x.g)), meta: { query: q.q }, pagination };
    });
    app.get("/gyms/:slug", async (req, reply) => {
        const { slug } = req.params;
        const gym = getGymBySlug(slug);
        if (!gym)
            return reply.status(404).send({ error: { status: 404, code: "NOT_FOUND", message: "Gym not found" } });
        const nearby = getGyms().filter((g) => g.slug !== gym.slug)
            .map((g) => ({ g, d: distanceM(gym.lat, gym.lng, g.lat, g.lng) }))
            .filter((x) => x.d <= 5000).sort((a, b) => a.d - b.d).slice(0, 5);
        return { data: { ...toResponse(gym), nearby_gyms: nearby.map((x) => ({ id: x.g.google_place_id, slug: x.g.slug, name: x.g.name, distance_m: Math.round(x.d) })) } };
    });
}
