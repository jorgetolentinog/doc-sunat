Created: 2026-05-09
---

# internal/model: agregar Validate() basado en campos M/C de SUNAT

## Contexto

Con los defaults y validaciones eliminados (tarea 007) y la referencia oficial de campos generada (tarea 007), esta tarea implementa validación correcta en `internal/model` usando como única fuente de verdad los archivos en `docs/sunat-fields/`.

## Prerequisitos

- Tarea 007 completada: no existe `XxxValidate` ni `XxxDefaults` en `internal/sunat`
- Tarea 006 completada: `docs/sunat-fields/*.md` contienen la referencia oficial

## Objetivo

Agregar `func (doc Xxx) Validate() error` a cada struct raíz en `internal/model`. Solo validar campos marcados como **M** (Mandatory) o **C** (Conditional) según `docs/sunat-fields/`.

## Cambios esperados

### internal/model

Cada archivo agrega un método `Validate() error`:

- `invoice.go` — `func (doc Invoice) Validate() error`
- `receipt.go` — `func (doc Receipt) Validate() error`
- `daily_summary.go` — `func (doc DailySummary) Validate() error`
- `voided_documents.go` — `func (doc VoidedDocuments) Validate() error`
- `debit_note.go` — `func (doc DebitNote) Validate() error`
- `invoice_credit_note.go` — `func (doc InvoiceCreditNote) Validate() error`
- `receipt_credit_note.go` — `func (doc ReceiptCreditNote) Validate() error`

`FieldError` y `ValidationError` se definen en `internal/model` (o en paquete compartido si aplica).

### internal/sunat

Los métodos `XxxXML` no llaman validate internamente. El caller es responsable.

### Tests e2e

Agregar `doc.Validate()` antes de `issuer.XxxXML(doc)` con `t.Fatalf` si retorna error. Sirven como documentación del contrato.

### Unit tests

Agregar unit tests para `Validate()` cubriendo:
- Campos M faltantes → error con path correcto
- Doc completo → no error

## Restricciones

- `go test ./...` y `go vet -tags e2e ./...` deben pasar
- No agregar lógica SUNAT (defaults, XML) a `internal/model`
- No asumir campos required — usar solo `docs/sunat-fields/` como referencia
