# Kò Sí Ewé, Kò Sí Òrìṣà — O Axé das Folhas

Biblioteca de estudo de Pedro Bonomo. Versão 0.1, HTML/CSS/JS sem dependências. Acervo inicial extraído do Word `Ko_si_ewe_Pedro_Bonomo.docx`: 180 fichas, 50 finalidades de banho, 30 de defumação. Correspondências preliminares, não receitas validadas. Não há fotografias incorporadas; fichas contêm links de pesquisa e campo para URL de foto. Use imagens licenciadas, corretamente identificadas e com créditos na evidência.

## Abrir e publicar
1. Descompacte o ZIP. Abra `index.html` no navegador para testar; para armazenamento local confiável use um servidor local (`python -m http.server 8000` na pasta, depois http://localhost:8000).
2. Crie um repositório `ko-si-ewe` no GitHub. Se for usar Pages gratuito, o repositório deve ser público. O site e o acervo publicado podem ser lidos por outras pessoas.
3. Envie `index.html`, `style.css`, `app.js`, a pasta `data`, `README.md` e `.nojekyll` para a raiz da branch `main`, mantendo a estrutura de pastas.
4. Settings > Pages > Build and deployment > Source: Deploy from a branch > main > /(root) > Save. Use a URL fornecida pelo GitHub.

## Cadastrar e publicar conteúdo
- Gerenciar > Cadastrar nova erva, banho ou defumação. Para editar, abra o registro e clique em Editar. As alterações salvam localmente no navegador.
- Gerenciar > Exportar catalogo.js (GitHub). Substitua `data/catalogo.js` no repositório e faça commit. Para manter a cópia JSON de intercâmbio atualizada, exporte também `catalogo.json` e substitua `data/catalogo.json`.
- `data/catalogo.js` é a fonte carregada pelo site. Não publique o backup pessoal. Ao mudar de navegador, importe o catálogo JSON ou o backup pessoal. Uma cópia local previamente editada tem prioridade sobre os dados distribuídos; para atualizar, exporte suas alterações antes e importe a versão JSON desejada. Não limpe os dados do site sem fazer backup.
- O cadastro não é uma administração autenticada: visitantes só alteram suas próprias cópias locais. Anotações, favoritos e composições não são sincronizados e não são criptografados; backup pessoal deve ficar fora do repositório. Se precisar de login real, privacidade ou sincronização, será necessário adicionar backend/autenticação e regras de acesso (por exemplo Supabase com RLS).
- Não inclua segredos ou tokens de GitHub no JavaScript.

## Estrutura
- `index.html`: estrutura e navegação.
- `style.css`: verde-floresta #173C2B, dourado #D4B675, marfim #F3E8D2.
- `app.js`: rotas, filtros, edição, armazenamento, importação/exportação.
- `data/catalogo.js`: dados publicados.
- `data/catalogo.json`: cópia para intercâmbio/importação.

Esu = Orixá; Exu = entidade. Não ingerir preparações rituais, não usar ou queimar plantas tóxicas/desconhecidas. Não inferir efeitos físicos ou mediúnicos comprovados a partir de associações religiosas.
