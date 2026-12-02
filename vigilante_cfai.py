#!/usr/bin/env python3
"""Vigila la formación «Soudeur assembleur industriel» (CFAI Aquitaine).
Avisa por ntfy (push al móvil). Uso:
    python vigilante_cfai.py --test     # prueba la notificación
    python vigilante_cfai.py            # una revisión (ejecútalo con cron cada 5-10 min)
Requisitos: pip install requests playwright && playwright install chromium
"""
import os, sys, re, json, datetime, pathlib, requests
from playwright.sync_api import sync_playwright

NTFY_TOPIC = os.environ.get("NTFY_TOPIC", "CAMBIA-ESTO-por-un-nombre-largo-y-secreto")  # el mismo que suscribes en la app ntfy
HASTA = datetime.date(2027, 2, 28)
STATE = pathlib.Path(__file__).with_name("estado_cfai.json")

URLS = [
    "https://www.cmaformation-na.fr/formations/search?quoi=Soudeur+assembleur+industriel&ou=B%C3%A8gles&numero_departement=33",
]

FORMACION = re.compile(r"sou(?:deur|dure)[\s-]+assembleur[\s-]+industriel|\bS\.?A\.?I\.?\b", re.I)
RESPONSABLE = re.compile(r"CFAI[\s-]+AQUITAINE", re.I)
ABIERTA = re.compile(r"postuler|candidater|s'inscrire|inscription ouverte|places? disponibles?", re.I)


def avisar(titulo, texto, prioridad="default"):
    # Cabeceras sin tildes (requisito HTTP)
    requests.post(f"https://ntfy.sh/{NTFY_TOPIC}", data=texto.encode("utf-8"),
                  headers={"Title": titulo, "Priority": prioridad, "Tags": "rotating_light"}, timeout=20)


def leer(url):
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page()
        pg.goto(url, wait_until="networkidle", timeout=60000)
        pg.wait_for_timeout(3000)  # la lista de CMaFormation carga por JS
        txt = pg.inner_text("body")
        b.close()
    return txt


def main():
    if "--test" in sys.argv:
        avisar("Prueba CFAI", "Si ves esto, las notificaciones funcionan.", "high")
        return
    if datetime.date.today() > HASTA:
        return
    estado = json.loads(STATE.read_text()) if STATE.exists() else {}
    ahora = datetime.datetime.now().strftime("%d/%m/%Y %H:%M")
    for url in URLS:
        try:
            txt = leer(url)
        except Exception as e:
            print("Error", url, e)
            continue
        # Busca por bloques: formación + CFAI Aquitaine cerca
        coincide = [m for m in re.split(r"\n{2,}", txt)
                    if FORMACION.search(m) and RESPONSABLE.search(m)]
        if coincide and not estado.get(url, {}).get("alertado"):
            abierta = any(ABIERTA.search(m) for m in coincide)
            avisar("CFAI AQUITAINE: POSIBLE SESION SAI" + (" - CANDIDATURA?" if abierta else ""),
                   f"Detectado {ahora}\n{url}\n\n{coincide[0][:300]}\n\nVerifica a mano: plazas, fecha y boton de candidatura.",
                   "urgent")
            estado.setdefault(url, {})["alertado"] = True
    STATE.write_text(json.dumps(estado))


if __name__ == "__main__":
    main()
