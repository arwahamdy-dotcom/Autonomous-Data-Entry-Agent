# عقد الـ API (اقتراح من الفرونت إند)

## POST /extract
`multipart/form-data`، حقل واحد اسمه `file` (صورة فاتورة أو ملف JSON). ملف واحد في كل طلب.

```json
{
  "ok": true,
  "records": [
    {
      "file": "inv1.jpg",
      "parsed": true,
      "fields": { "invoice_number": "INV-001", "date": "10/01/2026", "supplier": "...", "total": "1500" }
    }
  ]
}
```

- الصورة ترجع سجلاً واحداً، وملف JSON قد يرجع عدة سجلات.
- الحقل المفقود `null`.
- `parsed: false` تعني أن القراءة فشلت، والمستخدم يدخل البيانات يدوياً.

## POST /export
`application/json`

```json
{ "records": [ { "file": "inv1.jpg", "fields": { "invoice_number": "INV-001", "date": "10/01/2026", "supplier": "...", "total": "1500" } } ] }
```

الرد:

```json
{ "ok": true, "sheet_url": "https://docs.google.com/spreadsheets/d/..." }
```

## الأخطاء
كود HTTP مناسب مع `{ "ok": false, "error": "رسالة تُعرض للمستخدم" }`

## مطلوب تأكيده
- رابط الخادم، وتفعيل CORS
- أقصى حجم للملف (الواجهة تفترض 10MB)
- أقصى وقت للمعالجة (الواجهة تنتظر 120 ثانية)
- القيم قد يكتبها المستخدم يدوياً: تُكتب في الشيت كنص وليس كمعادلات
