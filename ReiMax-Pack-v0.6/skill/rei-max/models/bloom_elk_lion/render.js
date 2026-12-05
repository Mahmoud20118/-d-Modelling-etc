// render: 4 views + head close-up into this folder. Run after the 4 build scripts in the same scene (node run_headless.mjs build_0*.js render.js).
const dir = '~/.claude/skills/rei-max/models/bloom_elk_lion/';
await forma.export(dir + 'render.png', { size: 1000, views: ['front', 'side', '3q', 'back'] });
await forma.export(dir + 'render_head.png', { size: 900, parts: ['head_*'], views: ['front', 'side'] });
return String(await forma.inspect('tris')).slice(0, 300);
