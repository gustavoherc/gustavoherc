"""Gera o card de estatisticas roxo (dist/stats.svg) a partir da API do GitHub.

Roda na GitHub Action. Localmente: python stats.py --exemplo (usa dados ficticios).
"""
import datetime as dt
import json
import os
import sys
import urllib.request

USUARIO = os.environ.get("USUARIO", "gustavoherc")
SAIDA = os.environ.get("SAIDA", "dist/stats.svg")

CONSULTA = """
query($login: String!) {
  user(login: $login) {
    createdAt
    followers { totalCount }
    repositories(ownerAffiliations: OWNER, privacy: PUBLIC, first: 100) {
      totalCount
      nodes { stargazerCount }
    }
    contributionsCollection {
      totalCommitContributions
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount } }
      }
    }
  }
}
"""


def buscar():
    token = os.environ["GITHUB_TOKEN"]
    corpo = json.dumps({"query": CONSULTA, "variables": {"login": USUARIO}}).encode()
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=corpo,
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req) as r:
        dados = json.load(r)
    if "errors" in dados:
        sys.exit(f"Erro da API: {dados['errors']}")
    u = dados["data"]["user"]
    dias = [
        (d["date"], d["contributionCount"])
        for w in u["contributionsCollection"]["contributionCalendar"]["weeks"]
        for d in w["contributionDays"]
    ]
    return {
        "contribuicoes": u["contributionsCollection"]["contributionCalendar"]["totalContributions"],
        "commits": u["contributionsCollection"]["totalCommitContributions"],
        "repos": u["repositories"]["totalCount"],
        "estrelas": sum(n["stargazerCount"] for n in u["repositories"]["nodes"]),
        "seguidores": u["followers"]["totalCount"],
        "dias": dias,
    }


def exemplo():
    hoje = dt.date.today()
    dias = [((hoje - dt.timedelta(days=i)).isoformat(), (i * 7) % 5 if i % 3 else 0) for i in range(365)][::-1]
    return {"contribuicoes": 87, "commits": 64, "repos": 4, "estrelas": 2, "seguidores": 4, "dias": dias}


def sequencias(dias):
    hoje = dt.date.today().isoformat()
    # ignora dias futuros que o calendario as vezes traz
    dias = [d for d in dias if d[0] <= hoje]
    maior = atual = 0
    for _, n in dias:
        atual = atual + 1 if n > 0 else 0
        maior = max(maior, atual)
    # sequencia atual: conta de tras pra frente; hoje sem commit ainda nao quebra
    seq = 0
    for i, (data, n) in enumerate(reversed(dias)):
        if n > 0:
            seq += 1
        elif i == 0:
            continue
        else:
            break
    return seq, maior


def svg(d):
    seq, maior = sequencias(d["dias"])
    ultimos = [n for _, n in d["dias"] if _ <= dt.date.today().isoformat()][-30:]
    topo = max(ultimos + [1])

    stats = [
        ("CONTRIBUIÇÕES", d["contribuicoes"]),
        ("COMMITS", d["commits"]),
        ("SEQUÊNCIA ATUAL", f"{seq} dia{'s' if seq != 1 else ''}"),
        ("MAIOR SEQUÊNCIA", f"{maior} dia{'s' if maior != 1 else ''}"),
        ("REPOSITÓRIOS", d["repos"]),
        ("ESTRELAS", d["estrelas"]),
    ]

    blocos = []
    for i, (rotulo, valor) in enumerate(stats):
        col, lin = i % 3, i // 3
        x, y = 36 + col * 168, 92 + lin * 92
        atraso = f"{i * 0.12:.2f}s"
        blocos.append(
            f'<g class="entra" style="animation-delay:{atraso}">'
            f'<rect x="{x}" y="{y}" width="156" height="78" rx="12" fill="#a78bfa" fill-opacity="0.07" stroke="#a78bfa" stroke-opacity="0.18"/>'
            f'<text x="{x + 16}" y="{y + 30}" class="mono" font-size="10.5" font-weight="700" fill="#8b7fbf" letter-spacing="1.4">{rotulo}</text>'
            f'<text x="{x + 16}" y="{y + 62}" class="sans" font-size="26" font-weight="800" fill="#f5f3ff">{valor}</text>'
            f"</g>"
        )

    # grafico dos ultimos 30 dias
    gx, gy, gl, ga = 584, 92, 300, 170
    passo = gl / len(ultimos)
    barras = []
    for i, n in enumerate(ultimos):
        h = max(4, (n / topo) * (ga - 30)) if n else 4
        cor = "#c084fc" if n else "#2a1f45"
        barras.append(
            f'<rect x="{gx + i * passo + 1:.1f}" y="{gy + ga - h:.1f}" width="{passo - 3:.1f}" height="{h:.1f}" rx="2" fill="{cor}">'
            f'<animate attributeName="height" from="0" to="{h:.1f}" dur="0.8s" begin="{i * 0.03:.2f}s" fill="freeze"/>'
            f'<animate attributeName="y" from="{gy + ga}" to="{gy + ga - h:.1f}" dur="0.8s" begin="{i * 0.03:.2f}s" fill="freeze"/>'
            f"</rect>"
        )

    atualizado = dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=3)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="920" height="300" viewBox="0 0 920 300" role="img" aria-label="Estatísticas de {USUARIO} no GitHub">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#0c0916"/><stop offset="1" stop-color="#150d26"/></linearGradient>
    <radialGradient id="luz" cx="0.85" cy="0" r="0.7"><stop offset="0" stop-color="#7c3aed" stop-opacity="0.35"/><stop offset="1" stop-color="#7c3aed" stop-opacity="0"/></radialGradient>
    <linearGradient id="borda" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#c084fc" stop-opacity="0.6"/><stop offset="0.5" stop-color="#7c3aed" stop-opacity="0.12"/><stop offset="1" stop-color="#a78bfa" stop-opacity="0.5"/></linearGradient>
    <style>
      .sans {{ font-family: 'Segoe UI', 'Helvetica Neue', Helvetica, Arial, sans-serif; }}
      .mono {{ font-family: 'Cascadia Code', 'JetBrains Mono', Consolas, 'Courier New', monospace; }}
      .entra {{ animation: entra .7s ease-out both; }}
      @keyframes entra {{ from {{ opacity: 0; }} to {{ opacity: 1; }} }}
      .pulso {{ animation: pulso 2.4s ease-in-out infinite; }}
      @keyframes pulso {{ 0%,100% {{ opacity: .35; }} 50% {{ opacity: 1; }} }}
    </style>
  </defs>
  <rect x="1" y="1" width="918" height="298" rx="20" fill="url(#bg)"/>
  <rect x="1" y="1" width="918" height="298" rx="20" fill="url(#luz)"/>
  <rect x="1.5" y="1.5" width="917" height="297" rx="20" fill="none" stroke="url(#borda)"/>

  <circle cx="44" cy="50" r="5" fill="#c084fc" class="pulso"/>
  <text x="58" y="55" class="mono" font-size="13" font-weight="700" fill="#d8b4fe" letter-spacing="2.5">GITHUB IN NUMBERS</text>
  <text x="884" y="55" text-anchor="end" class="mono" font-size="11" fill="#6d5fa0">atualizado {atualizado:%d/%m %H:%M}</text>

  {''.join(blocos)}

  <text x="{gx}" y="80" class="mono" font-size="10.5" font-weight="700" fill="#8b7fbf" letter-spacing="1.4">ÚLTIMOS 30 DIAS</text>
  <rect x="{gx}" y="{gy + ga + 1}" width="{gl}" height="1" fill="#a78bfa" fill-opacity="0.25"/>
  {''.join(barras)}
</svg>
"""


if __name__ == "__main__":
    dados = exemplo() if "--exemplo" in sys.argv else buscar()
    os.makedirs(os.path.dirname(SAIDA) or ".", exist_ok=True)
    with open(SAIDA, "w", encoding="utf-8") as f:
        f.write(svg(dados))
    print("Gerado:", SAIDA)
