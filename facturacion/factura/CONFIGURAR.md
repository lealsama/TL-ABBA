# Cómo dejar Invoice Ninja y OSPOS "a la hondureña"

Siga esto después de `instalar.sh`. Tenga a mano el `empresa.json` de la empresa.

Los nombres de menú van en español y, entre paréntesis, en inglés.
La traducción cambia según la versión; si no encuentra uno, busque el nombre en inglés.

**Antes de empezar:** sin CAI (y en el futuro, sin CAEE) **no es factura fiscal**.
Todo documento debe decir: *"Este documento no es una factura fiscal."*

---

## Parte 1. Invoice Ninja (facturas de oficina, cotizaciones, clientes, cuotas)

Entre a la dirección de facturas con el correo y la clave de `.env`.
Lo primero: cambie la clave (arriba a la derecha > Perfil).

### 1.1 Datos de la empresa
Configuración (Settings) > Detalles de la compañía (Company Details):

| Campo | Qué poner |
|---|---|
| Nombre | `empresa.nombre_comercial` |
| Número de ID / Número de IVA (ID Number / VAT Number) | RTN de la empresa (14 dígitos) |
| Dirección, ciudad, teléfono, correo | de `empresa.json` |
| País (Country) | Honduras |
| Logo (pestaña Logo) | el logo de la empresa |

### 1.2 Moneda, idioma y hora
Configuración > Localización (Localization):

| Campo | Valor |
|---|---|
| Moneda (Currency) | Honduran Lempira (HNL) |
| Idioma (Language) | Español |
| Zona horaria (Timezone) | America/Tegucigalpa |
| Formato de fecha | DD/MM/AAAA |
| Primer día de la semana | Lunes |

### 1.3 Impuesto ISV 15 %
1. Configuración > Tasas de impuestos (Tax Rates) > Nueva: nombre `ISV 15%`, tasa `15`.
2. Cree otra: nombre `Exento`, tasa `0`.
3. Configuración > Configuración de impuestos (Tax Settings):
   - Impuestos por línea (Line item tax): **1**.
   - **Impuestos incluidos (Inclusive Taxes): ACTIVADO**. Así el precio ya trae el ISV.
   - Tasa por defecto: `ISV 15%`.

> Productos que no pagan ISV: en el producto ponga la tasa `Exento`.

### 1.4 Numeración `000-001-01-00000000`
Configuración > Números generados (Generated Numbers) > pestaña Facturas (Invoices):

| Campo | Valor |
|---|---|
| Patrón (Number Pattern) | `001-001-01-{$counter}` |
| Contador (Number Counter) | `1` (o el siguiente número que le toca) |
| Relleno (Number Padding) | `8` |

Resultado: `001-001-01-00000001`.
Cambie `001-001` por el establecimiento y punto de emisión que corresponda.
Para cotizaciones use otro patrón, por ejemplo `COT-001-{$counter}`.

> **Una numeración por sucursal:** cree un **Grupo** por sucursal
> (Configuración > Grupos / Group Settings) y dentro del grupo ponga su propio
> patrón (`002-001-01-{$counter}`). Los clientes de esa sucursal van en ese grupo.
> Otra opción: una compañía por sucursal (Invoice Ninja permite varias).

### 1.5 Campos personalizados (RTN y exonerados)
Configuración > Campos personalizados (Custom Fields):

| Dónde | Campo | Etiqueta |
|---|---|---|
| Clientes (Clients) | 1 | `RTN` |
| Facturas (Invoices) | 1 | `No. Orden de Compra Exenta` |
| Facturas (Invoices) | 2 | `No. Constancia Registro Exonerado` |
| Facturas (Invoices) | 3 | `No. Registro SAG` |

Reglas para la persona que factura:
- Cree un cliente llamado **Consumidor final** y úselo cuando no hay RTN.
- Si el cliente quiere RTN: escriba 14 números, sin guiones. Nombre o razón social obligatorio.
- Si llena algún campo de exonerado: ponga las líneas con tasa `Exento` (no se cobra ISV).

### 1.6 Diseño de factura con la leyenda
1. Configuración > Configuración de facturas (Invoice Settings) o Valores por defecto:
   - Pie de factura (Invoice Footer): `Este documento no es una factura fiscal.`
   - Términos (Terms): la misma frase u otras condiciones.
2. Configuración > Diseño de factura (Invoice Design):
   - Elija un diseño sencillo (Clean o Plain).
   - En "Detalles del cliente" agregue el campo personalizado **RTN**.
   - En "Detalles de la factura" agregue los 3 campos de exonerado.
   - Ponga el título **Factura** (en Personalizar / Labels, cambie "Invoice" por "Factura").
3. Vista previa: compruebe que se ven la leyenda, el RTN y el número completo.

> **Límite:** Invoice Ninja muestra el subtotal y el resumen de impuestos por tasa
> (ISV 15 % y Exento). No trae una línea aparte de "Importe exonerado".
> Si la empresa la necesita, se puede hacer un diseño personalizado (HTML) más adelante.

### 1.7 Métodos de pago y cuotas
- Al registrar un pago elija el tipo: Efectivo (Cash), Transferencia (Bank Transfer),
  Tarjeta de crédito/débito (para la máquina POS).
- En "Referencia" (Transaction Reference): No. de autorización y últimos 4 dígitos.
  **Nunca** el número completo, la fecha de vencimiento ni el CVV.
- PixelPay no viene integrado: registre el pago a mano con la referencia de PixelPay.
- **Cuotas:** en la factura use "Depósito/Parcial" (Partial/Deposit) para la prima y
  registre cada cuota como un pago parcial. El saldo pendiente se ve en el cliente.
- **Correo:** para mandar facturas por correo, llene `IN_MAIL_*` en `.env`,
  ejecute de nuevo `sudo bash instalar.sh` y luego `docker compose up -d`.

### 1.8 (Opcional) Aplicar parte de esto por API
El script `scripts/aplicar_config_invoiceninja.py` pone patrón de numeración,
relleno, leyenda, campos personalizados y la tasa ISV desde `empresa.json`.

1. Cree un token: Configuración > Gestión de cuenta (Account Management) > Integraciones > Tokens de API.
2. Vista previa (no cambia nada):
   ```bash
   python3 scripts/aplicar_config_invoiceninja.py --url https://facturas.empresa.com --token SU_TOKEN --empresa empresa.json --sucursal 001
   ```
3. Si se ve bien, repita con `--aplicar`. Al final dice `[OK]` o `[NO]` por cada ajuste.
   Lo que salga `[NO]`, hágalo a mano con los pasos de arriba.

Moneda, zona horaria, país, impuestos incluidos y diseño se hacen siempre a mano.

---

## Parte 2. OSPOS (caja, ticket 80 mm, inventario)

Entre a la dirección de caja. Usuario `admin`, clave `pointofsale`.
**Cámbiela en ese momento:** Empleados (Employees) > admin > Cambiar clave.

### 2.1 Datos de la empresa y leyenda
Configuración (Configuration) > Información (Information):

| Campo | Valor |
|---|---|
| Nombre de la empresa | nombre comercial |
| Logo | logo de la empresa |
| Dirección, teléfono, correo | de `empresa.json` |
| Política de devolución (Return Policy) | `Este documento no es una factura fiscal.` + política de cambios |

La "Política de devolución" se imprime al pie del ticket: ahí va la leyenda.

> **No borre ni cambie el pie de página de OSPOS** (© ... opensourcepos.org · versión).
> Su licencia lo exige. Ver README.md.

### 2.2 Moneda y hora
Configuración > Localización (Locale):

| Campo | Valor |
|---|---|
| Símbolo de moneda | `L` |
| Código de moneda | `HNL` |
| Decimales | `2` |
| Separador de miles / decimal | `,` / `.` |
| Zona horaria (Timezone) | America/Tegucigalpa |
| Idioma | Español |

### 2.3 ISV 15 % incluido
Configuración > Impuestos (Tax):
- Marque **Impuesto incluido (Tax Included)**.
- Impuesto por defecto 1: nombre `ISV`, tasa `15`.
- En cada producto exento ponga la tasa en `0`.

### 2.4 Sucursales = ubicaciones de inventario
Configuración > Inventario (Stock) > Ubicaciones (Stock Locations):
- Cree una ubicación por sucursal activa con nombre claro: `001 La Paz`, `005 Tienda en línea`.
- Elija la ubicación por defecto.
- Cada empleado vende desde la ubicación que se elige en la pantalla de Ventas.

Carga inicial de productos: Artículos (Items) > Importar CSV (Import).
Descargue la plantilla CSV de esa pantalla y pegue los datos del Excel de la empresa.

### 2.5 Ticket 80 mm
Configuración > Recibo (Receipt):
- Plantilla (Receipt Template): la corta o la de por defecto, la que mejor quepa.
- Mostrar impuestos: sí.
- Imprimir después de la venta: sí.
- Ajuste tamaño de letra y márgenes en esa misma pantalla.

En la computadora de la caja:
1. Instale la impresora térmica con su driver y papel **80 mm** (ancho de impresión 72 mm).
2. En el navegador, al imprimir: márgenes "Ninguno", escala 100 %, sin encabezados.
3. Haga una venta de prueba y revise que se lean el número, los totales y la leyenda.

### 2.6 Numeración del comprobante
Configuración > Factura (Invoice):
- Active la numeración de factura.
- En el formato escriba el prefijo `001-001-01-` seguido del código de correlativo
  que muestra la ayuda de esa pantalla.

> **Límite importante:** OSPOS lleva **un solo correlativo** para toda la instalación.
> Si cada sucursal necesita su propia cuenta (`001-...`, `002-...`), hay dos caminos:
> (a) una copia de OSPOS por sucursal (otro servicio en `docker-compose.yml`), o
> (b) usar Invoice Ninja por grupos para esa sucursal.
> Decídalo con la empresa antes de entregar.

### 2.7 Clientes, RTN y exonerados
- Cree el cliente **Consumidor final**: es el que se usa si no hay RTN.
- RTN del cliente: en el campo **Número de cuenta (Account #)** (14 números, sin guiones).
- Cliente exonerado: quite la marca **Gravable (Taxable)** en su ficha.
- Los 3 números de exoneración (orden exenta, constancia, SAG): escríbalos en el
  **Comentario** de la venta, para que salgan en el comprobante.

### 2.8 Formas de pago
Configuración > General: deje Efectivo, Tarjeta de débito/crédito y agregue
`Transferencia` y `PixelPay` si su versión permite tipos de pago propios.
Si no, use "Cheque/Otro" y escriba el detalle en el comentario.
Tarjeta: solo No. de autorización y últimos 4 dígitos.

---

## Parte 3. Revisión final (marque cada uno)

- [ ] Claves por defecto cambiadas (Invoice Ninja y OSPOS).
- [ ] Moneda Lempira y hora de Tegucigalpa en los dos.
- [ ] ISV 15 % incluido en el precio, y tasa Exento creada.
- [ ] Número sale como `001-001-01-00000001`.
- [ ] Leyenda "Este documento no es una factura fiscal." en factura PDF y en ticket.
- [ ] RTN y "Consumidor final" funcionan.
- [ ] Campos de exonerado salen en el documento.
- [ ] Ticket de 80 mm se imprime bien.
- [ ] Pie de página de OSPOS intacto.
- [ ] Primer respaldo hecho y copiado fuera del VPS.
