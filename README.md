# Zonificación Sísmica CR2025 — Provisional

<img width="1017" height="451" alt="image" src="https://github.com/user-attachments/assets/bf570d8a-fde2-4b64-bd1f-387834e2d6e8" />

Repositorio preparado para publicar el visor interactivo con GitHub Pages.

## Sitio web

https://asoto59g.github.io/Zonificacion_Sismica_CR2025Provisional/

La página principal está en [`index.html`](./index.html). La capa liviana usada por el visor está en
[`data/zonificacion_distritos_4326_simplificada.geojson`](./data/zonificacion_distritos_4326_simplificada.geojson).

Para GitHub Pages: Settings > Pages > Deploy from a branch, seleccione la rama principal y la carpeta `/ (root)`.

## Contenido

- `index.html`: visor Leaflet con fondo Google Satellite Hybrid/Satellite.
- `data/`: datos distritales y capas de zonificación.
- `mapas/`: mapas provisionales PDF y PNG.
- `documentos/`: tabla fuente y archivo de metadatos.
- `scripts/`: script utilizado para generar la cartografía provisional.

## Advertencia

La información es **provisional**. Debe consultarse el Código Sísmico oficial vigente y confirmado antes de diseñar,
construir o tomar decisiones de ingeniería. Los mosaicos de Google utilizados por el visor están sujetos a los términos
aplicables de Google Maps/Google Earth.

## Archivos grandes

Los archivos GeoJSON/GPKG completos y los PDF se configuraron para GitHub LFS. La capa liviana usada por GitHub Pages
no usa LFS para que pueda cargarse directamente desde el sitio.
