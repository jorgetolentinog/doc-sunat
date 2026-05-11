# Facturación Electrónica SUNAT — SEE vs PSE vs OSE

## SEE (Sistema de Emisión Electrónica)

Sistema mediante el cual una empresa emite comprobantes electrónicos hacia SUNAT.

### Práctico

Es el mecanismo/base oficial de emisión electrónica.

Puede ser:

* SEE-SOL (portal SUNAT)
* SEE del contribuyente (sistema propio)
* SEE-OSE
* SEE desde un PSE

### Técnico

Flujo típico:

```text
ERP/DB → XML UBL → Firma Digital → SUNAT
```

La empresa:

* genera XML,
* firma con su certificado,
* envía a SUNAT.

---

## PSE (Proveedor de Servicios Electrónicos)

Empresa que brinda servicios de facturación electrónica a terceros.

### Práctico

Un SaaS/API que:

* genera comprobantes,
* firma,
* envía,
* almacena,
* consulta CDR,
  para múltiples empresas.

Ejemplos:

* Nubefact
* Efact
* Bizlinks

### Técnico

Actúa como middleware tributario multiempresa.

Flujo típico:

```text
Cliente → Plataforma PSE → SUNAT
```

Puede usar:

* certificados del cliente,
* o infraestructura propia.

Normalmente ofrece:

* APIs,
* multi-tenant,
* colas,
* retries,
* monitoreo,
* almacenamiento XML/CDR.

---

## OSE (Operador de Servicios Electrónicos)

Entidad autorizada por SUNAT para validar comprobantes antes de su aceptación.

### Práctico

Es un validador tributario autorizado.

No emite comprobantes:

* valida estructura,
* firma,
* reglas SUNAT,
* consistencia tributaria.

### Técnico

Intermediario de validación.

Flujo típico:

```text
Empresa/PSE → OSE → SUNAT
```

Valida:

* XML UBL,
* firma digital,
* catálogos SUNAT,
* cálculos tributarios,
* estructura del comprobante.

Devuelve:

* CDR de aceptación/rechazo.

---

# Resumen rápido

| Componente | Función                                 |
| ---------- | --------------------------------------- |
| SEE        | Sistema de emisión electrónica          |
| PSE        | Plataforma/SaaS que emite para terceros |
| OSE        | Validador autorizado por SUNAT          |

---

# Arquitecturas comunes

## Sistema propio (SEE del contribuyente)

```text
ERP → SUNAT
```

---

## SaaS/PSE

```text
Cliente → PSE → SUNAT
```

---

## Empresa obligada a OSE

```text
ERP/PSE → OSE → SUNAT
```

---

# SaaS / Operador Técnico de Facturación Electrónica

Modelo donde una plataforma administra la infraestructura técnica de emisión electrónica para múltiples empresas.

No es una categoría formal SUNAT como PSE u OSE,
pero técnicamente describe plataformas SaaS que:

* automatizan generación XML UBL,
* firman usando certificados del cliente,
* envían comprobantes a SUNAT,
* administran CDR,
* manejan integración multiempresa.

### Características

* Multi-tenant
* Cada empresa usa:
  * su certificado digital
  * su clave SOL
* La identidad tributaria pertenece al cliente
* La plataforma opera como middleware tributario

### Flujo típico

```text
Empresa → SaaS → SUNAT
```

Internamente:

```text
DB → Mapper → XML UBL → Firma → SUNAT
```

### Técnicamente puede verse como

* PSE-lite
* Middleware tributario
* SEE del contribuyente multiempresa
* Operador técnico de facturación electrónica
