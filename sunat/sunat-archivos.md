# Integración SUNAT

Qué guardar por paso

## Paso 1 — Construcción del XML (GENERATING_XML)

| Qué | Formato | Dónde |
|-----|---------|-------|
| JSON/struct de entrada normalizado | JSON | BD (columna `invoice_data`) |

**Por qué:** si hay un bug en la generación del XML, puedes reproducirlo exactamente sin depender del cliente que mandó el request original.

---

## Paso 2 — Firma digital (SIGNING)

| Qué | Formato | Dónde |
|-----|---------|-------|
| XML firmado (XAdES-BES) | `.xml` | S3 — path: `invoices/YYYY/MM/DD/{id}/signed.xml` |
| Timestamp de firma | ISO 8601 | BD (columna `signed_at`) |

**Por qué:** el XML firmado es el documento legal. Sin él no puedes demostrar qué emitiste.

> **Nunca avanzar al paso de envío sin haber confirmado la escritura en S3.**

---

## Paso 3 — Envío a SUNAT (SENDING)

| Qué | Formato | Dónde |
|-----|---------|-------|
| Timestamp de envío | ISO 8601 | BD (columna `sent_at`) |
| Número de intento | int | BD (columna `attempts`) |
| Ticket SUNAT (si aplica modalidad async) | string | BD (columna `sunat_ticket`) |

**Por qué:** si el proceso muere después de que SUNAT recibió el XML pero antes de que tú recibas el CDR, el timestamp y el ticket te permiten consultar el estado sin reenviar y evitar el error 2335.

---

## Paso 4 — Recepción del CDR (STORING_CDR)

| Qué | Formato | Dónde |
|-----|---------|-------|
| CDR XML completo | `.xml` | S3 — path: `invoices/YYYY/MM/DD/{id}/cdr.xml` |
| Código CDR | string | BD (columna `cdr_code`) |
| Descripción CDR | string | BD (columna `cdr_description`) |
| Timestamp de recepción | ISO 8601 | BD (columna `cdr_received_at`) |

**Por qué:** el CDR es la constancia de que SUNAT recibió y procesó el comprobante. Sin el CDR `code=0` no hay validez tributaria. El XML completo del CDR puede contener observaciones que el código solo no refleja.

> **Guardar el CDR en S3 antes de actualizar el estado a `ACCEPTED` en BD.** Si el proceso muere entre ambas escrituras y el CDR ya está en S3, el siguiente intento puede recuperarlo sin volver a llamar a SUNAT.

---

## Paso 5 — Estado final (ACCEPTED / REJECTED)

| Qué | Formato | Dónde |
|-----|---------|-------|
| Representación impresa (PDF) | `.pdf` | S3 — path: `invoices/YYYY/MM/DD/{id}/representation.pdf` |
| Estado final | enum | BD (columna `state`) |
| Timestamp de resolución | ISO 8601 | BD (columna `resolved_at`) |

**Por qué:** la representación impresa es obligatoria entregarla al cliente y debe estar disponible al menos 1 año desde la emisión.

Para facturas `REJECTED`: guardar igual el CDR con el código de rechazo. Es evidencia de que el intento existió y fue rechazado por SUNAT, no ignorado.

---

## Estructura de paths en S3

```
invoices/
  2025/
    05/
      06/
        F001-00001/
          signed.xml      ← XML firmado (obligatorio, 5+ años)
          cdr.xml         ← CDR de SUNAT (obligatorio, 5+ años)
          representation.pdf ← PDF para el cliente (1 año mínimo)
```

Usar fecha de emisión (no de procesamiento) en el path para que sea consistente con lo que SUNAT tiene registrado.

---

## Qué va en BD vs S3

| BD (DynamoDB / RDS) | S3 |
|---------------------|----|
| Estado actual del job | Archivos binarios y XML |
| Metadatos consultables (RUC, serie, número, fechas) | Contenido inmutable |
| Códigos y descripciones CDR | Representación impresa |
| Keys de S3 (referencias) | — |

**Regla:** si necesitas buscarlo o filtrarlo → BD. Si es el archivo en sí → S3.

---

## Configuración mínima del bucket S3

- **Object Lock en modo COMPLIANCE** — impide borrado o modificación durante el período de retención, incluso por el root account.
- **Versioning habilitado** — requerido para Object Lock. Beneficio adicional: cada sobreescritura crea una nueva versión, por lo que el archivo original nunca se pierde y se puede auditar el historial de cambios.
- **Retención mínima: 6 años** — 5 años de ley + 1 año de margen ante prescripción extendida.
- **Acceso público: bloqueado** — los archivos nunca deben ser públicos.
- **Cifrado: SSE-S3 o SSE-KMS** — los datos en reposo deben estar cifrados.

---

## Verificación de integridad (opcional, decisión técnica propia)

Guardar el SHA-256 del XML firmado en BD no es un requisito de SUNAT. Es una práctica técnica defensiva para detectar corrupción accidental del archivo en S3. Si decides implementarla, la rutina sería comparar el hash calculado del archivo actual contra el hash guardado al momento de la escritura. Lo que sí exige SUNAT es que el archivo esté disponible e íntegro cuando lo requieran — el mecanismo para garantizarlo es tuyo.
