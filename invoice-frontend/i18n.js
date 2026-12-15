// كل نصوص الموقع هنا بالعربي والإنجليزي
const TEXT = {
  ar: {
    demoValues: "قيم وهمية للتجربة، لم تُقرأ من صورتك.",
    headline: "من صورة الفاتورة إلى صف في الشيت",
    themeButton: "المظهر",
    sampleDoc: "فاتورة نموذجية",
    sampleSupplier: "شركة النموذج",
    artDate: "التاريخ",
    title: "قارئ الفواتير",
    subtitle: "ارفع الفواتير، راجع البيانات، واستلم Google Sheet.",
    mock: "وضع تجريبي: البيانات وهمية ولا يُرسل أي ملف.",
    langButton: "English",
    step1: "١. رفع الملفات",
    dropTitle: "اسحب الملفات هنا أو اضغط للاختيار",
    dropHint: "صور فواتير أو ملف JSON",
    extract: "استخراج البيانات",
    step2: "٢. مراجعة البيانات",
    reviewHint: "القراءة الآلية قد تخطئ، خصوصاً في الأرقام والأسماء العربية. قارن كل فاتورة ثم أكّدها.",
    counter: "تمت مراجعة {done} من {all}",
    csv: "تحميل نسخة CSV",
    save: "حفظ في Google Sheet",
    step3: "٣. تم الحفظ",
    openSheet: "فتح Google Sheet",
    again: "رفع فواتير جديدة",
    remove: "حذف",
    invoice_number: "رقم الفاتورة",
    date: "التاريخ (يوم/شهر/سنة)",
    supplier: "المورّد",
    total: "الإجمالي",
    confirm: "راجعت هذه الفاتورة",
    unparsed: "تعذّرت القراءة الآلية. أدخل البيانات يدوياً.",
    duplicate: "تنبيه: رقم الفاتورة والمورّد مكرران في فاتورة أخرى.",
    imageAlt: "صورة {name}",
    badType: "{name}: نوع غير مدعوم",
    tooBig: "{name}: الحجم كبير",
    reading: "جارٍ قراءة الملف {n} من {all}...",
    someFailed: "بعض الملفات فشلت. اضغط استخراج لإعادة المحاولة.",
    allEmpty: "كل الحقول فارغة",
    badDate: "التاريخ يجب أن يكون مثل 25/01/2026",
    needConfirm: "أكّد أنك راجعت الفاتورة",
    fixErrors: "راجع الأخطاء الموضحة في الفواتير",
    saving: "جارٍ الحفظ...",
    saved: "عدد السجلات المحفوظة: {n}",
    checkSheet: "راجع الشيت قبل إعادة المحاولة.",
    serverError: "خطأ من الخادم ({code})",
    noData: "الخادم لم يرجع أي بيانات",
    badLink: "الخادم لم يرجع رابط شيت صحيح",
    timeout: "انتهت مهلة الاتصال",
    offline: "تعذّر الاتصال بالخادم"
  },
  en: {
    demoValues: "Fake demo values, not read from your image.",
    headline: "From invoice photo to spreadsheet row",
    themeButton: "Theme",
    sampleDoc: "Sample invoice",
    sampleSupplier: "Sample Company",
    artDate: "Date",
    title: "Invoice Reader",
    subtitle: "Upload invoices, review the data, and get a Google Sheet.",
    mock: "Demo mode: the data is fake and no file is sent.",
    langButton: "العربية",
    step1: "1. Upload files",
    dropTitle: "Drag files here or click to choose",
    dropHint: "Invoice images or a JSON file",
    extract: "Extract data",
    step2: "2. Review the data",
    reviewHint: "Automatic reading can be wrong, especially with numbers and Arabic names. Check each invoice, then confirm it.",
    counter: "Reviewed {done} of {all}",
    csv: "Download CSV copy",
    save: "Save to Google Sheet",
    step3: "3. Saved",
    openSheet: "Open Google Sheet",
    again: "Upload new invoices",
    remove: "Remove",
    invoice_number: "Invoice number",
    date: "Date (DD/MM/YYYY)",
    supplier: "Supplier",
    total: "Total",
    confirm: "I reviewed this invoice",
    unparsed: "Automatic reading failed. Enter the data manually.",
    duplicate: "Warning: another invoice has the same number and supplier.",
    imageAlt: "Image of {name}",
    badType: "{name}: unsupported type",
    tooBig: "{name}: file too large",
    reading: "Reading file {n} of {all}...",
    someFailed: "Some files failed. Press Extract to try again.",
    allEmpty: "All fields are empty",
    badDate: "Date must look like 25/01/2026",
    needConfirm: "Confirm that you reviewed the invoice",
    fixErrors: "Fix the errors shown on the invoices",
    saving: "Saving...",
    saved: "Records saved: {n}",
    checkSheet: "Check the sheet before trying again.",
    serverError: "Server error ({code})",
    noData: "The server returned no data",
    badLink: "The server did not return a valid sheet link",
    timeout: "The request timed out",
    offline: "Could not reach the server"
  }
};

let lang = "ar";

function t(key, params = {}) {
  const text = TEXT[lang][key] ?? key; // رسائل الخادم تظهر كما هي
  return text.replace(/\{(\w+)\}/g, (match, name) => params[name] ?? match);
}

// يحفظ مفتاح النص على العنصر حتى يتغير مع تبديل اللغة دون فقدان البيانات
function setText(node, ...messages) {
  node.dataset.i18n = JSON.stringify(messages.filter(Boolean));
  node.textContent = messages.filter(Boolean)
    .map((m) => (typeof m === "string" ? t(m) : t(...m))).join(" ");
}

function applyLanguage(next) {
  lang = next;
  document.documentElement.lang = lang;
  document.documentElement.dir = lang === "ar" ? "rtl" : "ltr";
  document.title = t("title");
  document.querySelectorAll("[data-i18n]").forEach((node) => {
    const value = node.dataset.i18n;
    setText(node, ...(value.startsWith("[") ? JSON.parse(value) : [value]));
  });
}
