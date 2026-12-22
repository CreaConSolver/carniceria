# Control Carnicería — contexto del proyecto

Documento para continuar el trabajo en otra conversación de Claude. Estado a 19/12/2026.

## 1. Qué es y para quién
- App de control para la carnicería del cuñado de Cristian (Vigo). Un solo empleado en mostrador. Cada venta queda registrada (peso, precio, forma de pago). El administrador ve informes, stock, pedidos y cierres de caja.
- Es una PWA estática, sin servidor: https://carniceria.creaconsolver.com (repo `CreaConSolver/carniceria`, rama `main`; Coolify la publica sola en cada push. Ya no se usan GitHub Pages ni `FCris37/carniceria`).
- **Los datos se guardan en el navegador de cada dispositivo (localStorage). No se comparten entre PC, tablet y móvil.** La nube (Supabase) es la siguiente fase y aún no existe.
- Dispositivos de prueba: tablet BQ Aquaris M10 (Android 5.1, Chrome 46) y el PC del cuñado. También abre en móvil, aunque no está optimizada para pantalla pequeña.
- Cristian habla español y prefiere respuestas directas y concisas.

## 2. Estructura técnica (importante)
- En el repo, `index.html` en la raíz es el resultado **compilado** (ES5 + CSS compatible con Chrome 46). No se edita a mano.
- El código fuente moderno está en `fuente/index.html`, el CSS compatible en `fuente/compat.css` y el script de compilación en `fuente/build.py`.
- `build.py` hace: sustituye el CSS por `compat.css` (sin variables CSS, grid ni gap, porque Chrome 46 no los soporta), reescribe unas pocas funciones (`Intl`, `toLocale…`), añade polyfills, pasa el JS por Babel (preset-env, chrome 38) con regenerator-runtime y compila también `sw.js`.
- `build.py` usa rutas relativas al repo: lee `fuente/` y escribe `index.html` y `sw.js` en la raíz. Herramientas en `fuente/package.json` (`npm install` dentro de `fuente/`). Pasos en `fuente/README.md`.
- **Regla importante:** todo CSS nuevo hay que añadirlo en **dos sitios**: el `<style>` de `fuente/index.html` y `fuente/compat.css`. El compilado usa solo `compat.css`. No usar variables CSS, grid ni `gap` en el compat.
- El patrón `(async function(){` lo usa `build.py` para insertar polyfills. En el resto del código se escribe `async function (){` (con espacio) para no confundirlo.
- Comprobar siempre ES5 con `acorn` (`ecmaVersion: 5`) y probar con Playwright en un servidor local (`python3 -m http.server`), bloqueando las rutas de Google Fonts.
- Despliegue: `git add -A && git commit && git push origin main`; Coolify publica en https://carniceria.creaconsolver.com. Después, recargar con Ctrl+F5.
- **Web pública (boceto):** carpeta `web/`, publicada en https://carniceria.creaconsolver.com/web/. Es HTML suelto, no se compila y no depende de la app. Lleva `noindex` y datos inventados (la lista está al final de la propia página).

## 3. Datos (adaptador local sobre localStorage `carniceria.datos.v1`)
- Colecciones: `products`, `sales`, `refunds`, `closings`, `moves`, `orders`, `reviews`, `clients`, `invoices`, `settings` (doc `biz` con los datos del negocio).
- Helpers: `_export`, `_import`, `_clear(nombres)`, `_next(nombre)` (contadores correlativos: `sales`, `invoices_F`, `invoices_R`), `_demo(mapa)`, `_undemo()` (borra ids que empiezan por `demo_`).
- Ventas: `{ts, day, num, items:[{pid,name,kind,qty,price,total}], total, method(efectivo|tarjeta), by, voided, invoiceId?, invoiceNum?}`. El número de ticket sale como `T-000001`.
- Devoluciones (`refunds`): `{ts, day, saleId, num, items:[{li,pid,name,kind,qty,price,total}], total, method(igual al de la venta), reason, note, restock, by}`.
- Facturas (`invoices`): `{serie F|R, num, ts, day, client{id,name,nif,addr,email}, saleIds, tickets, lines[{name,kind,qty,price,total,iva,ticket}], groups[{rate,base,cuota,gross}], base, iva, total, status emitida|rectificada, rectOf?, rectNum?}`.
- Cantidades: kg se guardan en kg (200 g = 0,2). Los precios de ticket llevan IVA incluido.

## 4. Qué hace la app hoy
**Modo mostrador (empleado):** Vender, Pedidos, Mercancía, Cerrar caja (arqueo a ciegas).
- Panel de venta con teclado numérico propio (solo aparece al tocar un campo; en PC se escribe con el teclado físico).
- Cobro en efectivo: se escribe lo entregado y sale cuánto devolver. No hay Bizum (solo efectivo y tarjeta).
- **Devolver un ticket:** lista todos los tickets de hoy, devolución total o parcial, siempre por el mismo medio de pago, con motivo (error al cobrar, el cliente devuelve, otro con nota obligatoria) y opción de reponer stock. Desde 50 € pide el PIN de administrador.
- **Anular última venta** (con motivo).
- **¿Pide factura?:** al cobrar, el empleado elige o crea el cliente y se emite la factura de ese ticket al momento.

**Modo administrador** (botón "Modo administrador", PIN de 4 dígitos que se crea la primera vez en cada dispositivo; hash djb2 en `carniceria.pin`). En PC se muestra al 85 % (zoom).
- Pestañas: Revisar (avisos, incluidas devoluciones), Informes (con descarga CSV para Excel, `;` y coma decimal), Ventas, Devoluciones, Facturas, Stock, Pedidos, Caja, Productos (con IVA 4/10/21 % por producto).
- **Facturas** (sub-pestañas Nueva factura / Emitidas / Clientes / Ajustes): selección de varios tickets, buscador por nº de ticket o importe, paginación de 30 en 30, clientes con NIF, factura con desglose de IVA, impresión A4 y formato ticket 80 mm, "Descargar PDF" (abre imprimir y se elige Guardar como PDF), email con `mailto:` (el PDF se adjunta a mano), y rectificativa R-000001 (solo administrador). El ticket facturado queda como "Facturado F-…" y ya no se puede devolver ni anular hasta rectificar. Mientras el NIF del negocio esté vacío, la factura sale con el aviso SIMULACRO.
- Botones de datos de prueba (7 días de ventas, cierres con descuadre, devoluciones, pedidos) y de borrado.

## 5. Decisiones tomadas con Cristian
- La devolución la hace el **empleado** (no solo el administrador); el administrador tiene una pestaña con avisos y listado. PIN a partir de 50 €. Sin límite de 10 tickets: puede devolver cualquiera de los de hoy.
- "Jefe" pasó a llamarse **Administrador** (el código interno aún usa la clave `jefe`).
- La factura al cobrar la emite el empleado; rectificar es solo del administrador.
- Los datos de facturación son para simulacros con clientes inventados hasta que el cuñado y su gestor confirmen.

## 6. Pendiente / siguiente
1. **Aprobación del cuñado** de su lista de 7 peticiones (anular/devolver, mismo medio de pago, informes/PIN, facturar, formatos de factura, estado del ticket facturado).
2. **Nube (Supabase):** autenticación y roles (empleado/administrador), datos compartidos entre dispositivos, numeración de facturas única y legal.
3. **Facturación real:** datos fiscales del negocio, tipos de IVA confirmados por el gestor, qué hacer con el ticket facturado (ahora queda marcado, no se borra), programa de facturación que ya use el cuñado.
4. **Verifactu:** se anunció un aplazamiento a octubre de 2028, pero la ley no estaba cerrada cuando se investigó. Hay que consultarlo con el gestor antes de emitir facturas reales.
5. **Hardware:** modelo de báscula (Chrome 46 no lee básculas serie) y de datáfono (hoy las devoluciones con tarjeta solo se registran; el dinero se devuelve en el datáfono) e impresora de tickets.
6. Más informes si el cuñado los pide. Móvil: no está optimizada.

## 7. Notas legales (a confirmar por el gestor)
- Un ticket vale como factura simplificada hasta 400 € con IVA incluido. La factura completa necesita datos del cliente. La rectificativa se puede emitir dentro de 4 años.
- Tipos de IVA supuestos: 10 % carne y embutidos, 4 % huevos. **No verificados.**

## 8. Documento de requisitos
Hay un documento con las peticiones del cuñado y la propuesta: https://claude.ai/artifact/SYyBDjNH9Mjt8toqTLQRJY (todavía dice "solo administrador" en devoluciones; se decidió que también el empleado).
