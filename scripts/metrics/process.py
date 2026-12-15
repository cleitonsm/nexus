"""Metricas de processo do Nexus a partir do git (sem rede).

Uso: python3 process.py <raiz-do-repo> <pasta-de-saida>

- por PR mesclado na main (first-parent): branch, tipo, datas, commits,
  arquivos, linhas e camadas tocadas (propagacao da mudanca);
- por SPEC (pelos commits que citam SPEC-NNN ou pela branch do PR): camadas
  tocadas, arquivos e linhas de producao;
- churn por arquivo de producao, hotspots (churn x complexidade, abordagem de
  Tornhill) e acoplamento temporal (pares que mudam juntos).
Precisa de backend-cc-por-arquivo.json e frontend-cc-por-arquivo.json na
pasta de saida (gerados por py_static.py e ts_static.cjs).
"""
import json
import re
import subprocess
import sys
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path

SPEC_RE = re.compile(r"spec-?0*(\d{1,3})", re.I)


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True,
                          encoding="utf-8", errors="replace", check=True).stdout


def main_ref(repo) -> str:
    """Referência da main: `main` local ou, no checkout de um PR (HEAD destacado), `origin/main`."""
    for ref in ("main", "origin/main"):
        ok = subprocess.run(["git", "-C", str(repo), "rev-parse", "--verify", "--quiet", ref + "^{commit}"],
                            capture_output=True).returncode == 0
        if ok:
            return ref
    raise SystemExit("Nem 'main' nem 'origin/main' existem neste repositório. "
                     "Rode 'git fetch origin main' (no Actions: checkout com fetch-depth: 0).")


def area(path):
    p = path
    if p.startswith("backend/src/infrastructure/database/alembic/versions/"):
        return "migracao"
    for lay in ("domain", "application", "infrastructure", "api", "cli"):
        if p.startswith(f"backend/src/{lay}/"):
            return lay
    if p.startswith("backend/tests/"):
        return "testes-backend"
    if p.startswith("frontend/src/") and (p.endswith(".spec.ts")):
        return "testes-frontend"
    if p.startswith("frontend/e2e/"):
        return "testes-frontend"
    if p.startswith("frontend/src/"):
        return "frontend"
    if p.startswith("docs/especificacao/"):
        return "especificacao"
    if p.startswith("docs/qa/relatorios/"):
        return "evidencias"
    if p.startswith("docs/"):
        return "docs"
    if p.startswith(("infra/", "compose", ".github/")):
        return "infra"
    if p.startswith("scripts/"):
        return "scripts"
    return "outros"


PROD = {"domain", "application", "infrastructure", "api", "cli", "migracao", "frontend"}


def numstat(repo, rev_range=None, commit=None):
    if commit:
        out = git(repo, "show", "--numstat", "--format=", commit)
    else:
        out = git(repo, "diff", "--numstat", rev_range)
    rows = []
    for line in out.splitlines():
        parts = line.split("\t")
        if len(parts) != 3:
            continue
        a, d, f = parts
        if "=>" in f:  # renomeacao: fica com o destino
            f = re.sub(r"\{[^}]*=> ([^}]*)\}", r"\1", f).replace("//", "/")
            if " => " in f:
                f = f.split(" => ")[1]
        rows.append((0 if a == "-" else int(a), 0 if d == "-" else int(d), f))
    return rows


def main(repo, out):
    repo, out = Path(repo), Path(out)
    if git(repo, "rev-parse", "--is-shallow-repository").strip() == "true":
        sys.exit("Historico raso (clone com --depth): o churn e os PRs ficariam errados. "
                 "Rode 'git fetch --unshallow' ou meca numa copia com o historico completo.")
    # ---------------- PRs
    ref = main_ref(repo)
    merges = git(repo, "log", "--merges", "--first-parent", ref,
                 "--format=%H|%aI|%s").strip().splitlines()
    prs = []
    for line in merges:
        h, date, subj = line.split("|", 2)
        m = re.search(r"#(\d+)(?: from \S+?/(\S+))?", subj)
        if not m:
            continue
        num, branch = int(m.group(1)), (m.group(2) or "feat/rag-enterprise-bloco")
        commits = git(repo, "log", "--format=%H|%aI|%s", f"{h}^1..{h}^2").strip().splitlines()
        if not commits:
            continue
        rows = numstat(repo, f"{h}^1...{h}^2")
        areas = Counter()
        lines_by_area = Counter()
        for a, d, f in rows:
            ar = area(f)
            areas[ar] += 1
            lines_by_area[ar] += a + d
        specs = set()
        for c in commits:
            specs |= {int(x) for x in SPEC_RE.findall(c.split("|", 2)[2])}
        specs |= {int(x) for x in SPEC_RE.findall(branch)}
        first = min(c.split("|")[1] for c in commits)
        fix_commits = [c.split("|", 2)[2] for c in commits if re.match(r"(fix|corrig)", c.split("|", 2)[2], re.I)]
        prs.append(dict(pr=num, branch=branch, tipo=branch.split("/")[0], merge=date, primeiro_commit=first,
                        commits=len(commits), arquivos=len(rows),
                        linhas_producao=sum(v for k, v in lines_by_area.items() if k in PROD),
                        linhas_teste=lines_by_area["testes-backend"] + lines_by_area["testes-frontend"],
                        linhas_total=sum(lines_by_area.values()),
                        camadas_producao=sorted(k for k in areas if k in PROD),
                        areas=dict(areas), specs=sorted(specs), commits_fix_no_pr=len(fix_commits)))
    prs.sort(key=lambda p: p["merge"])

    # ---------------- commits (para SPEC, churn e acoplamento)
    log = git(repo, "log", ref, "--no-merges", "--format=@@%H|%aI|%s", "--numstat")
    commits = []
    cur = None
    for line in log.splitlines():
        if line.startswith("@@"):
            h, date, subj = line[2:].split("|", 2)
            cur = dict(h=h, date=date, subj=subj, files=[])
            commits.append(cur)
        elif line.strip() and cur is not None:
            parts = line.split("\t")
            if len(parts) == 3:
                a, d, f = parts
                if "=>" in f:
                    f = re.sub(r"\{[^}]*=> ([^}]*)\}", r"\1", f).replace("//", "/")
                    if " => " in f:
                        f = f.split(" => ")[1]
                cur["files"].append((0 if a == "-" else int(a), 0 if d == "-" else int(d), f))

    # SPEC por commit: mensagem, senao a branch do PR que o trouxe
    pr_of_commit = {}
    for line in merges:
        h, date, subj = line.split("|", 2)
        m = re.search(r"#(\d+)(?: from \S+?/(\S+))?", subj)
        if not m:
            continue
        for c in git(repo, "log", "--format=%H", f"{h}^1..{h}^2").split():
            pr_of_commit.setdefault(c, m.group(2) or "")
    spec_files = defaultdict(set)
    spec_lines = Counter()
    spec_commits = Counter()
    for c in commits:
        ids = {int(x) for x in SPEC_RE.findall(c["subj"])}
        if not ids:
            ids = {int(x) for x in SPEC_RE.findall(pr_of_commit.get(c["h"], ""))}
        for s in ids:
            spec_commits[s] += 1
            for a, d, f in c["files"]:
                spec_files[s].add(f)
                if area(f) in PROD:
                    spec_lines[s] += a + d
    specs = []
    for s in sorted(spec_files):
        fs = spec_files[s]
        ar = Counter(area(f) for f in fs)
        specs.append(dict(spec=f"SPEC-{s:03d}", commits=spec_commits[s], arquivos=len(fs),
                          arquivos_producao=sum(v for k, v in ar.items() if k in PROD),
                          linhas_producao=spec_lines[s],
                          camadas_producao=sorted(k for k in ar if k in PROD),
                          n_camadas=len([k for k in ar if k in PROD]),
                          so_infra_e_api=all(k in ("infrastructure", "api", "cli", "migracao") for k in ar if k in PROD)))

    # ---------------- churn e hotspots
    cc = {}
    for name in ("backend-cc-por-arquivo.json", "frontend-cc-por-arquivo.json"):
        pth = out / name
        if pth.exists():
            for k, v in json.loads(pth.read_text(encoding="utf-8")).items():
                key = k if k.startswith("frontend/") else "backend/" + k
                cc[key] = v
    churn = defaultdict(lambda: [0, 0])
    for c in commits:
        for a, d, f in c["files"]:
            if area(f) in PROD and f in cc:
                churn[f][0] += 1
                churn[f][1] += a + d
    files = [f for f in churn if f in cc]
    rank_c = {f: i for i, f in enumerate(sorted(files, key=lambda f: churn[f][0]))}
    rank_x = {f: i for i, f in enumerate(sorted(files, key=lambda f: cc[f][0]))}
    n = max(len(files) - 1, 1)
    hot = []
    for f in files:
        score = (rank_c[f] / n) * (rank_x[f] / n)  # produto dos percentis (0 a 1)
        hot.append(dict(arquivo=f, camada=area(f), commits=churn[f][0], linhas_alteradas=churn[f][1],
                        cc_total=cc[f][0], sloc=cc[f][1], score=round(score, 3)))
    hot.sort(key=lambda h: -h["score"])

    # ---------------- acoplamento temporal (pares de producao)
    pair = Counter()
    single = Counter()
    for c in commits:
        fs = sorted({f for _, _, f in c["files"] if area(f) in PROD and f in cc})
        if len(fs) > 30:  # commits em massa distorcem o acoplamento
            continue
        for f in fs:
            single[f] += 1
        for a, b in combinations(fs, 2):
            pair[(a, b)] += 1
    coupling = []
    for (a, b), k in pair.items():
        if k < 5:
            continue
        degree = k / ((single[a] + single[b]) / 2)
        if degree >= 0.3:
            coupling.append(dict(a=a, b=b, juntos=k, grau=round(degree, 2),
                                 entre_camadas=area(a) != area(b), camadas=f"{area(a)} x {area(b)}"))
    coupling.sort(key=lambda x: (-x["juntos"], -x["grau"]))

    res = dict(prs=prs, specs=specs, hotspots=hot[:20], acoplamento_temporal=coupling[:40],
               total_commits=len(commits), arquivos_producao_com_historico=len(files))
    (out / "processo.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    return res


if __name__ == "__main__":
    r = main(sys.argv[1], sys.argv[2])
    print(len(r["prs"]), "PRs,", len(r["specs"]), "SPECs,", r["total_commits"], "commits")
