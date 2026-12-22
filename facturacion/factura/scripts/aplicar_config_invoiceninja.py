#!/usr/bin/env python3
"""
OPCIONAL. Aplica parte de empresa.json a Invoice Ninja v5 por su API.

Qué hace:
  - Lee la empresa actual (GET /api/v1/companies).
  - Cambia: patrón de numeración de facturas y cotizaciones, relleno del
    correlativo, pie de factura (leyenda) y términos.
  - Pone etiquetas de campos personalizados (RTN y exonerados).  [EXPERIMENTAL]
  - Crea la tasa "ISV 15%".                                         [EXPERIMENTAL]
  - Vuelve a leer la empresa y dice qué cambio SÍ quedó guardado.

Qué NO hace (hágalo a mano, ver CONFIGURAR.md): moneda, zona horaria, país,
impuestos incluidos en el precio, diseño de factura.

Por defecto SOLO MUESTRA lo que haría. Para enviar los cambios use --aplicar.
Pruébelo primero en una instalación de prueba.

Uso:
  python3 aplicar_config_invoiceninja.py --url https://facturas.empresa.com \
      --token SU_TOKEN --empresa ../empresa.json --sucursal 001 [--aplicar]

El token se crea en Invoice Ninja: Configuración > Gestión de cuenta >
Integraciones > Tokens de API. También se puede pasar en la variable IN_TOKEN.
Solo usa la biblioteca estándar de Python.
"""
import argparse
import json
import os
import sys
import urllib.error
import urllib.request


def llamar(url, token, metodo="GET", datos=None):
    cuerpo = json.dumps(datos).encode("utf-8") if datos is not None else None
    req = urllib.request.Request(url, data=cuerpo, method=metodo)
    req.add_header("X-API-TOKEN", token)            # cabecera confirmada en el openapi oficial
    req.add_header("X-Requested-With", "XMLHttpRequest")
    req.add_header("Content-Type", "application/json")
    req.add_header("Accept", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read().decode("utf-8") or "{}")
    except urllib.error.HTTPError as e:
        detalle = e.read().decode("utf-8", "replace")[:500]
        raise SystemExit(f"Error HTTP {e.code} en {metodo} {url}: {detalle}")
    except urllib.error.URLError as e:
        raise SystemExit(f"No se pudo conectar a {url}: {e.reason}")


def main():
    p = argparse.ArgumentParser(description="Aplica empresa.json a Invoice Ninja v5 (opcional).")
    p.add_argument("--url", required=True, help="URL de Invoice Ninja, ej. https://facturas.empresa.com")
    p.add_argument("--token", default=os.environ.get("IN_TOKEN"), help="Token de API (o variable IN_TOKEN)")
    p.add_argument("--empresa", default="empresa.json", help="Ruta de empresa.json")
    p.add_argument("--sucursal", default="001", help="Código de establecimiento para la numeración (001-005)")
    p.add_argument("--punto", default=None, help="Punto de emisión (por defecto, el de la sucursal)")
    p.add_argument("--aplicar", action="store_true", help="Enviar los cambios (sin esto solo muestra)")
    a = p.parse_args()

    if not a.token:
        sys.exit("Falta el token: use --token o la variable IN_TOKEN.")
    with open(a.empresa, encoding="utf-8") as f:
        emp = json.load(f)

    suc = next((s for s in emp["sucursales"] if s["establecimiento"] == a.sucursal), None)
    if suc is None:
        sys.exit(f"No hay sucursal con establecimiento {a.sucursal} en {a.empresa}.")
    punto = a.punto or suc.get("punto_emision", "001")
    tipo = emp["documento"]["partes_numero"]["tipo_documento"]
    digitos = emp["documento"]["partes_numero"]["correlativo_digitos"]
    leyenda = emp["documento"]["leyenda"]

    base = a.url.rstrip("/") + "/api/v1"

    # Nombres de ajustes tomados de app/DataMapper/CompanySettings.php (v5-stable).
    # counter_padding no se confirmó en la documentación: el script revisa si se guardó.
    nuevos = {
        "invoice_number_pattern": f"{a.sucursal}-{punto}-{tipo}-{{$counter}}",
        "invoice_number_counter": emp["documento"]["numero_inicial"],
        "quote_number_pattern": f"COT-{a.sucursal}-{{$counter}}",
        "counter_padding": digitos,
        "invoice_footer": leyenda,
        "invoice_terms": leyenda,
    }

    # Etiquetas de campos personalizados. [EXPERIMENTAL: claves no confirmadas en la doc]
    exo = [c["etiqueta"] for c in emp["compra_exonerada"]["campos"]]
    campos = {
        "client1": "RTN",
        "invoice1": exo[0],
        "invoice2": exo[1],
        "invoice3": exo[2],
    }

    datos = llamar(base + "/companies", a.token)
    lista = datos.get("data") or []
    if not lista:
        sys.exit("La API no devolvió ninguna empresa. ¿El token es correcto?")
    comp = lista[0]
    cid = comp["id"]
    ajustes = dict(comp.get("settings") or {})
    print(f"Empresa: {ajustes.get('name', '(sin nombre)')}  id={cid}")
    print("Cambios de ajustes:")
    for k, v in nuevos.items():
        print(f"  {k}: {ajustes.get(k)!r} -> {v!r}")
    print("Campos personalizados:", campos)
    print("Tasa nueva: ISV 15%")

    if not a.aplicar:
        print("\nSolo vista previa. Agregue --aplicar para enviar.")
        return

    ajustes.update(nuevos)
    cf = dict(comp.get("custom_fields") or {})
    cf.update(campos)
    llamar(f"{base}/companies/{cid}", a.token, "PUT", {"settings": ajustes, "custom_fields": cf})

    try:
        llamar(base + "/tax_rates", a.token, "POST",
               {"name": f"{emp['impuesto']['nombre']} {emp['impuesto']['tasa']}%", "rate": emp["impuesto"]["tasa"]})
        print("Tasa ISV creada (revise en Configuración > Tasas de impuestos).")
    except SystemExit as e:
        print(f"AVISO: no se pudo crear la tasa por API; créela a mano. ({e})")

    # Comprobar qué quedó guardado.
    comp2 = next(c for c in llamar(base + "/companies", a.token)["data"] if c["id"] == cid)
    s2 = comp2.get("settings") or {}
    print("\nResultado:")
    for k, v in nuevos.items():
        ok = str(s2.get(k)) == str(v)
        print(f"  [{'OK' if ok else 'NO'}] {k} = {s2.get(k)!r}")
    cf2 = comp2.get("custom_fields") or {}
    for k, v in campos.items():
        ok = str(cf2.get(k, "")).split("|")[0] == v
        print(f"  [{'OK' if ok else 'NO'}] campo {k} = {cf2.get(k)!r}")
    print("Lo marcado NO hágalo a mano siguiendo CONFIGURAR.md.")


if __name__ == "__main__":
    main()
