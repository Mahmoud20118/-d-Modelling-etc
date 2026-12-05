// run after the five build scripts (same scene): 4-view render, head close-up, triangle report. Output next to the scripts.
const OUT = '~/.claude/skills/rei-max/models/ash_phoenix/';
await forma.export(OUT + 'render.png', { size: 1000, views: ['front', 'side', '3q', 'back'] });
await forma.export(OUT + 'render_head.png', { size: 1000, parts: ['head_*'], views: ['front', 'side', '3q', 'back'] });
return { tris: String(await forma.inspect('tris:7000')).split('\n').slice(0, 3) };
