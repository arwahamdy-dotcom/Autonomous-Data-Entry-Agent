// كل التعامل مع الباك إند هنا. العقد موثق في API_CONTRACT.md

async function request(path, body, headers) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), CONFIG.TIMEOUT_MS);

  try {
    const response = await fetch(CONFIG.API_BASE_URL.replace(/\/$/, "") + path, {
      method: "POST", body, headers, signal: controller.signal
    });
    const result = await response.json().catch((e) => {
      if (e.name === "AbortError") throw e;
      return null;
    });
    if (!response.ok || !result || !result.ok) {
      const error = new Error((result && result.error) || "serverError");
      error.params = { code: response.status };
      throw error;
    }
    return result;
  } catch (e) {
    if (e.name === "AbortError") throw new Error("timeout");
    if (e instanceof TypeError) throw new Error("offline");
    throw e;
  } finally {
    clearTimeout(timer);
  }
}

const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

// ملف واحد في كل طلب، ويرجع قائمة سجلات
async function extractFile(file) {
  if (!CONFIG.API_BASE_URL) {
    await wait(600);
    // للتجربة: أي ملف اسمه يحتوي fail تظهر له قراءة فاشلة
    const failed = file.name.includes("fail");
    return [{
      file: file.name,
      demo: true,
      parsed: !failed,
      fields: failed
        ? { invoice_number: null, date: null, supplier: null, total: null }
        : { invoice_number: "DEMO-000", date: "01/01/2000", supplier: "بيانات وهمية (Demo)", total: "0" }
    }];
  }

  const form = new FormData();
  form.append("file", file);
  const result = await request("/extract", form);
  if (!Array.isArray(result.records) || !result.records.length) {
    throw new Error("noData");
  }
  return result.records;
}

// يرجع رابط الشيت
async function exportRecords(records) {
  if (!CONFIG.API_BASE_URL) {
    await wait(600);
    return "https://docs.google.com/spreadsheets/d/DEMO";
  }

  const result = await request("/export", JSON.stringify({ records }), {
    "Content-Type": "application/json"
  });
  if (!String(result.sheet_url).startsWith("https://docs.google.com/spreadsheets/")) {
    throw new Error("badLink");
  }
  return result.sheet_url;
}
