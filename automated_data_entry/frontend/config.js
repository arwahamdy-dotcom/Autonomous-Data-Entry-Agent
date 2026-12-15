const CONFIG = {
  // Automatically uses the same server when served by FastAPI,
  // or falls back to local FastAPI if index.html is opened directly.
  API_BASE_URL:
    window.location.protocol === "http:" || window.location.protocol === "https:"
      ? window.location.origin
      : "http://127.0.0.1:8000",

  MAX_FILE_MB: 10,
  TIMEOUT_MS: 120000
};
