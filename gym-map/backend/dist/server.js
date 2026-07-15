import Fastify from "fastify";
import cors from "@fastify/cors";
import rateLimit from "@fastify/rate-limit";
import { gymRoutes } from "./routes/gyms.js";
import { prefectureRoutes } from "./routes/prefectures.js";
import { filterRoutes } from "./routes/filters.js";
const PORT = Number(process.env.PORT) || 4000;
async function buildApp() {
    const app = Fastify({ logger: true });
    await app.register(cors, {
        origin: [/localhost/, /rockchannel\.jp$/],
        credentials: true,
    });
    await app.register(rateLimit, { max: 60, timeWindow: "1 minute" });
    app.get("/health", async () => ({ status: "ok" }));
    await app.register(gymRoutes, { prefix: "/api" });
    await app.register(prefectureRoutes, { prefix: "/api" });
    await app.register(filterRoutes, { prefix: "/api" });
    return app;
}
const app = await buildApp();
app.listen({ port: PORT, host: "0.0.0.0" });
