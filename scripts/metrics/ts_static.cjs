// Metricas estaticas do frontend do Nexus com a API do compilador TypeScript
// que ja esta em frontend/node_modules (sem dependencia nova).
// Uso: node ts_static.cjs <raiz-do-frontend> <pasta-de-saida>
//
// Por funcao (declaracoes, metodos, construtores, acessores, arrow functions
// e function expressions): complexidade ciclomatica (regras do lizard) e
// cognitiva (SonarSource). Por arquivo: LOC/SLOC. Por pasta de src/app:
// Ca, Ce e I de Martin. Regras de arquitetura do docs/arquitetura/
// frontend-angular-ngrx.md. Duplicacao: blocos de >= 50 tokens e >= 5 linhas
// repetidos (os parametros padrao do jscpd), contando todas as ocorrencias
// (criterio do SonarQube).
const fs = require("fs");
const path = require("path");

const root = path.resolve(process.argv[2]);
const out = path.resolve(process.argv[3]);
let ts;
try {
  ts = require(path.join(root, "node_modules", "typescript"));
} catch (e) {
  console.error(`TypeScript nao encontrado em ${path.join(root, "node_modules")}. Rode "npm ci" em ${root} e meça de novo.`);
  process.exit(3);
}
fs.mkdirSync(out, { recursive: true });

function walk(dir, acc = []) {
  for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
    const p = path.join(dir, e.name);
    if (e.isDirectory()) walk(p, acc);
    else if (e.name.endsWith(".ts")) acc.push(p);
  }
  return acc;
}

const SK = ts.SyntaxKind;
const isFn = (n) =>
  [SK.FunctionDeclaration, SK.MethodDeclaration, SK.Constructor, SK.GetAccessor, SK.SetAccessor,
   SK.ArrowFunction, SK.FunctionExpression].includes(n.kind);

function fnName(n, sf) {
  if (n.name) return n.name.getText(sf);
  const p = n.parent;
  if (p && p.kind === SK.VariableDeclaration) return p.name.getText(sf);
  if (p && p.kind === SK.PropertyDeclaration) return p.name.getText(sf);
  if (p && p.kind === SK.PropertyAssignment) return p.name.getText(sf);
  if (n.kind === SK.Constructor) return "constructor";
  return "<anonima>";
}

// CC: 1 + if, ?:, for/for-in/for-of/while/do, case (nao default), catch, &&, ||, ??.
function cyclomatic(fn) {
  let cc = 1;
  const visit = (n) => {
    if (n !== fn && isFn(n)) return;
    switch (n.kind) {
      case SK.IfStatement: case SK.ConditionalExpression: case SK.ForStatement:
      case SK.ForInStatement: case SK.ForOfStatement: case SK.WhileStatement:
      case SK.DoStatement: case SK.CaseClause: case SK.CatchClause:
        cc++; break;
      case SK.BinaryExpression: {
        const k = n.operatorToken.kind;
        if (k === SK.AmpersandAmpersandToken || k === SK.BarBarToken || k === SK.QuestionQuestionToken) cc++;
        break;
      }
    }
    ts.forEachChild(n, visit);
  };
  ts.forEachChild(fn, visit);
  return cc;
}

// Cognitiva: +1+aninhamento para if, ?:, switch, laços, catch; +1 para
// else/else if; +1 por sequencia de operadores logicos iguais; funcoes
// internas (inclusive callbacks) aumentam o aninhamento e somam na externa,
// como na especificacao; break/continue com rotulo +1.
function cognitive(fn) {
  let total = 0;
  const logicalOp = (n) => n.kind === SK.BinaryExpression &&
    [SK.AmpersandAmpersandToken, SK.BarBarToken, SK.QuestionQuestionToken].includes(n.operatorToken.kind);
  const visit = (n, nest) => {
    if (n !== fn && isFn(n)) { ts.forEachChild(n, (c) => visit(c, nest + 1)); return; }
    switch (n.kind) {
      case SK.IfStatement: {
        const isElseIf = n.parent && n.parent.kind === SK.IfStatement && n.parent.elseStatement === n;
        total += isElseIf ? 1 : 1 + nest;
        const base = isElseIf ? nest - 1 : nest;
        visit(n.expression, base);
        visit(n.thenStatement, base + 1);
        if (n.elseStatement) {
          if (n.elseStatement.kind === SK.IfStatement) visit(n.elseStatement, base + 1);
          else { total += 1; visit(n.elseStatement, base + 1); }
        }
        return;
      }
      case SK.ConditionalExpression:
        total += 1 + nest;
        visit(n.condition, nest); visit(n.whenTrue, nest + 1); visit(n.whenFalse, nest + 1);
        return;
      case SK.SwitchStatement: case SK.ForStatement: case SK.ForInStatement:
      case SK.ForOfStatement: case SK.WhileStatement: case SK.DoStatement: case SK.CatchClause:
        total += 1 + nest;
        ts.forEachChild(n, (c) => visit(c, nest + 1));
        return;
      case SK.BreakStatement: case SK.ContinueStatement:
        if (n.label) total += 1;
        break;
    }
    if (logicalOp(n) && !(logicalOp(n.parent) && n.parent.operatorToken.kind === n.operatorToken.kind)) {
      // inicio de uma sequencia; conta trocas de operador dentro dela
      const ops = [];
      const flat = (e) => {
        if (logicalOp(e)) { flat(e.left); ops.push(e.operatorToken.kind); flat(e.right); }
        else if (e.kind === SK.ParenthesizedExpression && logicalOp(e.expression)) { flat(e.expression); }
      };
      flat(n);
      let seq = 0, prev = null;
      for (const o of ops) { if (o !== prev) seq++; prev = o; }
      total += seq;
      // visita operandos nao logicos
      const leaves = (e) => {
        if (logicalOp(e)) { leaves(e.left); leaves(e.right); }
        else if (e.kind === SK.ParenthesizedExpression && logicalOp(e.expression)) leaves(e.expression);
        else visit(e, nest);
      };
      leaves(n);
      return;
    }
    ts.forEachChild(n, (c) => visit(c, nest));
  };
  ts.forEachChild(fn, (c) => visit(c, 0));
  return total;
}

function rawCounts(text, sf) {
  const lines = text.split(/\r?\n/);
  const code = new Set();
  const comments = new Set();
  const scanner = ts.createScanner(ts.ScriptTarget.Latest, false, ts.LanguageVariant.Standard, text);
  let tok;
  const lineOf = (pos) => sf.getLineAndCharacterOfPosition(pos).line;
  const tokens = [];
  while ((tok = scanner.scan()) !== SK.EndOfFileToken) {
    const s = scanner.getTokenPos(), e = scanner.getTextPos();
    if (tok === SK.SingleLineCommentTrivia || tok === SK.MultiLineCommentTrivia) {
      for (let l = lineOf(s); l <= lineOf(e); l++) comments.add(l);
    } else if (tok !== SK.WhitespaceTrivia && tok !== SK.NewLineTrivia) {
      for (let l = lineOf(s); l <= lineOf(Math.max(s, e - 1)); l++) code.add(l);
      tokens.push({ t: scanner.getTokenText(), line: lineOf(s) });
    }
  }
  let onlyComments = 0;
  for (const l of comments) if (!code.has(l)) onlyComments++;
  return { loc: lines.length, sloc: code.size, comments: onlyComments, tokens };
}

const appDir = path.join(root, "src");
const files = walk(appDir).sort();
const prod = files.filter((f) => !f.endsWith(".spec.ts"));
const specs = files.filter((f) => f.endsWith(".spec.ts"));

function pkgOf(file) {
  const rel = path.relative(path.join(root, "src", "app"), file).split(path.sep);
  if (rel[0] === "..") return "src(raiz)";
  if (rel.length === 1) return "app(raiz)";
  if (["core", "features", "shared"].includes(rel[0]) && rel.length > 2) return rel[0] + "/" + rel[1];
  return rel[0];
}
const groupOf = (pkg) => pkg.split("/")[0];

const functions = [];
const modules = [];
const deps = {}; // arquivo -> set de arquivos internos
const extImports = {};
const tokensByFile = {};

for (const f of files) {
  const text = fs.readFileSync(f, "utf8");
  const sf = ts.createSourceFile(f, text, ts.ScriptTarget.Latest, true);
  const raw = rawCounts(text, sf);
  const rel = path.relative(root, f).split(path.sep).join("/");
  const isSpec = f.endsWith(".spec.ts");
  tokensByFile[rel] = { tokens: raw.tokens, isSpec };
  let ccTotal = 0;
  if (!isSpec) {
    const visit = (n) => {
      if (isFn(n)) {
        const cc = cyclomatic(n), cog = cognitive(n);
        // arrow functions curtas de uma linha (callbacks triviais) entram na contagem
        const start = sf.getLineAndCharacterOfPosition(n.getStart(sf)).line + 1;
        const end = sf.getLineAndCharacterOfPosition(n.getEnd()).line + 1;
        functions.push({ arquivo: rel, pacote: pkgOf(f), funcao: fnName(n, sf), linha: start,
                         linhas: end - start + 1, cc, cognitiva: cog, tipo: SK[n.kind] });
        ccTotal += cc;
      }
      ts.forEachChild(n, visit);
    };
    visit(sf);
  }
  modules.push({ arquivo: rel, pacote: pkgOf(f), spec: isSpec, loc: raw.loc, sloc: raw.sloc,
                 comentarios: raw.comments, cc_total: ccTotal,
                 componente: rel.endsWith(".component.ts") });
  deps[rel] = new Set();
  extImports[rel] = new Set();
  for (const st of sf.statements) {
    if ((st.kind === SK.ImportDeclaration || st.kind === SK.ExportDeclaration) && st.moduleSpecifier) {
      const spec = st.moduleSpecifier.text;
      if (spec.startsWith(".")) {
        let target = path.resolve(path.dirname(f), spec);
        const cands = [target + ".ts", path.join(target, "index.ts"), target];
        const hit = cands.find((c) => fs.existsSync(c) && fs.statSync(c).isFile());
        if (hit) deps[rel].add(path.relative(root, hit).split(path.sep).join("/"));
      } else {
        extImports[rel].add(spec);
      }
    }
  }
}

// ---- regras de arquitetura
const violations = [];
for (const m of modules.filter((x) => !x.spec)) {
  const g = groupOf(m.pacote);
  if (m.componente && [...extImports[m.arquivo]].some((s) => s === "@angular/common/http")) {
    violations.push({ regra: "componente nao usa HttpClient (HTTP em services/effects)", origem: m.arquivo, destino: "@angular/common/http" });
  }
  for (const d of deps[m.arquivo]) {
    const dm = modules.find((x) => x.arquivo === d);
    if (!dm || dm.spec) continue;
    const dg = groupOf(dm.pacote);
    if (g === "shared" && ["features", "pages", "shell"].includes(dg))
      violations.push({ regra: "shared nao depende de features/pages/shell", origem: m.arquivo, destino: d });
    if (g === "core" && ["features", "pages", "shell", "shared"].includes(dg) && !(dm.pacote === "shared/models"))
      violations.push({ regra: "core nao depende de features/pages/shell/shared (exceto modelos)", origem: m.arquivo, destino: d });
    if (g === "store" && ["features", "pages", "shell"].includes(dg))
      violations.push({ regra: "store nao depende de features/pages/shell", origem: m.arquivo, destino: d });
    if (g === "features" && dg === "features" && dm.pacote !== m.pacote)
      violations.push({ regra: "feature nao depende de outra feature (informativa)", origem: m.arquivo, destino: d, informativa: true });
  }
}

// ---- Martin por pacote (A nao se aplica bem a TS de Angular: so I)
const pkgs = {};
for (const m of modules.filter((x) => !x.spec)) (pkgs[m.pacote] ||= []).push(m.arquivo);
const martin = Object.entries(pkgs).sort().map(([pkg, fl]) => {
  const set = new Set(fl);
  const ce = new Set(), ca = new Set();
  for (const f of fl) for (const d of deps[f]) if (!set.has(d) && !d.endsWith(".spec.ts")) ce.add(d);
  for (const [f, ds] of Object.entries(deps)) {
    if (set.has(f) || f.endsWith(".spec.ts")) continue;
    for (const d of ds) if (set.has(d)) { ca.add(f); break; }
  }
  const I = ca.size + ce.size ? ce.size / (ca.size + ce.size) : 0;
  return { pacote: pkg, arquivos: fl.length, ca: ca.size, ce: ce.size, I: +I.toFixed(3) };
});

// ---- duplicacao
function duplication(entries, minTokens = 50, minLines = 5) {
  const map = new Map();
  const dupLines = {};
  for (const [file, toks] of entries) {
    for (let i = 0; i + minTokens <= toks.length; i++) {
      const key = toks.slice(i, i + minTokens).map((t) => t.t).join("\u0001");
      if (!map.has(key)) map.set(key, []);
      map.get(key).push([file, i]);
    }
  }
  let blocks = 0;
  for (const occ of map.values()) {
    if (occ.length < 2) continue;
    let counted = false;
    for (const [file, i] of occ) {
      const toks = entries.get(file);
      const a = toks[i].line, b = toks[i + minTokens - 1].line;
      if (b - a + 1 < minLines) continue;
      counted = true;
      dupLines[file] ||= new Set();
      for (let l = a; l <= b; l++) dupLines[file].add(l);
    }
    if (counted) blocks++;
  }
  const perFile = Object.fromEntries(Object.entries(dupLines).map(([f, s]) => [f, s.size]));
  return { perFile, windows: blocks };
}
const prodTokens = new Map(Object.entries(tokensByFile).filter(([, v]) => !v.isSpec).map(([k, v]) => [k, v.tokens]));
const dup = duplication(prodTokens);
const prodSloc = modules.filter((m) => !m.spec).reduce((a, m) => a + m.sloc, 0);
const dupTotal = Object.values(dup.perFile).reduce((a, b) => a + b, 0);

// ---- resumo
const pct = (v, p) => { if (!v.length) return 0; const s = [...v].sort((a, b) => a - b); const k = (s.length - 1) * p; const f = Math.floor(k), c = Math.ceil(k); return +(s[f] + (s[c] - s[f]) * (k - f)).toFixed(2); };
const summ = (v) => ({ n: v.length, media: v.length ? +(v.reduce((a, b) => a + b, 0) / v.length).toFixed(2) : 0, mediana: pct(v, .5), p90: pct(v, .9), max: v.length ? Math.max(...v) : 0 });
const groups = {};
for (const fn of functions) (groups[groupOf(fn.pacote)] ||= []).push(fn);
const porGrupo = Object.fromEntries(Object.entries(groups).map(([g, fs_]) => [g, {
  funcoes: fs_.length,
  sloc: modules.filter((m) => !m.spec && groupOf(m.pacote) === g).reduce((a, m) => a + m.sloc, 0),
  cc: summ(fs_.map((f) => f.cc)), cc_acima_10: fs_.filter((f) => f.cc > 10).length,
  cognitiva: summ(fs_.map((f) => f.cognitiva)), cognitiva_acima_15: fs_.filter((f) => f.cognitiva > 15).length,
}]));
const result = {
  total: {
    arquivos_producao: prod.length, arquivos_teste: specs.length, sloc_producao: prodSloc,
    sloc_teste: modules.filter((m) => m.spec).reduce((a, m) => a + m.sloc, 0),
    funcoes: functions.length, cc: summ(functions.map((f) => f.cc)),
    cc_acima_10: functions.filter((f) => f.cc > 10).length, cc_acima_20: functions.filter((f) => f.cc > 20).length,
    cognitiva_acima_15: functions.filter((f) => f.cognitiva > 15).length,
    duplicacao_linhas: dupTotal, duplicacao_pct: +(100 * dupTotal / prodSloc).toFixed(2),
    violacoes: violations.filter((v) => !v.informativa).length,
    dependencias_entre_features: violations.filter((v) => v.informativa).length,
  },
  por_grupo: porGrupo,
  martin,
  violacoes: violations,
  duplicacao_por_arquivo: Object.entries(dup.perFile).sort((a, b) => b[1] - a[1]).slice(0, 15),
  top_cc: [...functions].sort((a, b) => b.cc - a.cc).slice(0, 15),
  top_cognitiva: [...functions].sort((a, b) => b.cognitiva - a.cognitiva).slice(0, 15),
};
fs.writeFileSync(path.join(out, "frontend-estatico.json"), JSON.stringify(result, null, 1));
fs.writeFileSync(path.join(out, "frontend-funcoes.csv"),
  "arquivo;pacote;funcao;tipo;linha;linhas;cc;cognitiva\n" +
  functions.map((f) => [f.arquivo, f.pacote, f.funcao.replace(/;/g, ","), f.tipo, f.linha, f.linhas, f.cc, f.cognitiva].join(";")).join("\n") + "\n");
fs.writeFileSync(path.join(out, "frontend-cc-por-arquivo.json"),
  JSON.stringify(Object.fromEntries(modules.map((m) => ["frontend/" + m.arquivo, [m.cc_total, m.sloc]]))));
console.log(JSON.stringify(result.total));
