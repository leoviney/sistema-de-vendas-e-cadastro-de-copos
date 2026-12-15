# Configuração da loja

O catálogo público recebe os pedidos pelo Supabase. O cliente também pode abrir
o pedido preparado no WhatsApp. O painel da loja fica na página **Painel da loja**
e exige login.

## 1. Preparar o banco

1. Crie um projeto no Supabase.
2. No **SQL Editor**, execute o conteúdo de `supabase_schema.sql`.
3. O script cria as tabelas, as permissões e dois produtos iniciais (Stanley
   470 ml e Copo 4x1). Depois, o painel permite editar, adicionar e
   indisponibilizar produtos.

O catálogo público só pode consultar produtos ativos e inserir pedidos novos.
Somente a chave administrativa do servidor pode consultar pedidos e editar o
catálogo.

## 2. Configurar as chaves

No Streamlit Community Cloud, abra **App settings → Secrets**. Para executar
localmente, crie `.streamlit/secrets.toml` (essa configuração está no
`.gitignore`). Preencha os mesmos valores nos dois locais:

```toml
SUPABASE_URL = "URL do projeto Supabase"
SUPABASE_ANON_KEY = "chave pública/anon do projeto"
SUPABASE_SERVICE_ROLE_KEY = "chave service_role privada do projeto"
ADMIN_USERNAME = "usuario-da-loja"
ADMIN_PASSWORD = "defina-uma-senha-forte"
```

Use a URL e as chaves da área **Project Settings → API** do Supabase. A chave
`SUPABASE_SERVICE_ROLE_KEY` ignora as regras de acesso do banco: mantenha-a
somente nos Secrets do servidor. Nunca a coloque no código, no navegador ou em
um repositório público. Não envie as chaves ou a senha por mensagens.

## 3. Operar a loja

- Execute `streamlit run app.py` ou publique `app.py` no Streamlit Community
  Cloud.
- Abra **Painel da loja** na navegação do app e entre com o usuário e a senha
  configurados.
- Em **Catálogo**, adicione ou edite modelos, cores, capacidades em ml,
  disponibilidade e opção de caixa de acetato.
- Em **Pedidos**, acompanhe os pedidos recebidos e atualize o status.

Se as chaves ainda não estiverem configuradas, o app informa o que falta e não
simula que um pedido foi salvo.
