#!/usr/bin/env python3
"""Comprobantes de pago (abonos, cuotas, anticipos) para pequeñas empresas de Honduras.

Uso rápido:
  python comprobante.py cuenta  --factura 001-001-01-00000025 --cliente "Ana López" --total 10000
  python comprobante.py pago    --factura 001-001-01-00000025 --monto 4000 --forma efectivo
  python comprobante.py saldo   --factura 001-001-01-00000025
  python comprobante.py listar
  python comprobante.py reimprimir RP-001-00000001
  python comprobante.py exportar pagos.csv

Este documento NO es una factura fiscal: solo prueba que se recibió dinero.
"""
import argparse
import csv
import json
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

AQUI = Path(__file__).resolve().parent


# ---------------------------------------------------------------- configuración
def cargar_config(ruta):
    ruta = Path(ruta)
    if not ruta.exists():
        sys.exit(f"No existe {ruta}. Copie config.example.json como config.json y llénelo.")
    with open(ruta, encoding="utf-8-sig") as f:
        cfg = json.load(f)
    for clave in ("empresa", "sucursales", "numeracion", "moneda", "formas_pago"):
        if clave not in cfg:
            sys.exit(f"Falta '{clave}' en {ruta}.")
    return cfg


def sucursal(cfg, sid):
    sid = sid or cfg.get("sucursal_por_defecto") or cfg["sucursales"][0]["id"]
    for s in cfg["sucursales"]:
        if s["id"] == sid:
            return s
    sys.exit(f"Sucursal '{sid}' no está en config.json.")


def dinero(cfg, v):
    return f"{cfg['moneda']['simbolo']} {v:,.2f}"


# ---------------------------------------------------------------- base de datos
ESQUEMA = """
CREATE TABLE IF NOT EXISTS cuentas (
  factura   TEXT PRIMARY KEY,
  cliente   TEXT NOT NULL,
  rtn       TEXT,
  concepto  TEXT,
  total     REAL NOT NULL CHECK (total > 0),
  creada    TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS pagos (
  numero         TEXT PRIMARY KEY,
  sucursal       TEXT NOT NULL,
  correlativo    INTEGER NOT NULL,
  fecha          TEXT NOT NULL,
  factura        TEXT NOT NULL REFERENCES cuentas(factura),
  monto          REAL NOT NULL CHECK (monto > 0),
  forma          TEXT NOT NULL,
  referencia     TEXT,
  saldo_anterior REAL NOT NULL,
  saldo_nuevo    REAL NOT NULL,
  recibio        TEXT,
  nota           TEXT,
  UNIQUE (sucursal, correlativo)
);
"""


def abrir_bd(cfg):
    ruta = AQUI / cfg.get("base_datos", "datos/comprobantes.db")
    ruta.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(ruta)
    con.row_factory = sqlite3.Row
    con.executescript(ESQUEMA)
    return con


def saldo_de(con, factura):
    c = con.execute("SELECT total FROM cuentas WHERE factura=?", (factura,)).fetchone()
    if not c:
        return None
    pagado = con.execute("SELECT COALESCE(SUM(monto),0) FROM pagos WHERE factura=?", (factura,)).fetchone()[0]
    return round(c["total"] - pagado, 2)


# ---------------------------------------------------------------- PDF
def generar_pdf(cfg, p, cuenta, ruta, formato):
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.units import mm
    from reportlab.pdfgen import canvas

    emp, suc = cfg["empresa"], sucursal(cfg, p["sucursal"])
    filas = [
        ("Fecha", p["fecha"]),
        ("Cliente", cuenta["cliente"]),
        ("RTN cliente", cuenta["rtn"] or "Consumidor final"),
        ("Factura relacionada", p["factura"]),
        ("Concepto", cuenta["concepto"] or "Abono a cuenta"),
        ("Forma de pago", p["forma"]),
        ("Referencia", p["referencia"] or "—"),
        ("Recibió", p["recibio"] or "—"),
    ]
    montos = [
        ("Total de la factura", dinero(cfg, cuenta["total"])),
        ("Saldo anterior", dinero(cfg, p["saldo_anterior"])),
        ("MONTO RECIBIDO", dinero(cfg, p["monto"])),
        ("Saldo pendiente", dinero(cfg, p["saldo_nuevo"])),
    ]
    leyenda = cfg.get("leyenda", "Este documento no es una factura fiscal.")

    if formato == "ticket":
        ancho = 80 * mm
        alto = (95 + 6 * (len(filas) + len(montos))) * mm
        c = canvas.Canvas(str(ruta), pagesize=(ancho, alto))
        x0, x1, y, fs = 4 * mm, ancho - 4 * mm, alto - 8 * mm, 8
    else:
        ancho, alto = letter
        c = canvas.Canvas(str(ruta), pagesize=letter)
        x0, x1, y, fs = 25 * mm, ancho - 25 * mm, alto - 25 * mm, 11

    def centro(t, tam, negrita=False):
        nonlocal y
        c.setFont("Helvetica-Bold" if negrita else "Helvetica", tam)
        c.drawCentredString(ancho / 2, y, t)
        y -= tam * 1.45

    def fila(a, b, negrita=False):
        nonlocal y
        c.setFont("Helvetica-Bold" if negrita else "Helvetica", fs)
        c.drawString(x0, y, a)
        c.drawRightString(x1, y, str(b))
        y -= fs * 1.6

    def linea():
        nonlocal y
        y -= fs * 0.3
        c.setDash(2, 2)
        c.line(x0, y, x1, y)
        c.setDash()
        y -= fs * 1.2

    centro(emp["nombre_comercial"], fs + 4, True)
    if emp.get("rtn"):
        centro(f"RTN: {emp['rtn']}", fs - 1)
    centro(suc.get("direccion") or emp.get("direccion", ""), fs - 1)
    if suc.get("telefono") or emp.get("telefono"):
        centro(f"Tel: {suc.get('telefono') or emp.get('telefono')}", fs - 1)
    linea()
    y -= fs * 0.5
    centro("COMPROBANTE DE PAGO", fs + 3 if formato == "ticket" else fs + 5, True)
    centro(f"No. {p['numero']}", fs + 1, True)
    linea()
    for a, b in filas:
        fila(a + ":", b)
    linea()
    for i, (a, b) in enumerate(montos):
        fila(a, b, negrita=(i == 2))
    linea()
    if p["nota"]:
        c.setFont("Helvetica-Oblique", fs - 1)
        c.drawString(x0, y, p["nota"][:90])
        y -= fs * 1.8
    centro(leyenda, fs - 1, True)
    if p["saldo_nuevo"] <= 0:
        centro("CUENTA CANCELADA — ¡Gracias!", fs, True)
    if formato != "ticket":
        y -= 30 * mm
        c.line(ancho / 2 - 35 * mm, y, ancho / 2 + 35 * mm, y)
        y -= fs * 1.4
        centro("Firma y sello", fs - 1)
    c.showPage()
    c.save()


def salida_pdf(cfg, p, cuenta, formatos):
    carpeta = AQUI / cfg.get("carpeta_pdf", "comprobantes")
    carpeta.mkdir(parents=True, exist_ok=True)
    rutas = []
    for fmt in formatos:
        ruta = carpeta / f"{p['numero']}_{fmt}.pdf"
        generar_pdf(cfg, p, cuenta, ruta, fmt)
        rutas.append(ruta)
    return rutas


# ---------------------------------------------------------------- comandos
def cmd_cuenta(cfg, con, a):
    if a.total <= 0:
        sys.exit("El total debe ser mayor que 0.")
    if a.rtn and not (a.rtn.isdigit() and len(a.rtn) == 14):
        sys.exit("El RTN debe tener 14 números.")
    try:
        con.execute("INSERT INTO cuentas VALUES (?,?,?,?,?,?)",
                    (a.factura, a.cliente, a.rtn, a.concepto, round(a.total, 2), datetime.now().isoformat(timespec="seconds")))
        con.commit()
    except sqlite3.IntegrityError:
        sys.exit(f"La factura {a.factura} ya tiene cuenta.")
    print(f"Cuenta creada: factura {a.factura}, {a.cliente}, total {dinero(cfg, a.total)}")


def cmd_pago(cfg, con, a):
    cuenta = con.execute("SELECT * FROM cuentas WHERE factura=?", (a.factura,)).fetchone()
    if not cuenta:
        sys.exit(f"No hay cuenta para la factura {a.factura}. Créela primero con: cuenta")
    if a.forma not in cfg["formas_pago"]:
        sys.exit(f"Forma de pago no válida. Use una de: {', '.join(cfg['formas_pago'])}")
    saldo = saldo_de(con, a.factura)
    monto = round(a.monto, 2)
    if monto <= 0:
        sys.exit("El monto debe ser mayor que 0.")
    if monto > saldo + 0.001:
        sys.exit(f"El monto ({dinero(cfg, monto)}) es mayor que el saldo ({dinero(cfg, saldo)}).")
    suc = sucursal(cfg, a.sucursal)
    num = cfg["numeracion"]
    with con:
        ultimo = con.execute("SELECT COALESCE(MAX(correlativo),0) FROM pagos WHERE sucursal=?", (suc["id"],)).fetchone()[0]
        corr = max(ultimo + 1, int(num.get("inicio", 1)))
        numero = f"{num['prefijo']}-{suc['establecimiento']}-{corr:0{int(num['digitos'])}d}"
        p = dict(numero=numero, sucursal=suc["id"], correlativo=corr,
                 fecha=datetime.now().strftime("%d/%m/%Y %H:%M"), factura=a.factura, monto=monto,
                 forma=a.forma, referencia=a.referencia, saldo_anterior=saldo,
                 saldo_nuevo=round(saldo - monto, 2), recibio=a.recibio, nota=a.nota)
        con.execute("INSERT INTO pagos VALUES (:numero,:sucursal,:correlativo,:fecha,:factura,:monto,:forma,"
                    ":referencia,:saldo_anterior,:saldo_nuevo,:recibio,:nota)", p)
    rutas = salida_pdf(cfg, p, cuenta, a.formato)
    print(f"Comprobante {numero}: recibido {dinero(cfg, monto)}, saldo {dinero(cfg, p['saldo_nuevo'])}")
    for r in rutas:
        print(f"  PDF: {r}")


def cmd_saldo(cfg, con, a):
    cuenta = con.execute("SELECT * FROM cuentas WHERE factura=?", (a.factura,)).fetchone()
    if not cuenta:
        sys.exit(f"No hay cuenta para la factura {a.factura}.")
    print(f"Factura {a.factura} — {cuenta['cliente']}")
    print(f"  Total:  {dinero(cfg, cuenta['total'])}")
    for r in con.execute("SELECT numero, fecha, monto, forma FROM pagos WHERE factura=? ORDER BY fecha", (a.factura,)):
        print(f"  {r['numero']}  {r['fecha']}  {dinero(cfg, r['monto'])}  ({r['forma']})")
    print(f"  Saldo:  {dinero(cfg, saldo_de(con, a.factura))}")


def cmd_listar(cfg, con, a):
    filas = con.execute("SELECT factura, cliente, total FROM cuentas ORDER BY creada").fetchall()
    if not filas:
        print("No hay cuentas.")
    for r in filas:
        s = saldo_de(con, r["factura"])
        if a.pendientes and s <= 0:
            continue
        print(f"{r['factura']:<24} {r['cliente'][:28]:<28} total {dinero(cfg, r['total']):>14}  saldo {dinero(cfg, s):>14}")


def cmd_reimprimir(cfg, con, a):
    p = con.execute("SELECT * FROM pagos WHERE numero=?", (a.numero,)).fetchone()
    if not p:
        sys.exit(f"No existe el comprobante {a.numero}.")
    cuenta = con.execute("SELECT * FROM cuentas WHERE factura=?", (p["factura"],)).fetchone()
    for r in salida_pdf(cfg, dict(p), cuenta, a.formato):
        print(f"PDF: {r}")


def cmd_exportar(cfg, con, a):
    filas = con.execute("SELECT p.*, c.cliente, c.rtn FROM pagos p JOIN cuentas c USING(factura) ORDER BY p.fecha").fetchall()
    with open(a.archivo, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["numero", "fecha", "sucursal", "factura", "cliente", "rtn", "monto", "forma",
                    "referencia", "saldo_anterior", "saldo_nuevo", "recibio", "nota"])
        for r in filas:
            w.writerow([r["numero"], r["fecha"], r["sucursal"], r["factura"], r["cliente"], r["rtn"], r["monto"],
                        r["forma"], r["referencia"], r["saldo_anterior"], r["saldo_nuevo"], r["recibio"], r["nota"]])
    print(f"{len(filas)} pagos exportados a {a.archivo} (se abre en Excel).")


def main():
    ap = argparse.ArgumentParser(description="Comprobantes de pago (no fiscal) - Honduras")
    ap.add_argument("--config", default=str(AQUI / "config.json"))
    sub = ap.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("cuenta", help="registrar una factura que se pagará en abonos")
    s.add_argument("--factura", required=True)
    s.add_argument("--cliente", required=True)
    s.add_argument("--rtn")
    s.add_argument("--concepto")
    s.add_argument("--total", type=float, required=True)

    s = sub.add_parser("pago", help="registrar un pago y generar el comprobante")
    s.add_argument("--factura", required=True)
    s.add_argument("--monto", type=float, required=True)
    s.add_argument("--forma", required=True)
    s.add_argument("--referencia")
    s.add_argument("--sucursal")
    s.add_argument("--recibio")
    s.add_argument("--nota")
    s.add_argument("--formato", nargs="+", choices=["carta", "ticket"], default=["carta", "ticket"])

    s = sub.add_parser("saldo", help="ver pagos y saldo de una factura")
    s.add_argument("--factura", required=True)

    s = sub.add_parser("listar", help="ver todas las cuentas")
    s.add_argument("--pendientes", action="store_true", help="solo las que deben")

    s = sub.add_parser("reimprimir", help="volver a generar el PDF de un comprobante")
    s.add_argument("numero")
    s.add_argument("--formato", nargs="+", choices=["carta", "ticket"], default=["carta", "ticket"])

    s = sub.add_parser("exportar", help="exportar todos los pagos a CSV")
    s.add_argument("archivo")

    a = ap.parse_args()
    cfg = cargar_config(a.config)
    con = abrir_bd(cfg)
    {"cuenta": cmd_cuenta, "pago": cmd_pago, "saldo": cmd_saldo, "listar": cmd_listar,
     "reimprimir": cmd_reimprimir, "exportar": cmd_exportar}[a.cmd](cfg, con, a)


if __name__ == "__main__":
    main()
