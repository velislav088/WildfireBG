// SPDX-License-Identifier: GPL-3.0-or-later
// The baked terrain of the relief (T-088): static files under public/terrain/<name>/, served with
// the site, not by the API. The fetches live here with the others (agents/shared/conventions.md).

/** The folder of one baked landscape, under the site's base path. */
export function terrainBase(name: string): string {
  return `${import.meta.env.BASE_URL}terrain/${name}/`;
}

/** The landscape's meta.json, as parsed JSON. */
export async function fetchTerrainMeta(base: string): Promise<unknown> {
  const response = await fetch(`${base}meta.json`);
  if (!response.ok) throw new Error(`${base}meta.json: HTTP ${response.status}`);
  return response.json();
}

/** One of the landscape's PNG layers, as a blob to decode. */
export async function fetchTerrainImage(url: string): Promise<Blob> {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`${url}: HTTP ${response.status}`);
  return response.blob();
}
