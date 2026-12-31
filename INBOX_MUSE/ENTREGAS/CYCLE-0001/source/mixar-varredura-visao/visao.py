#!/usr/bin/env python3
"""MWBS Visão de Ferramentas — painel em tempo real.

Uso: python3 visao.py [--peca "nome da peça"] [--rapido]
Confere Bridge, catálogo vivo do Mixar, ADDONS INSTALADOS do Mixar
(inventário real via MCP), Brain + V287, ferramentas locais e Flow.
Regra permanente (Marcelo, 2026-12-30): varredura completa do ecossistema
antes de qualquer rota manual; addon existente primeiro.
Emite painel Markdown no terminal e salva PAINEL.md + estado.json.
Se o Bridge cair, declara o bloqueio e mostra o último estado
conhecido marcado como HISTÓRICO. Custo zero via MCP.
"""
import argparse, json, os, re, subprocess, sys, tempfile
from datetime import datetime, timezone

HOME = os.path.expanduser("~")
CLIENT = f"{HOME}/workspace/custom-connectors/custom.mwbs-pc-bridge/bin/client.py"
HERE = os.path.dirname(os.path.abspath(__file__))
ESTADO = os.path.join(HERE, "estado.json")
PAINEL = os.path.join(HERE, "PAINEL.md")

REGRAS_LOCAIS = [
    ("DESIGN motion", f"{HOME}/workspace/motion-graphics/DESIGN-PROPRIO-MWBS-MOTION.md"),
    ("APRENDIZADOS treinamento", f"{HOME}/workspace/motion-graphics/treinamento-3d/APRENDIZADOS.md"),
    ("Skill motion", f"{HOME}/workspace/custom-skills/motion_graphics_production/SKILL.md"),
    ("Skill processo 3D", f"{HOME}/workspace/custom-skills/processo-3d-mwbs/SKILL.md"),
    ("Skill visão (esta)", f"{HOME}/workspace/custom-skills/mwbs-visao-ferramentas/SKILL.md"),
]
BUSCAS_BRAIN = ["wireframe conjunto primeiro", "malha unica procedural",
                "V111 vistoria", "V139 multivista", "shader textura procedural"]

# Papel conhecido de addons: só é exibido se o nome real estiver no
# inventário vivo (nunca inventar nome de addon).
ADDON_PAPEIS = {
    "mblab": "criação de personagens (MB-Lab: templates humano/anime, morphs, rig, cabelo)",
    "garment_forge": "roupa procedural / anime stylize sobre personagem",
    "rigify": "rig e pose FK/IK",
    "pose_library": "biblioteca de poses",
    "mwbs_blueprint_anatomy": "anatomia/blueprint MWBS",
    "mwbs_brain": "Brain MWBS no Mixar",
    "mwbs_hair": "cabelo MWBS (família mwbs_hair_*)",
}
# Termos da peça -> chaves de addon relevantes
PECA_ADDONS = [
    (("personagem", "character", "humano", "anime", "rosto", "corpo"),
     ["mblab", "garment_forge", "rigify", "pose_library", "mwbs_blueprint_anatomy", "mwbs_hair"]),
    (("roupa", "camiseta", "sueter", "suéter", "calca", "calça", "vestido", "tecido"),
     ["garment_forge", "mblab"]),
    (("cabelo", "hair"), ["mwbs_hair", "mblab"]),
    (("pose", "sentado", "gesto", "animacao", "animação", "movimento"),
     ["pose_library", "rigify", "mblab"]),
]

PROCEDIMENTOS = [
    "PRE-FLIGHT: rodar esta visão antes de qualquer construção 3D/motion",
    "VARREDURA COMPLETA antes de manual: Mixar (catálogo + addons instalados), Brain (+V287 internet), ferramentas locais, Flow/Nano Banana 3",
    "ADDON EXISTENTE PRIMEIRO: manual só se o addon não cobrir, declarado com evidência do que foi consultado",
    "PENSAR ANTES DE AGIR: plano de escolha registrado antes de construir; listar tipos de corpos/templates reais do addon e testar candidatos descartáveis (rosto+corpo) abrindo imagens — template anime masculino tem rosto feminino (provado 2026-12-30); homem = human_male_base + personagem masculino real",
    "Se nada local cobrir: V287 Internet Solution Engine (Brain) é a saída — não gerar nada ruim",
    "ROUPA (Brain GARMENT_FORGE ALGORITMO_EXTRUSAO_PROCEDURAL): wireframe/Airframe desenhando a roupa envolvendo a pele -> gerar roupa por extrusão de contornos -> acessórios -> vistoria",
    "Consultar Brain (guide/regras/gates) e catálogo vivo do Mixar antes da peça",
    "ALGORITMO DE IMAGEM (Garment Forge V315/V321 + Reference Image Match + Blueprint Anatomy): com referencia, rodar read_silhouette/build_job na imagem como entrada de calculo (bbox, spans por linha, loops), render isolado fundo claro, comparar spans referencia x render e corrigir pelos numeros antes de detalhe",
    "Wireframe do conjunto inteiro primeiro, folgas declaradas",
    "MALHA ÚNICA PROCEDURAL: separado só destacável (parafuso, telha, tampa que abre)",
    "Biblioteca/assets existentes antes de fabricar",
    "Textura/shader por nós procedurais em cada elemento (qualidade absurda, custo zero)",
    "Animação nasce com a peça, pivô correto (V141); lógica física (V138)",
    "KIT DE MOVIMENTO DE PERSONAGENS (Marcelo 2026-12-30, reel ezectech): ~/workspace/motion-graphics/kit-movimento-personagens/ — 12 comandos (GAIT heel-toe, FOOT LOCKING, COUNTER-ROTATION, OVERLAPPING ACTION, ADDITIVE LEAN, STRIDE WARPING, ANTICIPATION, HANG TIME, LANDING RECOVERY, HAND IK, INERTIALIZATION, ACTIVE RAGDOLL); plano escolhe os aplicaveis, UM POR VEZ com prova em imagem e medicao do movimento antes do proximo; rig FK sem IK nativo = foot locking/hand IK por keyframe calculado e medido; ragdoll fisico total e frente com gate",
    "Câmera dirigida sem perder o assunto; storyboard antes de vídeo",
    "Sem legenda/título/marca fixa na tela salvo pedido do Marcelo no vídeo",
    "Vistoria separada de quem construiu, multivista (V111/V139); HOLD sem imagem limpa",
    "Autocrítica registrada por peça: o que do ecossistema ficou sem usar e por quê; erro vira correção do ecossistema",
    "Salvar cena antes de render longo; nunca apagar versões",
    "Custo zero via MCP: construir/gerenciar no Mixar é grátis, nada de crédito",
]

def call_tool(name, args, timeout=90):
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
        json.dump(args, f); path = f.name
    try:
        r = subprocess.run([sys.executable, CLIENT, "call-tool", "--name", name,
                            "--arguments-file", path],
                           capture_output=True, text=True, timeout=timeout)
        out = (r.stdout or "").strip()
        if r.returncode != 0 or not out:
            return None, (r.stderr or out or "sem resposta")[:300]
        d = json.loads(out)
        texts = [c.get("text", "") for c in d.get("content", []) if c.get("type") == "text"]
        return "\n".join(texts), None
    except Exception as e:
        return None, str(e)[:300]
    finally:
        os.unlink(path)

def list_tools(timeout=90):
    try:
        r = subprocess.run([sys.executable, CLIENT, "list-tools"],
                           capture_output=True, text=True, timeout=timeout)
        d = json.loads(r.stdout)
        return [t["name"] for t in d.get("tools", [])], None
    except Exception as e:
        return None, str(e)[:300]

def parse_json_maybe(text):
    try:
        return json.loads(text)
    except Exception:
        m = re.search(r"\{.*\}", text or "", re.S)
        if m:
            try: return json.loads(m.group(0))
            except Exception: pass
    return None

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--peca", default="(conjunto)")
    ap.add_argument("--rapido", action="store_true", help="pula buscas no Brain")
    a = ap.parse_args()
    agora = datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")
    estado = {"quando": agora, "peca": a.peca, "bridge": None, "bridge_tools": [],
              "mixar": None, "mixar_tools": [], "brain": None, "brain_regras": {},
              "addons_instalados": [], "addons_relevantes": [], "brain_peca": {},
              "ferramentas_locais": {}, "flow": None,
              "regras_locais": {}, "bloqueios": []}

    # 1) Bridge
    txt, err = call_tool("bridge_info", {})
    if txt:
        estado["bridge"] = parse_json_maybe(txt) or txt[:500]
        tools, _ = list_tools()
        estado["bridge_tools"] = tools or []
    else:
        estado["bloqueios"].append(f"Bridge sem resposta: {err}")

    # 2) Mixar: status + catálogo vivo
    if estado["bridge"]:
        txt, err = call_tool("mixar_session", {"action": "status"})
        estado["mixar"] = parse_json_maybe(txt) if txt else f"erro: {err}"
        # catálogo: tenta invoke mixar_tool_catalog, depois list via mixar_mcp
        for name, args in [
            ("mixar_session", {"action": "invoke", "tool": "mixar_tool_catalog", "arguments": {}}),
            ("mixar_mcp", {"tool": "mixar_tool_catalog", "arguments": {}}),
        ]:
            txt, err = call_tool(name, args)
            if txt:
                d = parse_json_maybe(txt)
                nomes = []
                if isinstance(d, dict):
                    for k in ("tools", "catalog", "items"):
                        if isinstance(d.get(k), list):
                            nomes = [t.get("name", str(t)) if isinstance(t, dict) else str(t)
                                     for t in d[k]]
                            break
                    if not nomes and d.get("count"):
                        estado["mixar_catalogo_bruto"] = str(d)[:1000]
                if nomes:
                    estado["mixar_tools"] = sorted(set(nomes)); break
                estado.setdefault("mixar_catalogo_bruto", (txt or "")[:1000])
        if not estado["mixar_tools"]:
            estado["bloqueios"].append("Catálogo Mixar não listado (sessão OFF? ativar mixar_session)")

        # 2b) Addons INSTALADOS do Mixar (inventário real, nome nunca inventado)
        code = ("import bpy, json\n"
                "print('ADDONS_JSON=' + json.dumps(sorted(bpy.context.preferences.addons.keys())))")
        txt, err = call_tool("mixar_session",
            {"action": "invoke", "tool": "execute_bpy_script",
             "arguments": {"code": code}})
        if txt:
            d = parse_json_maybe(txt)
            msg = d.get("message", "") if isinstance(d, dict) else txt
            m = re.search(r"ADDONS_JSON=(\[.*?\])", msg, re.S)
            if m:
                try: estado["addons_instalados"] = json.loads(m.group(1))
                except Exception: pass
        if not estado["addons_instalados"]:
            estado["bloqueios"].append(
                f"Addons instalados não listados via MCP: {err or (txt or '')[:200]}")
        peca_low = a.peca.lower()
        chaves = []
        for termos, ks in PECA_ADDONS:
            if any(t in peca_low for t in termos):
                chaves += [k for k in ks if k not in chaves]
        for nome in estado["addons_instalados"]:
            for k in chaves:
                if nome.lower().startswith(k):
                    estado["addons_relevantes"].append(
                        {"nome_real": nome, "papel": ADDON_PAPEIS.get(k, "")})
                    break

        # 3) Brain: status + regras aplicáveis
        txt, err = call_tool("brain_session", {"action": "status"})
        estado["brain"] = parse_json_maybe(txt) if txt else f"erro: {err}"
        if not a.rapido:
            for q in BUSCAS_BRAIN:
                txt, err = call_tool("brain_session",
                    {"action": "invoke", "operation": "search",
                     "arguments": {"query": q, "limit": 3}})
                estado["brain_regras"][q] = (txt or f"erro: {err}")[:600]
            buscas_peca = ["V287 internet solution engine"]
            for rel in estado["addons_relevantes"][:3]:
                buscas_peca.append(rel["nome_real"])
            for q in buscas_peca:
                txt, err = call_tool("brain_session",
                    {"action": "invoke", "operation": "search",
                     "arguments": {"query": q, "limit": 3}})
                estado["brain_peca"][q] = (txt or f"erro: {err}")[:600]

    # 3b) Ferramentas locais configuradas + Flow (varredura do ecossistema)
    for rotulo, path in [
            ("skills custom", f"{HOME}/workspace/custom-skills"),
            ("motion tools", f"{HOME}/workspace/motion-graphics/tools"),
            ("conectores custom", f"{HOME}/workspace/custom-connectors")]:
        try:
            estado["ferramentas_locais"][rotulo] = sorted(os.listdir(path))[:40]
        except Exception as e:
            estado["ferramentas_locais"][rotulo] = f"erro: {e}"
    if estado["bridge"]:
        txt, err = call_tool("chrome_general_tabs", {})
        estado["flow"] = (txt or f"erro: {err}")[:600]

    # 4) Regras locais
    for nome, path in REGRAS_LOCAIS:
        estado["regras_locais"][nome] = (
            f"ok ({os.path.getsize(path)} bytes)" if os.path.exists(path) else "AUSENTE")

    historico = None
    if estado["bridge"]:
        with open(ESTADO, "w") as f: json.dump(estado, f, ensure_ascii=False, indent=1)
    elif os.path.exists(ESTADO):
        historico = json.load(open(ESTADO))

    # Painel
    L = [f"# MWBS Visão de Ferramentas — {agora}", f"Peça atual: **{a.peca}**", ""]
    if estado["bridge"]:
        b = estado["bridge"] if isinstance(estado["bridge"], dict) else {}
        L += [f"## Bridge: CONECTADO v{b.get('version','?')} ({b.get('platform','?')})",
              f"Ferramentas Bridge ({len(estado['bridge_tools'])}): " +
              ", ".join(estado["bridge_tools"]), ""]
    else:
        L += ["## Bridge: BLOQUEADO — " + "; ".join(estado["bloqueios"]), ""]
        if historico:
            L += [f"### Último estado conhecido (HISTÓRICO, {historico.get('quando')})",
                  f"Bridge tools: {len(historico.get('bridge_tools',[]))} · "
                  f"Mixar tools: {len(historico.get('mixar_tools',[]))}", ""]
    L += [f"## Mixar: {json.dumps(estado['mixar'], ensure_ascii=False)[:400]}",
          f"Ferramentas Mixar vivas ({len(estado['mixar_tools'])}): " +
          (", ".join(estado["mixar_tools"]) or "(não listadas — ver bloqueios)"), "",
          f"## Brain: {json.dumps(estado['brain'], ensure_ascii=False)[:400]}"]
    for q, r in estado["brain_regras"].items():
        L.append(f"- Regra «{q}»: {r[:220]}")
    L += ["", "## Varredura do ecossistema (antes de qualquer manual)",
          f"- Mixar catálogo vivo: {len(estado['mixar_tools'])} ferramentas",
          f"- Mixar addons instalados ({len(estado['addons_instalados'])}): " +
          (", ".join(estado["addons_instalados"]) or "(não listados — ver bloqueios)")]
    if estado["addons_relevantes"]:
        L.append("- **ADDONS RELEVANTES À PEÇA (usar primeiro, nome real do inventário):**")
        for rel in estado["addons_relevantes"]:
            L.append(f"  - `{rel['nome_real']}` — {rel['papel']}")
    else:
        L.append("- Addons relevantes à peça: nenhum casou pelos termos; conferir a lista completa acima antes de manual")
    L.append("- Brain: regras/instruções dos addons acima (buscas abaixo) + V287 Internet Solution Engine")
    for q, r in estado["brain_peca"].items():
        L.append(f"  - Brain «{q}»: {r[:220]}")
    L.append("- Saída se nada local cobrir: **V287 Internet Solution Engine** (Brain) — não gerar nada ruim")
    for k, v in estado["ferramentas_locais"].items():
        L.append(f"- Ferramentas locais ({k}): {', '.join(v) if isinstance(v, list) else v}")
    L.append(f"- Flow/Nano Banana 3 (aba Chrome via Bridge): {str(estado['flow'])[:220]}")
    L += ["", "## Regras locais"] + [f"- {k}: {v}" for k, v in estado["regras_locais"].items()]
    L += ["", "## Procedimentos obrigatórios"] + [f"- [ ] {p}" for p in PROCEDIMENTOS]
    L += ["", f"## Checklist da peça: {a.peca}",
          "- [ ] VARREDURA COMPLETA feita: catálogo+addons Mixar, Brain+V287, locais, Flow",
          "- [ ] ADDON EXISTENTE PRIMEIRO (nome real acima); manual só declarado com evidência",
        "- [ ] PLANO DE ESCOLHA antes de construir: candidatos reais listados, teste descartável aberto, escolha justificada contra referência/spans",
          "- [ ] Brain + catálogo consultados nesta peça",
          "- [ ] ALGORITMO DE IMAGEM: referencia como entrada de calculo (V315/V321 spans/loops), render isolado fundo claro, spans comparados e correcao pelos numeros",
        "- [ ] Wireframe/posição conferidos contra a referência",
          "- [ ] Malha única procedural (separado só se destacável)",
          "- [ ] Textura/shader por nós, cor conferida",
          "- [ ] Pivô/animação nascendo com a peça",
          "- [ ] Vistoria visual abrindo a imagem (não só número)",
          "- [ ] Autocrítica registrada; defeito corrigido ou HOLD declarado",
          "- [ ] Autocrítica do ecossistema: o que ficou sem usar e por quê"]
    if any(t in a.peca.lower() for t in ("animacao", "animação", "movimento", "personagem", "gait", "caminhada", "pulo")):
        L += ["- [ ] KIT DE MOVIMENTO: comandos aplicaveis escolhidos no plano (kit-movimento-personagens/CHECKLIST-COMANDOS.md)",
              "- [ ] Um comando por vez: aplicar, prova em imagem, medir movimento, so entao o proximo",
              "- [ ] Medicao honesta do movimento: contato/deslizamento do pe, counter-rotation, atraso de cabelo/roupa, lean, passo, antecipacao/hang/landing em frames",
              "- [ ] Passes (rig/animation/wireframe/clay/diffuse/textures/final) + multivista no fechamento"]
    if any(t in a.peca.lower() for t in ("personagem", "roupa", "camiseta", "sueter", "suéter", "calca", "calça")):
        L += ["- [ ] ORDEM DA ROUPA: wireframe/Airframe envolvendo a pele primeiro",
              "- [ ] Só depois gerar a roupa sobre o wireframe (extrusão de contornos)",
              "- [ ] Acessórios depois da roupa; vistoria sem atravessar pele/móvel"]
    if estado["bloqueios"]:
        L += ["", "## Bloqueios"] + [f"- {x}" for x in estado["bloqueios"]]
    painel = "\n".join(L)
    with open(PAINEL, "w") as f: f.write(painel + "\n")
    print(painel)
    return 0 if estado["bridge"] else 2

if __name__ == "__main__":
    sys.exit(main())
