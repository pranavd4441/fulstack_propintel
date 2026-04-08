import { ApiError, dispatch } from "./apiService";

const DEFAULT_API_BASE_PATH = "/api/v1";
const dropdownCache = new Map();
const dropdownRequestCache = new Map();

function normalizeBaseUrl(value) {
  const fallback = DEFAULT_API_BASE_PATH;

  if (!value || typeof value !== "string") {
    return fallback;
  }

  const trimmed = value.trim().replace(/\/+$/, "");

  if (!trimmed) {
    return fallback;
  }

  if (trimmed.startsWith("/")) {
    if (trimmed.endsWith("/api/v1/process")) {
      return trimmed.slice(0, -"/process".length);
    }

    if (trimmed.endsWith("/api/v1")) {
      return trimmed;
    }

    return `${trimmed}/api/v1`;
  }

  if (trimmed.endsWith("/api/v1/process")) {
    return trimmed.slice(0, -"/process".length);
  }

  if (trimmed.endsWith("/api/v1")) {
    return trimmed;
  }

  return `${trimmed}/api/v1`;
}

const API_BASE_URL = import.meta.env.DEV
  ? DEFAULT_API_BASE_PATH
  : normalizeBaseUrl(import.meta.env.VITE_API_URL);
const PROCESS_ENDPOINT = `${API_BASE_URL}/process/`;

function normalizeOption(option, index) {
  if (option == null) {
    return null;
  }

  if (typeof option === "string" || typeof option === "number") {
    const value = String(option);
    return { value, text: value };
  }

  const value =
    option.value ??
    option.id ??
    option.code ??
    option.key ??
    option.pk ??
    option.name ??
    "";

  const text =
    option.text ??
    option.label ??
    option.name ??
    option.title ??
    String(value || `Option ${index + 1}`);

  if (value === "") {
    return null;
  }

  return {
    ...option,
    value: String(value),
    text: String(text),
  };
}

function normalizeOptions(payload, preferredKey) {
  const source = Array.isArray(payload)
    ? payload
    : Array.isArray(payload?.[preferredKey])
      ? payload[preferredKey]
      : [];

  return source
    .map((item, index) => normalizeOption(item, index))
    .filter(Boolean);
}

function normalizeCaptchaImage(image) {
  if (!image || typeof image !== "string") {
    return "";
  }

  return image.replace(/^data:image\/[a-zA-Z+.-]+;base64,/, "");
}

function buildAssetUrl(path) {
  if (!path || typeof path !== "string") {
    return "";
  }

  if (/^https?:\/\//i.test(path)) {
    return path;
  }

  if (API_BASE_URL.startsWith("/")) {
    return path.startsWith("/") ? path : `/${path}`;
  }

  const origin = API_BASE_URL.replace(/\/api\/v1$/, "");
  const normalizedPath = path.startsWith("/") ? path : `/${path}`;
  return `${origin}${normalizedPath}`;
}

function getDropdownCacheKey(action, params = {}) {
  return `${action}:${JSON.stringify(params)}`;
}

async function getCachedDropdownOptions(action, params, responseKey) {
  const cacheKey = getDropdownCacheKey(action, params);

  if (dropdownCache.has(cacheKey)) {
    console.log("[api] cache-hit", {
      action,
      params,
    });
    return dropdownCache.get(cacheKey);
  }

  if (dropdownRequestCache.has(cacheKey)) {
    console.log("[api] request-reused", {
      action,
      params,
    });
    return dropdownRequestCache.get(cacheKey);
  }

  const requestPromise = call("scraper", action, params)
    .then((response) => {
      const data = response?.data ?? response ?? {};
      const options = normalizeOptions(data, responseKey);
      dropdownCache.set(cacheKey, options);
      dropdownRequestCache.delete(cacheKey);
      return options;
    })
    .catch((error) => {
      dropdownRequestCache.delete(cacheKey);
      throw error;
    });

  dropdownRequestCache.set(cacheKey, requestPromise);
  return requestPromise;
}

async function call(module, action, params = {}) {
  const requestPayload = {
    module,
    action,
    params,
  };

  try {
    console.log("[api] request", {
      method: "POST",
      url: PROCESS_ENDPOINT,
      payload: requestPayload,
    });

    const responsePayload = await dispatch(module, action, params);

    console.log("[api] response", {
      method: "POST",
      url: PROCESS_ENDPOINT,
      ok: true,
      body: responsePayload,
    });

    return responsePayload;
  } catch (error) {
    console.error("[api] error", {
      method: "POST",
      url: PROCESS_ENDPOINT,
      payload: requestPayload,
      status: error instanceof ApiError ? error.status : undefined,
      error,
    });

    if (error instanceof ApiError) {
      throw new Error(error.message || "Backend returned an error.");
    }

    const networkError = new Error(
      `Unable to reach backend at ${PROCESS_ENDPOINT}. Confirm Django is running on http://localhost:8000 and CORS is enabled.`
    );
    networkError.cause = error;
    throw networkError;
  }
}

export async function startSession(params) {
  const response = await call("scraper", "start_712_session", params);
  const data = response?.data ?? response ?? {};

  return {
    session_id: data.session_id || data.sessionId || "",
    captcha_image_b64: normalizeCaptchaImage(
      data.captcha_image_b64 || data.captcha || data.captcha_image || ""
    ),
  };
}

export async function submitCaptcha(sessionId, captchaAnswer) {
  const response = await call("scraper", "submit_712_captcha", {
    session_id: sessionId,
    captcha_answer: captchaAnswer,
  });

  const data = response?.data ?? response ?? {};

  return {
    status: data.status || response?.status || "success",
    captcha_wrong: Boolean(data.captcha_wrong || data.status === "captcha_wrong"),
    session_id: data.session_id || data.sessionId || "",
    captcha_image_b64: normalizeCaptchaImage(
      data.captcha_image_b64 || data.captcha || data.captcha_image || ""
    ),
    raw_extract: data.raw_extract ?? null,
    images: Array.isArray(data.images) ? data.images : [],
    pdf: data.pdf ?? null,
    pdf_path: data.pdf_path ? buildAssetUrl(data.pdf_path) : "",
  };
}

export async function getDistricts() {
  return getCachedDropdownOptions("get_districts", {}, "districts");
}

export async function getTalukas(districtId) {
  return getCachedDropdownOptions(
    "get_talukas",
    {
      district: districtId,
      district_id: districtId,
    },
    "talukas"
  );
}

export async function getVillages(districtId, talukaId) {
  return getCachedDropdownOptions(
    "get_villages",
    {
      district: districtId,
      taluka: talukaId,
      district_id: districtId,
      taluka_id: talukaId,
    },
    "villages"
  );
}

export function downloadPDF(pdfBase64, filename = "7_12_extract.pdf") {
  const binaryString = atob(pdfBase64);
  const bytes = new Uint8Array(binaryString.length);

  for (let index = 0; index < binaryString.length; index += 1) {
    bytes[index] = binaryString.charCodeAt(index);
  }

  const blob = new Blob([bytes], { type: "application/pdf" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  URL.revokeObjectURL(url);
}

export function downloadImage(
  imageBase64,
  filename = "7_12_image.png",
  mimeType = "image/png"
) {
  const binaryString = atob(imageBase64);
  const bytes = new Uint8Array(binaryString.length);

  for (let index = 0; index < binaryString.length; index += 1) {
    bytes[index] = binaryString.charCodeAt(index);
  }

  const blob = new Blob([bytes], { type: mimeType });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  URL.revokeObjectURL(url);
}
