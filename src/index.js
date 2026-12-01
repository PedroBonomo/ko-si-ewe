export default {
    async fetch(request, env) {
        const url = new URL(request.url);

        if (url.pathname === "/api/status") {
            try {
                await env.DB.prepare("SELECT 1").first();

                return Response.json({
                    status: "online",
                    database: "conectado"
                });
            } catch {
                return Response.json({
                    status: "erro",
                    database: "indisponivel"
                }, { status: 503 });
            }
        }

        return env.ASSETS.fetch(request);
    }
};
