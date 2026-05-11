Created: 2026-05-09
---

# internal/sunat: eliminar validación y defaults

## Contexto

Las funciones `XxxValidate` y `XxxDefaults` en `internal/sunat` mezclan responsabilidades y asumen qué campos son requeridos por SUNAT sin una fuente de verdad oficial. El paso previo a re-implementar validación correcta es eliminar todo esto y dejar el código sin opinión sobre qué es requerido.

## Objetivo

Eliminar `XxxValidate`, `XxxDefaults`, y los unit tests asociados. Actualizar `buildXML` para omitir elementos vacíos en lugar de mandar strings vacíos o defaults.

## Cambios esperados

### internal/sunat

Eliminar las siguientes funciones:

- `invoiceValidate`, `invoiceDefaults`
- `receiptValidate`, `receiptDefaults`
- `dailySummaryValidate`
- `voidedDocumentsValidate`
- `debitNoteValidate`
- `invoiceCreditNoteValidate`, `invoiceCreditNoteDefaults`
- `receiptCreditNoteValidate`, `receiptCreditNoteDefaults`

Cada `XxxXML` pasa de:

```go
doc = xxxDefaults(doc)
if err := xxxValidate(doc); err != nil { ... }
```

A simplemente llamar `xxxBuildXML(doc)`.

### buildXML — omitir elementos vacíos

Cuando un campo string está vacío (`strings.TrimSpace(v) == ""`), el elemento XML correspondiente se omite completamente. No se manda tag vacío, no se manda `"0.00"`.

Esto aplica a `tag()` y `amountTag()` o bien directamente en cada función `xxxBuildXML` según corresponda.

### Unit tests

Eliminar los unit tests que probaban `XxxValidate` y `XxxDefaults`. Esas funciones ya no existen.

Los e2e tests siguen compilando.

## Restricciones

- `go build ./...` debe pasar
- `go vet ./...` debe pasar
- No agregar nueva validación
- No cambiar la firma pública de `XxxXML`
