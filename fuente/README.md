# Compilar la app

El `index.html` y el `sw.js` de la raíz son el resultado compilado (ES5, para Chrome 46). No se editan a mano: se cambia lo de `fuente/` y se compila.

## Requisitos
- Python 3 y Node.js (con npm).

## Pasos
```sh
cd fuente
npm install          # solo la primera vez: Babel, regenerator-runtime y acorn
python3 build.py     # lee fuente/ y escribe index.html y sw.js en la raíz
```

## Comprobar
1. Que el compilado es ES5 (no debe dar error):
   ```sh
   node -e "const a=require('./node_modules/acorn'),fs=require('fs');for(const f of ['../index.html','../sw.js']){let s=fs.readFileSync(f,'utf8');const b=f.endsWith('.html')?[...s.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(m=>m[1]):[s];b.forEach(x=>a.parse(x,{ecmaVersion:5}));console.log('ES5 OK',f)}"
   ```
2. Probarlo en local: `cd .. && python3 -m http.server` y abrir http://localhost:8000 (con Playwright, bloquear las rutas de Google Fonts).

## Publicar
```sh
cd ..
git add -A && git commit -m "..." && git push origin main
```
Coolify publica cada push a `main` en https://carniceria.creaconsolver.com. En el dispositivo, recargar con Ctrl+F5.

## Recordatorio
Todo CSS nuevo va en dos sitios: el `<style>` de `fuente/index.html` y `fuente/compat.css` (sin variables CSS, grid ni `gap`).
