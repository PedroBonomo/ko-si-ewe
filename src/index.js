
const MODEL = "@cf/google/gemma-4-26b-a4b-it";

export default {
    async fetch(request, env) {
        const url = new URL(request.url);

        // Teste do banco de dados
        if (url.pathname === "/api/status") {
            try {
                await env.DB.prepare("SELECT 1").first();

                return Response.json({
                    status: "online",
                    database: "conectado",
                    ai_binding: Boolean(env.AI)
                });
            } catch {
                return Response.json({
                    status: "erro",
                    database: "indisponivel"
                }, { status: 503 });
            }
        }

        // Teste temporário da inteligência artificial
        if (url.pathname === "/api/ia/teste") {

            if (request.method === "GET") {
                return new Response(
                    `<html lang="pt-BR">
                    <meta charset="utf-8">
                    <h2>Teste do Workers AI</h2>
                    <form method="POST">
                        <button>Executar teste da IA</button>
                    </form></html>`,
                    {
                        headers: {
                            "Content-Type": "text/html; charset=utf-8",
                            "Cache-Control": "no-store"
                        }
                    }
                );
            }

            if (request.method !== "POST") {
                return new Response("Método não permitido", {
                    status: 405
                });
            }

            if (request.headers.get("Origin") !== url.origin) {
                return new Response("Acesso negado", {
                    status: 403
                });
            }

            try {
                const resultado = await env.AI.run(MODEL, {
                    messages: [
                        {
                            role: "user",
                            content: "Responda em português com uma frase curta confirmando que a inteligência artificial do site O Axé das Folhas está funcionando."
                        }
                    ],
                    max_completion_tokens: 256,
                    temperature: 0.2
                });

                const resposta =
                    resultado.choices?.[0]?.message?.content
                    ?? resultado.response;

                if (typeof resposta !== "string" || !resposta.trim()) {
                    throw new Error("Resposta textual vazia");
                }

                return Response.json({
                    status: "online",
                    modelo: MODEL,
                    resposta
                }, {
                    headers: { "Cache-Control": "no-store" }
                });

            } catch (error) {
                console.error("Erro Workers AI:", error);

                return Response.json({
                    status: "erro",
                    mensagem: "Falha ao executar o modelo de IA"
                }, { status: 502 });
            }
        }

        return env.ASSETS.fetch(request);
    }
};
