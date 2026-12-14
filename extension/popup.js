"use strict";

const API_URL = "https://fileflow-k3e6.onrender.com/convert";
const MAX_SIZE = 10 * 1024 * 1024;
const EXTENSIONS = [".jpg", ".jpeg", ".png", ".webp", ".pdf", ".heic", ".heif", ".avif"];

const $ = (id) => document.getElementById(id);
const dropZone = $("dropZone");
const browseBtn = $("browseBtn");
const fileInput = $("fileInput");
const selectedRow = $("selectedRow");
const selectedName = $("selectedName");
const removeBtn = $("removeBtn");
const formatSelect = $("formatSelect");
const convertBtn = $("convertBtn");
const status = $("status");
const resultSection = $("result");
const preview = $("preview");
const noPreview = $("noPreview");
const downloadBtn = $("downloadBtn");

let selectedFile = null;
let blobUrl = null;
let resultFilename = "";
let busy = false;


// M32: Elapsed-time hints; the backend does not provide live percentage progress.
function startLoadingFeedback(element, initialMessage) {
  element.classList.add("is-loading");
  element.textContent = initialMessage;
  const timers = [
    setTimeout(() => { element.textContent = "Still working… Larger files take longer."; }, 8000),
    setTimeout(() => { element.textContent = "Server may be waking up. Keep this popup open until the download is ready."; }, 20000),
  ];
  return () => {
    timers.forEach(clearTimeout);
    element.classList.remove("is-loading");
  };
}
// End M32 helper.

function clearResult() {
  resultSection.hidden = true;
  preview.hidden = true;
  noPreview.hidden = true;
  preview.removeAttribute("src");
  if (blobUrl) URL.revokeObjectURL(blobUrl);
  blobUrl = null;
  resultFilename = "";
}

function updateFormats() {
  const pdf = selectedFile?.name.toLowerCase().endsWith(".pdf") ?? false;
  for (const option of formatSelect.options) {
    option.disabled = pdf && !["JPG", "PNG"].includes(option.value);
  }
  if (pdf && !["JPG", "PNG"].includes(formatSelect.value)) formatSelect.value = "JPG";
}

function chooseFile(file) {
  if (busy || !file) return;
  selectedFile = null;
  selectedRow.hidden = true;
  clearResult();
  status.textContent = "";

  const name = file.name.toLowerCase();
  if (!EXTENSIONS.some((ext) => name.endsWith(ext))) {
    status.textContent = "Unsupported file type. Choose JPG, PNG, WEBP, or PDF.";
    return;
  }
  if (file.size > MAX_SIZE) {
    status.textContent = "Maximum upload size is 10 MB.";
    return;
  }
  if (file.size === 0) {
    status.textContent = "The selected file is empty.";
    return;
  }
  selectedFile = file;
  selectedName.textContent = file.name;
  selectedRow.hidden = false;
  updateFormats();
}

function removeFile() {
  if (busy) return;
  selectedFile = null;
  fileInput.value = "";
  selectedRow.hidden = true;
  clearResult();
  status.textContent = "";
  updateFormats();
}

function setBusy(value) {
  busy = value;
  convertBtn.disabled = value;
  browseBtn.disabled = value;
  removeBtn.disabled = value;
  fileInput.disabled = value;
  formatSelect.disabled = value;
  convertBtn.textContent = value ? "Converting…" : "Convert file";
}

browseBtn.addEventListener("click", () => fileInput.click());
fileInput.addEventListener("change", () => chooseFile(fileInput.files?.[0]));
removeBtn.addEventListener("click", removeFile);
formatSelect.addEventListener("change", () => {
  if (!busy) { clearResult(); status.textContent = ""; }
});

dropZone.addEventListener("dragover", (event) => {
  event.preventDefault();
  if (!busy) dropZone.classList.add("drag-over");
});
dropZone.addEventListener("dragleave", () => dropZone.classList.remove("drag-over"));
dropZone.addEventListener("drop", (event) => {
  event.preventDefault();
  dropZone.classList.remove("drag-over");
  if (!busy) chooseFile(event.dataTransfer.files?.[0]);
});

convertBtn.addEventListener("click", async () => {
  if (busy) return;
  if (!selectedFile) {
    status.textContent = "Select a file first.";
    return;
  }

  clearResult();
  setBusy(true);
  const stopLoading = startLoadingFeedback(status, "Connecting and uploading…");

  try {
    const data = new FormData();
    data.append("file", selectedFile);
    data.append("output_format", formatSelect.value);
    const advanced = Number($("quality").value) !== 82 || formatSelect.value === "AVIF" ||
      /\.(avif|heic|heif)$/i.test(selectedFile.name);
    if (advanced) data.append("quality", $("quality").value);
    const response = await fetch(advanced ? API_URL.replace("/convert", "/convert-advanced") : API_URL, { method: "POST", body: data });

    if (!response.ok) {
      let detail = `Conversion failed (HTTP ${response.status}).`;
      try {
        const body = await response.json();
        if (typeof body.detail === "string") detail = body.detail;
      } catch (_) { /* Retain the status message. */ }
      if (response.status === 429) detail = "Too many conversions. Try again in a minute.";
      if (response.status === 503) detail = "FileFlow is busy or temporarily unavailable. Try again shortly.";
      if (response.status === 504) detail = "Conversion took too long. Try a smaller file.";
      throw new Error(detail);
    }

    const converted = await response.blob();
    if (!converted.size) throw new Error("The server returned an empty file.");
    blobUrl = URL.createObjectURL(converted);

    const contentType = (response.headers.get("content-type") || "").toLowerCase();
    const zipped = contentType.includes("zip");
    const extension = zipped ? "zip" : formatSelect.value.toLowerCase();
    const stem = selectedFile.name.replace(/\.[^.]+$/, "");
    resultFilename = `${stem}.${extension}`;

    const image = !zipped && ["jpg", "png", "webp", "avif"].includes(extension);
    if (image) {
      preview.src = blobUrl;
      preview.hidden = false;
    } else {
      noPreview.hidden = false;
    }
    resultSection.hidden = false;
    status.textContent = "";
  } catch (error) {
    status.textContent = error instanceof Error ? error.message : "Conversion failed.";
  } finally {
    stopLoading();
    setBusy(false);
  }
});

downloadBtn.addEventListener("click", () => {
  if (!blobUrl || !resultFilename) return;
  const link = document.createElement("a");
  link.href = blobUrl;
  link.download = resultFilename;
  document.body.appendChild(link);
  link.click();
  link.remove();
});

window.addEventListener("pagehide", clearResult);

$("quality").addEventListener("input", () => {$("qualityNumber").textContent = $("quality").value;});
$("goal").addEventListener("change", async () => {
  if (!$("goal").value) {$("recommendReason").textContent="";return;}
  const extension = selectedFile ? '.' + selectedFile.name.split('.').pop().toLowerCase() : '.jpg';
  try {
    const url = API_URL.replace('/convert','/recommend') + `?goal=${encodeURIComponent($("goal").value)}&extension=${encodeURIComponent(extension)}`;
    const response=await fetch(url);
    if (!response.ok) throw new Error('Recommendation unavailable');
    const data=await response.json();
    formatSelect.value=data.format; updateFormats();
    $("recommendReason").textContent=data.reason;
  } catch (_) {$("recommendReason").textContent='Could not load recommendation.';}
});
