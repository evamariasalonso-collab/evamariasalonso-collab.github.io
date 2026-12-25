"""Comprueba todos los enlaces de la guía y escribe un informe. No modifica la guía."""
import concurrent.futures as cf, datetime, os, pathlib, socket, ssl, sys, time
import urllib.error, urllib.request
from urllib.parse import quote, urlsplit
from playwright.sync_api import sync_playwright

RAIZ = pathlib.Path(__file__).resolve().parents[2]
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0 Safari/537.36"
OMITIR = ("google.com/maps", "linkedin.com", "instagram.com")  # exigen sesión o no son comprobables


def enlaces():
    with sync_playwright() as p:
        b = p.chromium.launch(channel=os.environ.get("NAVEGADOR") or None)
        g = b.new_page()
        g.goto((RAIZ / "index.html").as_uri())
        g.wait_for_selector("#list article")
        while g.locator("#mas").count():
            g.locator("#mas").click()
        filas = g.eval_on_selector_all("a[href^=http]", """a => a.map(x => [x.href,
            (x.closest('article')?.querySelector('h3') || x.querySelector('b') || x).textContent.trim()])""")
        b.close()
    d = {}
    for u, t in filas:
        if not any(o in u for o in OMITIR):
            d.setdefault(u, t)
    return d


def comprobar(u):
    """Devuelve ('ok' | 'roto' | 'duda', detalle). Solo es 'roto' lo que no admite dudas."""
    r = ("duda", "sin respuesta")
    for intento in range(3):
        try:
            q = urllib.request.Request(quote(u, safe=":/?&=%#+,;@~"), headers={
                "User-Agent": UA, "Accept": "text/html,*/*", "Accept-Language": "es-ES,es;q=0.9"})
            with urllib.request.urlopen(q, timeout=30) as x:
                return "ok", str(x.status)
        except urllib.error.HTTPError as e:
            if e.code in (404, 410):
                r = ("roto", f"la página ya no existe ({e.code})")
            else:
                r = ("duda", f"la web no permite la comprobación automática ({e.code})")
        except Exception as e:
            m = getattr(e, "reason", e)
            if isinstance(m, socket.gaierror) and m.errno == socket.EAI_NONAME:
                r = ("roto", "la web no existe")
            elif isinstance(m, ssl.SSLError):
                r = ("duda", "problema con el certificado de seguridad")
            else:
                r = ("duda", "no respondió a tiempo")
        time.sleep(5 * (intento + 1))
    return r


def main():
    d = enlaces()
    if len(d) < 50:
        sys.exit(f"Solo se han encontrado {len(d)} enlaces: revisar el programa")
    if "--listar" in sys.argv:
        print(len(d)); return
    with cf.ThreadPoolExecutor(4) as ex:
        res = dict(zip(d, ex.map(comprobar, d)))
    n = {k: [u for u in d if res[u][0] == k] for k in ("ok", "roto", "duda")}
    hoy = datetime.date.today().strftime("%d/%m/%Y")
    L = ["# Revisión de enlaces de la guía", "", f"Fecha: {hoy}", "",
         f"- Funcionan: {len(n['ok'])} de {len(d)}", f"- Rotos: {len(n['roto'])}", f"- Por comprobar a mano: {len(n['duda'])}"]
    for k, t in (("roto", "Enlaces rotos"), ("duda", "Por comprobar a mano (pueden funcionar bien)")):
        if n[k]:
            L += ["", f"## {t}", ""] + [f"- **{d[u]}**: {res[u][1]}. {u}" for u in n[k]]
    (RAIZ / ".github/revision/informe.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as f:
            f.write(f"rotos={len(n['roto'])}\n")


main()
