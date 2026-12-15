const $ = (id) => document.getElementById(id);

const FIELDS = ["invoice_number", "date", "supplier", "total"];
const ALLOWED = /\.(jpe?g|png|webp|bmp|tiff?|json)$/i;

let queue = [];    // ملفات لم تُعالج: { file, error }
let records = [];  // سجلات للمراجعة
let busy = false;

function el(tag, props = {}, ...children) {
  const node = Object.assign(document.createElement(tag), props);
  node.append(...children);
  return node;
}

function showStatus(messages = [], type = "") {
  setText($("status"), ...messages);
  $("status").className = type;
}

function setBusy(value) {
  busy = value;
  $("file-input").disabled = value;
  $("extract-btn").disabled = value || !queue.length;
  $("export-btn").disabled = value;
  document.querySelectorAll("#file-list button, #records input, #records button")
    .forEach((node) => (node.disabled = value));
}

// ---------- ١. الرفع ----------
function addFiles(files) {
  if (busy) return;
  if (!$("result").hidden) reset();

  const rejected = [];
  for (const file of files) {
    if (!ALLOWED.test(file.name)) rejected.push(["badType", { name: file.name }]);
    else if (file.size > CONFIG.MAX_FILE_MB * 1024 * 1024) rejected.push(["tooBig", { name: file.name }]);
    else queue.push({ file, error: "" });
  }
  showStatus(rejected, rejected.length ? "failure" : "");
  renderQueue();
}

function renderQueue() {
  $("file-list").replaceChildren(...queue.map((item) => {
    const remove = el("button", { type: "button", className: "link" });
    setText(remove, "remove");
    remove.onclick = () => {
      queue = queue.filter((other) => other !== item);
      renderQueue();
    };
    const info = el("span", {}, el("bdi", { textContent: item.file.name }));
    if (item.error) {
      const message = el("small", { className: "failure" });
      setText(message, item.error);
      info.append(message);
    }
    return el("li", {}, info, remove);
  }));
  $("extract-btn").disabled = busy || !queue.length;
}

async function extractAll() {
  setBusy(true);
  const pending = [...queue];

  for (const [index, item] of pending.entries()) {
    showStatus([["reading", { n: index + 1, all: pending.length }]]);
    $("progress").max = pending.length;
    $("progress").value = index;
    $("progress").hidden = false;
    try {
      const result = await extractFile(item.file);
      const preview = /\.(jpe?g|png|webp|bmp)$/i.test(item.file.name)
        ? URL.createObjectURL(item.file) : "";
      result.forEach((record) => addRecord(record, preview, item.file.name));
      queue = queue.filter((other) => other !== item);
    } catch (error) {
      item.error = [error.message, error.params];
    }
    renderQueue();
  }

  setBusy(false);
  $("progress").hidden = true;
  showStatus(
    queue.length ? ["someFailed"] : [],
    queue.length ? "failure" : ""
  );
}

// ---------- ٢. المراجعة ----------
function addRecord(data, preview, fileName) {
  const record = { file: data.file || fileName, inputs: {}, preview };
  const box = el("div", { className: "fields" });

  record.confirm = el("input", { type: "checkbox" });
  record.error = el("small", { className: "failure" });

  FIELDS.forEach((name) => {
    const input = el("input", { type: "text", dir: "auto", value: (data.fields || {})[name] ?? "" });
    const mark = () => input.classList.toggle("empty", !input.value.trim());
    input.oninput = () => {
      record.confirm.checked = false; // أي تعديل يتطلب تأكيداً جديداً
      mark();
      updateSummary();
    };
    mark();
    record.inputs[name] = input;
    const caption = el("span");
    setText(caption, name);
    box.append(el("label", {}, caption, input));
  });

  const remove = el("button", { type: "button", className: "link" });
  setText(remove, "remove");
  record.node = el("article", {}, el("div", { className: "title" }, el("bdi", { textContent: record.file }), remove));
  remove.onclick = () => {
    records = records.filter((other) => other !== record);
    record.node.remove();
    $("review").hidden = !records.length;
    updateSummary();
  };

  if (data.demo) {
    const note = el("p", { className: "note" });
    setText(note, "demoValues");
    record.node.append(note);
  }
  if (!data.parsed) {
    const note = el("p", { className: "note" });
    setText(note, "unparsed");
    record.node.append(note);
  }
  if (preview) {
    record.node.append(el("a", { href: preview, target: "_blank" },
      el("img", { src: preview, alt: record.file })));
  }
  const confirmText = el("span");
  setText(confirmText, "confirm");
  record.confirm.onchange = updateSummary;
  record.duplicate = el("p", { className: "note", hidden: true });
  setText(record.duplicate, "duplicate");

  record.node.append(
    record.duplicate,
    box,
    el("label", { className: "confirm" }, record.confirm, confirmText),
    record.error
  );

  records.push(record);
  $("records").append(record.node);
  $("review").hidden = false;
  updateSummary();
}

// عدّاد المراجعة وتنبيه التكرار
function updateSummary() {
  const key = (record) => {
    const number = toLatinDigits(record.inputs.invoice_number.value.trim()).toLowerCase();
    const supplier = record.inputs.supplier.value.trim().toLowerCase();
    return number ? JSON.stringify([number, supplier]) : "";
  };
  const keys = records.map(key);
  records.forEach((record, i) => {
    record.duplicate.hidden = !keys[i] || keys.indexOf(keys[i]) === keys.lastIndexOf(keys[i]);
  });
  const done = records.filter((record) => record.confirm.checked).length;
  setText($("counter"), ["counter", { done, all: records.length }]);
}

// نسخة محلية من البيانات الحالية
function downloadCsv() {
  const cell = (value) => {
    const safe = /^[=+\-@\t\r]/.test(value) ? "'" + value : value; // منع تنفيذ المعادلات
    return '"' + safe.replace(/"/g, '""') + '"';
  };
  const rows = [["file", ...FIELDS], ...records.map((record) =>
    [record.file, ...FIELDS.map((name) => record.inputs[name].value.trim())])];
  const csv = "\ufeff" + rows.map((row) => row.map(cell).join(",")).join("\r\n");
  const url = URL.createObjectURL(new Blob([csv], { type: "text/csv;charset=utf-8" }));
  el("a", { href: url, download: "invoices.csv" }).click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

function toLatinDigits(text) {
  return text.replace(/[٠-٩]/g, (d) => "٠١٢٣٤٥٦٧٨٩".indexOf(d));
}

function isValidDate(text) {
  const match = /^(\d{2})\/(\d{2})\/(\d{4})$/.exec(text);
  if (!match) return false;
  const [, day, month, year] = match.map(Number);
  const date = new Date(year, month - 1, day);
  return date.getDate() === day && date.getMonth() === month - 1;
}

// يرجع البيانات الجاهزة للإرسال، أو null لو فيه خطأ
function collect() {
  let valid = true;
  const output = records.map((record) => {
    const fields = {};
    FIELDS.forEach((name) => (fields[name] = record.inputs[name].value.trim() || null));
    if (fields.date) fields.date = toLatinDigits(fields.date);

    let message = "";
    if (Object.values(fields).every((v) => v === null)) message = "allEmpty";
    else if (fields.date && !isValidDate(fields.date)) message = "badDate";
    else if (!record.confirm.checked) message = "needConfirm";

    setText(record.error, message);
    if (message) valid = false;
    return { file: record.file, fields };
  });
  return valid ? output : null;
}

async function exportAll() {
  const data = collect();
  if (!data) return showStatus(["fixErrors"], "failure");

  setBusy(true);
  showStatus(["saving"]);
  try {
    $("sheet-link").href = await exportRecords(data);
    $("review").hidden = true; // يمنع حفظ نفس البيانات مرتين
    $("result").hidden = false;
    showStatus([["saved", { n: data.length }]], "success");
  } catch (error) {
    showStatus([[error.message, error.params], "checkSheet"], "failure");
  } finally {
    setBusy(false);
  }
}

// ---------- ٣. البداية من جديد ----------
function reset() {
  records.forEach((record) => record.preview && URL.revokeObjectURL(record.preview));
  records = [];
  queue = [];
  $("records").replaceChildren();
  $("review").hidden = true;
  $("result").hidden = true;
  showStatus();
  renderQueue();
}

$("mock-note").hidden = Boolean(CONFIG.API_BASE_URL);
$("file-input").onchange = (e) => {
  addFiles(e.target.files);
  e.target.value = "";
};
$("drop").ondragover = (e) => e.preventDefault();
$("drop").ondrop = (e) => {
  e.preventDefault();
  addFiles(e.dataTransfer.files);
};
$("extract-btn").onclick = extractAll;
$("export-btn").onclick = exportAll;
$("reset-btn").onclick = reset;

// ---------- اللغة والمظهر ----------
function load(key) {
  try { return localStorage.getItem(key); } catch { return null; }
}
function save(key, value) {
  try { localStorage.setItem(key, value); } catch { /* التخزين غير متاح */ }
}

$("csv-btn").onclick = downloadCsv;
$("lang-btn").onclick = () => {
  applyLanguage(lang === "ar" ? "en" : "ar");
  save("lang", lang);
};
$("theme-btn").onclick = () => {
  const dark = document.documentElement.dataset.theme !== "dark";
  document.documentElement.dataset.theme = dark ? "dark" : "light";
  save("theme", dark ? "dark" : "light");
};
document.documentElement.dataset.theme =
  load("theme") || (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
applyLanguage(load("lang") === "en" ? "en" : "ar");
