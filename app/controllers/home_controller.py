"""AvnoraPy - Home Controller."""
from typing import Any
from core.extras import Health


class HomeController:
    def health(self, req: dict[str, Any], res: dict[str, Any], _next: Any = None) -> dict[str, Any]:
        return Health.check()

    def index(self, req: dict[str, Any], res: dict[str, Any], _next: Any = None) -> str:
        return """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>AvnoraPy — Engineering What's Next.</title>
  <style>
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body { background: #0B0D0E; color: #F3F5F6; font-family: Inter, system-ui, sans-serif; min-height: 100vh; display: flex; align-items: center; justify-content: center; padding: 2rem; }
    .card { max-width: 680px; width: 100%; background: #131619; border: 1px solid #23282E; border-radius: 16px; padding: 2.5rem; box-shadow: 0 24px 64px rgba(0,0,0,.45); }
    .badge { display: inline-block; font-size: .75rem; font-weight: 700; letter-spacing: .08em; color: #60A5FA; background: rgba(59,130,246,.12); border: 1px solid rgba(59,130,246,.3); padding: .35rem .75rem; border-radius: 999px; margin-bottom: 1.25rem; }
    h1 { font-size: 2.25rem; font-weight: 800; letter-spacing: -.03em; margin-bottom: .6rem; }
    h1 span { color: #3B82F6; }
    p { color: #9CA3AF; line-height: 1.6; margin-bottom: 1.75rem; }
    .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: .85rem; margin-bottom: 1.75rem; }
    .tile { background: #0B0D0E; border: 1px solid #1F242A; border-radius: 10px; padding: 1rem; }
    .tile strong { display: block; font-size: .85rem; color: #F3F5F6; margin-bottom: .25rem; }
    .tile span { font-size: .8rem; color: #9CA3AF; }
    .actions { display: flex; gap: .75rem; flex-wrap: wrap; }
    a { text-decoration: none; font-size: .875rem; font-weight: 600; padding: .65rem 1.1rem; border-radius: 8px; }
    .primary { background: #3B82F6; color: #fff; }
    .ghost { background: #1B2026; color: #E5E7EB; border: 1px solid #2A3139; }
    code { color: #93C5FD; font-family: ui-monospace, monospace; }
  </style>
</head>
<body>
  <div class="card">
    <div class="badge">AVNORA · PYTHON FRAMEWORK</div>
    <h1>Avnora<span>Py</span> is running.</h1>
    <p>Engineering What's Next. Zero-bloat Python web framework with SQLite QueryBuilder, Bearer Auth, RBAC Gate, JWT, 2FA TOTP, and 150+ built-in capabilities.</p>
    <div class="grid">
      <div class="tile"><strong>CLI</strong><span><code>py avnora help</code></span></div>
      <div class="tile"><strong>Migrations</strong><span><code>py avnora migrate</code></span></div>
      <div class="tile"><strong>Tests</strong><span><code>py avnora test</code></span></div>
    </div>
    <div class="actions">
      <a class="primary" href="/health">Health Check (/health)</a>
      <a class="ghost" href="javascript:location.reload()">Refresh</a>
    </div>
  </div>
</body>
</html>"""
