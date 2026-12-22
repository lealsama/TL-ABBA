# Comprobante de Pago — Honduras

Programa sencillo para emitir **comprobantes de pago** (recibos de abono) en PDF.
Sirve para cualquier empresa que cobra en partes: abonos, cuotas, primas, créditos.

> **Factura ≠ Comprobante de pago.**
> La *factura* dice **qué se vendió**. El *comprobante de pago* dice **cuánto se pagó y cuánto se debe todavía**.
> Para la factura use el repositorio hermano **factura-honduras**.

⚠️ Este comprobante **no es un documento fiscal**: no lleva CAI y no sirve para crédito fiscal del ISV.
Cada PDF lleva la leyenda *"Este documento no es una factura fiscal."*

---

## Qué hace

- Registra una cuenta (una factura que se va a pagar en partes).
- Registra cada pago y genera el comprobante en PDF: **carta** (con firma) y **ticket 80 mm**.
- Lleva el saldo: saldo anterior → pago → saldo nuevo. Cuando el saldo llega a 0, pone **CUENTA CANCELADA**.
- Numeración propia por sucursal: `RP-001-00000001`.
- Acepta RTN del cliente (14 dígitos, opcional).
- No deja cobrar más de lo que se debe.
- Exporta todos los pagos a CSV (para Excel).
- Todo se guarda en un archivo local (SQLite). No necesita internet ni servidor.

## Instalación

1. Instale **Python 3.10 o más nuevo** (python.org). En Windows marque *"Add Python to PATH"*.
2. En esta carpeta:
   ```bash
   pip install -r requirements.txt
   ```
3. Copie `config.example.json` como `config.json` y llene los datos de la empresa:
   nombre, RTN, dirección, teléfono, sucursales y formas de pago.

## Uso

```bash
# 1. Registrar la cuenta (la factura que se pagará en partes)
python comprobante.py cuenta --factura 000-001-01-00000125 --cliente "Juan Pérez" --total 12000 --concepto "Paquete Roatán 4 días"

# 2. Registrar un pago -> genera los PDF en la carpeta comprobantes/
python comprobante.py pago --factura 000-001-01-00000125 --monto 3000 --forma efectivo --recibio "Ana"

# Pago con tarjeta: solo No. de autorización o últimos 4 dígitos, NUNCA el número completo
python comprobante.py pago --factura 000-001-01-00000125 --monto 4500 --forma tarjeta_pos --referencia "AUT 483920 / ****4821"

# 3. Ver pagos y saldo
python comprobante.py saldo --factura 000-001-01-00000125

# Ver todas las cuentas / solo las que deben
python comprobante.py listar
python comprobante.py listar --pendientes

# Volver a sacar un PDF
python comprobante.py reimprimir RP-001-00000002

# Exportar a Excel (CSV)
python comprobante.py exportar pagos.csv
```

Opciones de `pago`:
| Opción | Para qué |
|---|---|
| `--forma` | una de las `formas_pago` de config.json |
| `--referencia` | No. de transferencia, depósito o autorización de tarjeta |
| `--sucursal` | id de la sucursal (si no, usa `sucursal_por_defecto`) |
| `--formato carta` / `ticket` | qué PDF sacar (por defecto los dos) |
| `--nota` | texto libre (ej. "Cuota 2 de 4") |

## Ejemplo: agencia de viajes con cuotas

Paquete de L 12,000: prima L 3,000 + 3 cuotas de L 3,000.
Se registra la cuenta una vez y cada cuota es un `pago --nota "Cuota 1 de 3"`.
En la última cuota el comprobante sale con **CUENTA CANCELADA**.

## Respaldo

Todo está en `datos/comprobantes.db`. Copie ese archivo a una USB o a la nube **cada semana**.
Si se pierde, se pierden los saldos.

## Seguridad

- `config.json`, `datos/`, `comprobantes/` y los CSV **no se suben** al repositorio (ver `.gitignore`).
- Nunca guarde número completo de tarjeta, fecha de vencimiento ni CVV.

## Archivos

| Archivo | Qué es |
|---|---|
| `comprobante.py` | el programa |
| `config.example.json` | plantilla de configuración |
| `requirements.txt` | dependencias (reportlab) |
| `.gitignore` | evita subir datos reales |
