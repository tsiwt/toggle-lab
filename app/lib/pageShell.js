'use strict';

function pageShell({ title, body }) {
  return `<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>${title}</title>
<style>
  body { font-family: system-ui, -apple-system, sans-serif; max-width: 420px; margin: 64px auto; color: #1a1a2e; padding: 0 16px; }
  label { display: block; margin-bottom: 14px; font-size: 14px; }
  input { display: block; width: 100%; padding: 10px; margin-top: 4px; box-sizing: border-box; border: 1px solid #ccc; border-radius: 6px; }
  button { padding: 10px 18px; background: #1a1a2e; color: white; border: none; border-radius: 6px; cursor: pointer; font-size: 14px; }
  button:hover { opacity: 0.9; }
  h1 { font-size: 22px; }
  .tag { display: inline-block; font-size: 11px; letter-spacing: 0.04em; text-transform: uppercase; color: #888; border: 1px solid #ddd; border-radius: 999px; padding: 2px 10px; margin-bottom: 16px; }
</style>
</head>
<body>
${body}
</body>
</html>
`;
}

module.exports = { pageShell };
