# Kit de facturación para pequeñas empresas de Honduras

Dos programas libres, listos para instalar en el servidor **de cada empresa**:

| Programa | Para qué | Dirección |
|---|---|---|
| **Invoice Ninja v5** | facturas de oficina, cotizaciones, clientes, pagos y cuotas | `facturas.empresa.com` (o `IP:8080`) |
| **OSPOS** (Open Source Point of Sale) | caja, ticket 80 mm, inventario por sucursal | `caja.empresa.com` (o `IP:8081`) |

Cada empresa tiene **su propio VPS, sus propios datos y sus propias claves**.
Leonel instala y configura; **no** aloja el sistema para otros.

> Este repositorio es para la **factura** (qué se vendió).
> Para los **comprobantes de pago** (abonos, cuotas, saldo) use el repositorio hermano
> **comprobante-pago-honduras**, que funciona sin servidor en una sola PC.

---

## ⚠️ Avisos importantes (léalos con la empresa)

### a) No es factura fiscal
Sin **CAI** de la SAR (y, cuando le toque, sin **CAEE** de factura electrónica,
Acuerdo SAR 739-2026), lo que sale de este kit es un **comprobante interno**.
Por eso todo documento lleva: *"Este documento no es una factura fiscal."*
Invoice Ninja y OSPOS **no** se conectan con la SAR.
`empresa.json` ya trae campos reservados (`codigo_caee`, `firma_electronica`,
`codigo_qr`, `estado_envio_sar`) para cuando la empresa use un proveedor autorizado.

### b) Licencias
| Programa | Licencia | Qué permite | Qué NO permite |
|---|---|---|---|
| Invoice Ninja v5 | **Elastic License 2.0** (confirmado en el archivo LICENSE de su repositorio) | usarlo, instalarlo en el servidor de cada empresa, cobrar por instalar y configurar | "proveer el software a terceros como servicio alojado o administrado"; quitar o saltarse la llave de licencia; borrar avisos de copyright |
| OSPOS | **MIT con una condición extra** (confirmado en su LICENSE) | usarlo, cambiarlo, instalarlo para cualquiera | quitar o cambiar el pie de página con la firma (© 2010 - año · opensourcepos.org · versión); decir que el programa es suyo |

En palabras sencillas:
- ✅ Cada empresa instala Invoice Ninja **en su propio VPS, pagado por ella** → permitido.
- ✅ Leonel cobra por **instalar, configurar, capacitar y dar soporte** → permitido.
- ⚠️ Leonel tiene un solo servidor y da "facturación en línea" a varias empresas por una cuota
  → eso es **servicio alojado**: **no lo haga** sin licencia comercial de Invoice Ninja.
- ⚠️ Quitar el logo o la marca "Invoice Ninja" de las facturas (marca blanca) es una función
  de pago de ellos. No intente saltársela.
- ⚠️ En OSPOS **nunca** borre ni cambie el pie de página de las pantallas.

> Esto no es asesoría legal. Ante una duda de un caso real, consulte a Invoice Ninja
> o a un abogado.

### c) Si la empresa viene de Hondukash
**Antes de cancelar Hondukash**, exporte todo lo que permita: clientes, productos,
facturas emitidas, pagos y saldos (Excel/CSV/PDF). Guárdelo en 2 lugares.
Revise con su contador cuánto tiempo debe conservar las facturas viejas.
Luego importe clientes y productos con las opciones de "Importar" de cada programa.

---

## Requisitos

- Un VPS Linux **Ubuntu 22.04 o 24.04**, con **mínimo 2 GB de RAM**, 1 CPU, 25 GB de disco.
  (Con 1 GB de RAM agregue 2 GB de swap; puede ir lento al generar PDFs.)
- Acceso por SSH con un usuario que pueda usar `sudo`.
- (Opcional, recomendado) un dominio, para HTTPS: `facturas.empresa.com` y `caja.empresa.com`.

## Costos aproximados (los paga la empresa)

| Cosa | Costo |
|---|---|
| VPS 2 GB RAM | ~USD 5-12 al mes según proveedor |
| Dominio `.com` | ~USD 10-15 al año (opcional) |
| Certificado HTTPS | gratis (Let's Encrypt, lo pide Caddy solo) |
| Invoice Ninja y OSPOS autoinstalados | gratis |
| Impresora térmica 80 mm | compra única |
| Copia de respaldos fuera del VPS | gratis a pocos USD/mes |

Confirme el precio del VPS el día que lo contrate: cambian seguido.

---

## Archivos del kit

| Archivo | Qué es |
|---|---|
| `docker-compose.yml` | los 6 contenedores (+ Caddy opcional) |
| `.env.example` | plantilla de datos y claves de la empresa |
| `empresa.example.json` | parámetros de facturación de Honduras |
| `instalar.sh` | instala Docker, crea `.env` con claves al azar y levanta todo |
| `respaldar.sh` / `restaurar.sh` | respaldo con retención y restauración |
| `CONFIGURAR.md` | qué tocar en las pantallas para dejarlo "a la hondureña" |
| `Caddyfile` | HTTPS automático por subdominio |
| `nginx/` | configuración oficial de Invoice Ninja |
| `scripts/comun.sh` | funciones que usan los scripts |
| `scripts/aplicar_config_invoiceninja.py` | opcional: aplica parte de `empresa.json` por API |

Lo que se crea al instalar (**no lo comparta**): `.env`, `invoiceninja.env`, `docker-config/`.

---

## Instalación en un VPS (paso a paso)

1. **Si usará dominio:** cree 2 registros DNS tipo **A** que apunten a la IP del VPS:
   `facturas` y `caja`. Espere a que respondan (`ping facturas.empresa.com`).
2. **Copie el kit al VPS** (desde su PC):
   ```bash
   scp -r kit-facturacion usuario@IP-DEL-VPS:/tmp/
   ```
   y en el VPS:
   ```bash
   sudo mv /tmp/kit-facturacion /opt/kit-facturacion
   cd /opt/kit-facturacion
   ```
3. **Instale:**
   ```bash
   sudo bash instalar.sh
   ```
   Le pregunta nombre, correo y si usará HTTPS. Las claves se crean solas en `.env`.
4. **Abra el firewall** (si el proveedor lo tiene):
   - Con HTTPS: puertos 22, 80 y 443.
   - Sin HTTPS: 22, 8080 y 8081.
   ```bash
   sudo ufw allow 22 && sudo ufw allow 80 && sudo ufw allow 443 && sudo ufw enable
   ```
   > Docker publica sus puertos por fuera de `ufw`. Con HTTPS, `instalar.sh` pone
   > `PUERTO_IP=127.0.0.1` para que 8080/8081 no queden abiertos a internet.
5. Espere 2-3 minutos y entre a las dos direcciones que muestra el instalador.
6. **Cambie las claves por defecto** (OSPOS: `admin` / `pointofsale`).
7. Siga **`CONFIGURAR.md`**.
8. **Programe el respaldo diario** (ver abajo).

### Comandos útiles
```bash
cd /opt/kit-facturacion
sudo docker compose ps                     # ver qué está corriendo
sudo docker compose logs -f app            # ver errores de Invoice Ninja
sudo docker compose logs -f ospos          # ver errores de OSPOS
sudo docker compose pull && sudo bash instalar.sh   # actualizar (haga respaldo antes)
```
Si usa HTTPS, agregue `--profile https` a los comandos `docker compose`.

---

## Respaldos

```bash
sudo bash respaldar.sh
```
Guarda en `/opt/respaldos-facturacion/respaldo_FECHA/`:
las 2 bases de datos, los archivos subidos (logos, PDFs, fotos) y la configuración.
Borra solo respaldos con más de `RESPALDO_DIAS` días (14 por defecto).

**Diario a las 2:00 a. m.:** `sudo crontab -e` y agregue:
```
0 2 * * * cd /opt/kit-facturacion && bash respaldar.sh >> /var/log/respaldo-facturacion.log 2>&1
```

**Copie los respaldos fuera del VPS** (otra nube, Google Drive, disco).
Un respaldo que vive solo en el mismo VPS se pierde con el VPS.
El respaldo trae las claves (`config.tar.gz`): guárdelo en un lugar privado.

### Restaurar
```bash
sudo bash restaurar.sh /opt/respaldos-facturacion/respaldo_2026-12-21_0200
```
Pide escribir `SI`. Antes de reemplazar, hace un respaldo de lo actual.

**En un VPS nuevo:** copie el kit y la carpeta del respaldo, luego:
```bash
cd /opt/kit-facturacion
sudo tar xzf /ruta/respaldo_FECHA/config.tar.gz   # recupera .env y claves
sudo bash instalar.sh                              # usa ese .env, no crea claves nuevas
sudo bash restaurar.sh /ruta/respaldo_FECHA
```
Pruebe una restauración al menos una vez antes de entregar.

---

## Checklist para entregar a una empresa nueva

**Antes**
- [ ] Llenar `empresa.json` (copia de `empresa.example.json`) con la empresa: RTN, sucursales, métodos de pago.
- [ ] Explicar y firmar que **no es factura fiscal** sin CAI/CAEE (aviso a).
- [ ] La empresa contrata **a su nombre** el VPS y el dominio (aviso b).
- [ ] Si viene de Hondukash u otro sistema: **exportar sus datos** (aviso c).
- [ ] Excel con productos (código, nombre, categoría, precio, ¿lleva ISV?).

**Instalación**
- [ ] DNS listos → `sudo bash instalar.sh` → las 2 direcciones abren con candado.
- [ ] Claves por defecto cambiadas; `.env` con permisos 600.
- [ ] `CONFIGURAR.md` completo (su revisión final, toda marcada).
- [ ] Productos y clientes importados; cliente "Consumidor final" creado.
- [ ] Usuarios creados para cada persona que vende o factura (nada de usuario compartido).

**Pruebas**
- [ ] Una factura en Invoice Ninja y un ticket en OSPOS de prueba, revisados con la empresa.
- [ ] Caso con RTN, caso exonerado, caso con descuento, caso pagado en cuotas.
- [ ] Ticket de 80 mm impreso en la impresora real.
- [ ] Anular/borrar las pruebas y poner el correlativo en el número inicial.

**Cierre**
- [ ] Respaldo diario programado y **una restauración probada**.
- [ ] Copia de respaldos fuera del VPS configurada.
- [ ] Entregar a la empresa (en sobre o gestor de claves, no por chat): acceso al VPS, `.env`, dónde están los respaldos.
- [ ] Capacitación corta (vender, facturar, cerrar caja, buscar un cliente).
- [ ] Acordar quién actualiza el sistema y cada cuánto.

---

## Qué no hace este kit

- No emite facturas fiscales ni se conecta con la SAR.
- Invoice Ninja no muestra una línea aparte de "Importe exonerado" (ver CONFIGURAR.md 1.6).
- OSPOS usa un solo correlativo para todas las sucursales (ver CONFIGURAR.md 2.6).
- PixelPay no viene integrado: el pago se registra a mano con su referencia.

## Fuentes revisadas (diciembre 2026)

- Invoice Ninja Docker oficial: [invoiceninja/dockerfiles, rama debian](https://github.com/invoiceninja/dockerfiles/tree/debian)
- Licencia Invoice Ninja: [LICENSE (v5-stable)](https://github.com/invoiceninja/invoiceninja/blob/v5-stable/LICENSE)
- OSPOS: [opensourcepos/opensourcepos](https://github.com/opensourcepos/opensourcepos) (`docker-compose.yml`, `docker/docker-mysql.yml`, `docs/INSTALL.md`, `LICENSE`)
- Docker en Ubuntu: [docs.docker.com/engine/install/ubuntu](https://docs.docker.com/engine/install/ubuntu/)
