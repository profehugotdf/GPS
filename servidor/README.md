# Servidor del grupo de Rumbo

Un Worker de Cloudflare (`rumbo-grupo`) con una base D1. Lo usan el grupo en vivo, el guardián, la búsqueda y el seguimiento.
Rumbo lo busca en `https://rumbo-grupo.hugo-corbalan.workers.dev` (constante `GSRV` de `index.html`).

## Instalarlo desde el panel de Cloudflare

1. **Base**: D1 SQL database → Create Database → nombre `rumbo-grupo` → Create. No hay que crear tablas: las crea el servidor.
2. **Worker**: Workers & Pages → Create application → Start with Hello World! → Get started → nombre **`rumbo-grupo`** (tiene que ser ese) → Deploy.
3. **Enlazar la base**: en el Worker → Bindings → Add binding → D1 database → Variable name **`DB`** (mayúsculas) → elegir `rumbo-grupo` → Add binding.
4. **Código**: en el Worker → Edit code → borrar todo, pegar `rumbo-grupo.js` → Deploy.
5. **Probar**: abrir `https://rumbo-grupo.hugo-corbalan.workers.dev/v1/health`. Tiene que decir `{"healthy":true}`.

Si se cambia `rumbo-grupo.js`, hay que volver a pegarlo (paso 4): subirlo a GitHub no lo actualiza.
