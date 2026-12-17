// Turns a Sketchfab model id into a short-lived download link.
// The Sketchfab token stays on the server (Vercel env var SKETCHFAB_API_TOKEN);
// the browser only ever sees Sketchfab's signed file URL, which expires in minutes.
const MAX_DOWNLOAD = 60 * 1024 * 1024;

export default async function handler(req, res) {
  res.setHeader('Cache-Control', 'no-store');
  const uid = String(req.query.uid || '');
  if (!/^[0-9a-f]{32}$/.test(uid)) return res.status(400).json({ error: 'Unknown model id.' });
  const token = (process.env.SKETCHFAB_API_TOKEN || '').trim();
  if (!token) return res.status(503).json({ error: 'Sketchfab downloads are not set up on this site yet (SKETCHFAB_API_TOKEN is missing).' });
  let reply;
  try {
    reply = await fetch(`https://api.sketchfab.com/v3/models/${uid}/download`, { headers: { Authorization: `Token ${token}` } });
  } catch {
    return res.status(502).json({ error: 'Could not reach Sketchfab. Try again in a moment.' });
  }
  if (reply.status === 429) return res.status(429).json({ error: 'Sketchfab is rate-limiting downloads. Try again in a few minutes.' });
  if (!reply.ok) return res.status(reply.status === 404 ? 404 : 502).json({ error: `Sketchfab refused this download (HTTP ${reply.status}).` });
  const data = await reply.json();
  const asset = data.glb || data.gltf;
  if (!asset?.url) return res.status(422).json({ error: 'No glTF/GLB download is offered for this model.' });
  if ((asset.size || 0) > MAX_DOWNLOAD) return res.status(413).json({ error: 'This model is over the 60 MB download limit.' });
  let host;
  try { host = new URL(asset.url).hostname; } catch { host = ''; }
  if (!host.endsWith('.amazonaws.com') && !host.endsWith('.sketchfab.com')) return res.status(502).json({ error: 'Unexpected download host.' });
  return res.status(200).json({ url: asset.url, size: asset.size || 0, format: data.glb ? 'glb' : 'gltf' });
}
