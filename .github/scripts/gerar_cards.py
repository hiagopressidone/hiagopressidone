#!/usr/bin/env python3
"""Gera stats.svg e langs.svg do perfil com dados REAIS da API do GitHub.
Uso: GH_TOKEN=<token> python3 gerar_cards.py [pasta_saida]
Sem token, usa a API pública (sujeita a rate limit)."""
import json, os, sys, urllib.request

USER = "hiagopressidone"
ORG = "sistema-colmeia"
TOKEN = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN") or ""
OUT = sys.argv[1] if len(sys.argv) > 1 else "."

def req(url, data=None):
    r = urllib.request.Request(url, data=data)
    r.add_header("Accept", "application/vnd.github+json")
    r.add_header("User-Agent", "gerador-de-cards-colmeia")
    if TOKEN:
        r.add_header("Authorization", f"Bearer {TOKEN}")
    with urllib.request.urlopen(r, timeout=60) as resp:
        return json.loads(resp.read().decode())

def graphql(query):
    body = json.dumps({"query": query}).encode()
    return req("https://api.github.com/graphql", data=body)["data"]

g = graphql(f'''{{ user(login:"{USER}"){{
  contributionsCollection{{ totalCommitContributions
    contributionCalendar{{ totalContributions }} }}
  followers{{ totalCount }} }} }}''')["user"]
contrib = g["contributionsCollection"]["contributionCalendar"]["totalContributions"]
commits = g["contributionsCollection"]["totalCommitContributions"]
seguidores = g["followers"]["totalCount"]

def repos(owner, is_org):
    out, page = [], 1
    while True:
        url = f"https://api.github.com/{'orgs' if is_org else 'users'}/{owner}/repos?per_page=100&page={page}"
        batch = req(url)
        out += batch
        if len(batch) < 100:
            return out

meus = [r for r in repos(USER, False) if not r['private']]
da_org = [r for r in repos(ORG, True) if not r['private']]
todos = meus + da_org
estrelas = sum(r["stargazers_count"] for r in todos)
n_repos = len(todos)

langs = {}
for r in todos:
    if r["fork"]:
        continue
    for k, v in req(r["languages_url"]).items():
        langs[k] = langs.get(k, 0) + v
total_bytes = sum(langs.values()) or 1
ranking = sorted(langs.items(), key=lambda x: -x[1])

CORES = {"Python": "#3572A5", "TypeScript": "#3178C6", "HTML": "#E34C26",
         "JavaScript": "#F1E05A", "CSS": "#663399", "Shell": "#89E051",
         "PowerShell": "#012456", "Batchfile": "#C1F12E"}
def cor(nome): return CORES.get(nome, "#8B949E")

BG, TITULO, TEXTO, SUB = "#1A1B27", "#70A5FD", "#A9B1D6", "#38BDAE"
def esc(s): return s.replace("&", "&amp;").replace("<", "&lt;")

linhas = [("⭐", "Estrelas recebidas", estrelas),
          ("📦", "Repositórios públicos (pessoal + org)", n_repos),
          ("👥", "Seguidores", seguidores),
          ("🔥", "Contribuições no último ano", contrib),
          ("💻", "Commits no último ano", commits)]
rows = ""
for i, (emoji, rotulo, valor) in enumerate(linhas):
    y = 58 + i * 26
    rows += (f'<text x="25" y="{y}" font-size="14">{emoji}</text>'
             f'<text x="52" y="{y}" fill="{TEXTO}">{esc(rotulo)}</text>'
             f'<text x="470" y="{y}" fill="{SUB}" font-weight="bold" text-anchor="end">{valor}</text>')
stats = f'''<svg xmlns="http://www.w3.org/2000/svg" width="495" height="195" viewBox="0 0 495 195">
<rect width="495" height="195" rx="6" fill="{BG}"/>
<text x="25" y="32" font-family="Segoe UI, Ubuntu, sans-serif" font-size="17" font-weight="bold" fill="{TITULO}">Hiago Pressidone — GitHub em números</text>
<g font-family="Segoe UI, Ubuntu, sans-serif" font-size="13.5">{rows}</g>
</svg>'''

seg, x = "", 25.0
largura = 445.0
for nome, b in ranking:
    w = largura * b / total_bytes
    if w >= 1:
        seg += f'<rect x="{x:.1f}" y="52" width="{w:.1f}" height="10" fill="{cor(nome)}"/>'
    x += w
legenda, colunas = "", ranking[:6]
for i, (nome, b) in enumerate(colunas):
    cx = 25 + (i % 3) * 155
    cy = 92 + (i // 3) * 30
    pct = 100 * b / total_bytes
    legenda += (f'<circle cx="{cx + 5}" cy="{cy - 4}" r="5" fill="{cor(nome)}"/>'
                f'<text x="{cx + 16}" y="{cy}" fill="{TEXTO}">{esc(nome)} {pct:.1f}%</text>')
langs_svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="495" height="170" viewBox="0 0 495 170">
<rect width="495" height="170" rx="6" fill="{BG}"/>
<text x="25" y="32" font-family="Segoe UI, Ubuntu, sans-serif" font-size="17" font-weight="bold" fill="{TITULO}">Linguagens mais usadas</text>
{seg}
<g font-family="Segoe UI, Ubuntu, sans-serif" font-size="13">{legenda}</g>
</svg>'''

with open(os.path.join(OUT, "stats.svg"), "w") as f: f.write(stats)
with open(os.path.join(OUT, "langs.svg"), "w") as f: f.write(langs_svg)
print(f"OK estrelas={estrelas} repos={n_repos} seguidores={seguidores} contrib={contrib} commits={commits}")
print("Linguagens:", ", ".join(f"{k} {100*v/total_bytes:.1f}%" for k, v in ranking))
