const MODEL = "@cf/google/gemma-4-26b-a4b-it";

function json(data, status = 200) {
    return Response.json(data, {
        status,
        headers: {
            "Cache-Control": "no-store"
        }
    });
}

export default {
    async fetch(request, env) {
        const url = new URL(request.url);

        // Status da infraestrutura
        if (url.pathname === "/api/status") {
            try {
                await env.DB.prepare("SELECT 1").first();

                return json({
                    status: "online",
                    database: "conectado",
                    ai_binding: Boolean(env.AI),
                    modelo: MODEL
                });
            } catch {
                return json({
                    status: "erro",
                    database: "indisponivel"
                }, 503);
            }
        }

        // Consulta do catálogo no D1
        if (url.pathname === "/api/catalogo") {

            if (request.method !== "GET") {
                return json({
                    erro: "Método não permitido"
                }, 405);
            }

            try {
                const [ervas, banhos, defumacoes] =
                    await Promise.all([
                        env.DB.prepare(
                            "SELECT dados_json FROM ervas ORDER BY id"
                        ).all(),

                        env.DB.prepare(
                            "SELECT dados_json FROM banhos ORDER BY id"
                        ).all(),

                        env.DB.prepare(
                            "SELECT dados_json FROM defumacoes ORDER BY id"
                        ).all()
                    ]);

                const herbs = ervas.results.map(
                    item => JSON.parse(item.dados_json)
                );

                const baths = banhos.results.map(
                    item => JSON.parse(item.dados_json)
                );

                const smokes = defumacoes.results.map(
                    item => JSON.parse(item.dados_json)
                );

                if (url.searchParams.get("resumo") === "1") {
                    return json({
                        status: "online",
                        fonte: "Cloudflare D1",
                        ervas: herbs.length,
                        banhos: baths.length,
                        defumacoes: smokes.length
                    });
                }

                const arquivo = await env.ASSETS.fetch(
                    new Request(
                        new URL("/data/catalogo.json", url)
                    )
                );

                if (!arquivo.ok) {
                    throw new Error("Catálogo auxiliar indisponível");
                }

                const catalogo = await arquivo.json();

                return json({
                    ...catalogo,
                    herbs,
                    baths,
                    smokes,
                    fonte: "Cloudflare D1"
                });

            } catch (error) {
                console.error("Erro no catálogo:", error);

                return json({
                    status: "erro",
                    mensagem: "Não foi possível consultar o catálogo"
                }, 503);
            }
        }

        if (url.pathname.startsWith("/api/")) {
            return json({ erro: "Rota não encontrada" }, 404);
        }

        return env.ASSETS.fetch(request);
    }
};
