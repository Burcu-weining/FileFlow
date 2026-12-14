
const fileInput = document.getElementById("fileInput");
const browseButton = document.getElementById("browseButton");
const dropArea = document.getElementById("dropArea");

const selectedFileBox = document.getElementById("selectedFile");
const fileName = document.getElementById("fileName");
const removeButton = document.getElementById("removeButton");

const outputFormat = document.getElementById("outputFormat");
const convertButton = document.getElementById("convertButton");
const statusMessage = document.getElementById("statusMessage");

const resultSection = document.getElementById("resultSection");
const previewContainer = document.getElementById("previewContainer");
const resultPreview = document.getElementById("resultPreview");
const noPreviewMessage = document.getElementById("noPreviewMessage");
const downloadButton = document.getElementById("downloadButton");

const MAX_UPLOAD_SIZE = 10 * 1024 * 1024;
const ALLOWED_EXTENSIONS = [".jpg", ".jpeg", ".png", ".webp", ".pdf", ".heic", ".heif", ".avif"];

let selectedFile = null;
let resultUrl = null;
let converting = false;
let originalUrl = null;



// M32: Stage-based progress messages. These are elapsed-time hints, not a fake percentage.
function startLoadingFeedback(element, initialMessage) {
    element.classList.add("is-loading");
    element.textContent = initialMessage;
    const timers = [
        setTimeout(() => {
            element.textContent = "Still processing… Larger files can take longer.";
        }, 8000),
        setTimeout(() => {
            element.textContent = "Still working… On free hosting, FileFlow may be waking up. Please keep this page open.";
        }, 20000),
    ];
    return () => {
        timers.forEach(clearTimeout);
        element.classList.remove("is-loading");
    };
}
// End M32 helper.

function clearResult() {
    resultSection.hidden = true;
    document.getElementById("comparison").hidden = true;
    document.getElementById("resultStats").textContent = "";
    if (originalUrl) { URL.revokeObjectURL(originalUrl); originalUrl = null; }
    previewContainer.hidden = true;
    noPreviewMessage.hidden = true;
    resultPreview.removeAttribute("src");
    downloadButton.removeAttribute("href");

    if (resultUrl) {
        URL.revokeObjectURL(resultUrl);
        resultUrl = null;
    }
}


function updateFormatOptions() {
    const isPdf = selectedFile &&
        selectedFile.name.toLowerCase().endsWith(".pdf");

    for (const option of outputFormat.options) {
        option.disabled = Boolean(isPdf && !["JPG", "PNG"].includes(option.value));
    }

    if (isPdf && !["JPG", "PNG"].includes(outputFormat.value)) {
        outputFormat.value = "JPG";
    }
}


function selectFile(file) {
    if (converting || !file) return;

    clearResult();
    statusMessage.textContent = "";

    const name = file.name.toLowerCase();
    const valid = ALLOWED_EXTENSIONS.some(
        extension => name.endsWith(extension)
    );

    if (!valid) {
        statusMessage.textContent = "Unsupported file type.";
        return;
    }

    if (file.size > MAX_UPLOAD_SIZE) {
        statusMessage.textContent = "Maximum file size is 10 MB.";
        return;
    }

    selectedFile = file;
    fileName.textContent = `Selected: ${file.name}`;
    selectedFileBox.hidden = false;

    updateFormatOptions();
}


function removeFile() {
    if (converting) return;

    selectedFile = null;
    fileInput.value = "";

    selectedFileBox.hidden = true;
    statusMessage.textContent = "";
    clearResult();

    updateFormatOptions();
}


// Browse files
browseButton.addEventListener("click", () => {
    if (!converting) fileInput.click();
});

fileInput.addEventListener("change", () => {
    selectFile(fileInput.files[0]);
});


// Drag and drop
dropArea.addEventListener("dragover", event => {
    event.preventDefault();
    if (!converting) dropArea.classList.add("drag-over");
});

dropArea.addEventListener("dragleave", () => {
    dropArea.classList.remove("drag-over");
});

dropArea.addEventListener("drop", event => {
    event.preventDefault();
    dropArea.classList.remove("drag-over");

    if (!converting) {
        selectFile(event.dataTransfer.files[0]);
    }
});

removeButton.addEventListener("click", removeFile);

outputFormat.addEventListener("change", () => {
    if (!converting) {
        clearResult();
        statusMessage.textContent = "";
    }
});


// Convert file
convertButton.addEventListener("click", async () => {
    if (converting) return;

    if (!selectedFile) {
        statusMessage.textContent = "Please select a file first.";
        return;
    }

    converting = true;
    clearResult();

    convertButton.disabled = true;
    removeButton.disabled = true;
    outputFormat.disabled = true;
    browseButton.disabled = true;

    convertButton.textContent = "Converting...";
    statusMessage.textContent = "Converting your file...";

    const quality = Number(document.getElementById("quality").value);
    const targetText = document.getElementById("targetKb").value.trim();
    const advanced = quality !== 82 || targetText !== "" ||
        /\.(avif|heic|heif)$/i.test(selectedFile.name) || outputFormat.value === "AVIF";
    if (targetText && !["JPG", "WEBP", "AVIF"].includes(outputFormat.value)) {
        statusMessage.textContent = "Size targets work with JPG, WEBP, or AVIF only.";
        converting = false;
        convertButton.disabled = false;
        removeButton.disabled = false;
        outputFormat.disabled = false;
        browseButton.disabled = false;
        convertButton.textContent = "Convert File";
        return;
    }
    const stopLoading = startLoadingFeedback(statusMessage, "Connecting and uploading…");
    const formData = new FormData();
    formData.append("file", selectedFile);
    formData.append("output_format", outputFormat.value);
    if (advanced) {
        formData.append("quality", String(quality));
        if (targetText) formData.append("target_kb", targetText);
    }

    try {
        const response = await fetch(advanced ? "/convert-advanced" : "/convert", {
            method: "POST",
            body: formData
        });

        if (!response.ok) {
            let message = "Conversion failed.";

            try {
                const error = await response.json();
                message = error.detail || message;
            } catch (_) {
                // Use the default message
            }

            throw new Error(message);
        }

        const blob = await response.blob();
        resultUrl = URL.createObjectURL(blob);

        const isZip = response.headers
            .get("content-type")
            ?.includes("application/zip");

        const format = outputFormat.value.toLowerCase();

        let extension = format === "jpeg" ? "jpg" : format;

        if (isZip) {
            extension = "zip";
        }

        const baseName = selectedFile.name.replace(/\.[^.]+$/, "");
        const downloadName = `${baseName}.${extension}`;

        downloadButton.href = resultUrl;
        downloadButton.download = downloadName;

        const isImage = !isZip &&
            ["jpg", "jpeg", "png", "webp", "avif"].includes(extension);

        if (isImage) {
            resultPreview.src = resultUrl;
            previewContainer.hidden = false;
        } else {
            noPreviewMessage.hidden = false;
        }

        const originalSize = selectedFile.size;
        const convertedSize = blob.size;
        const change = ((convertedSize - originalSize) / originalSize * 100).toFixed(1);
        document.getElementById("resultStats").textContent =
            `Original ${(originalSize/1024).toFixed(1)} KB → Result ${(convertedSize/1024).toFixed(1)} KB (${Number(change)>0?"+":""}${change}%)`;
        if (isImage && /\.(jpg|jpeg|png|webp|avif)$/i.test(selectedFile.name)) {
            originalUrl = URL.createObjectURL(selectedFile);
            document.getElementById("originalPreview").src = originalUrl;
            document.getElementById("comparePreview").src = resultUrl;
            document.getElementById("comparison").hidden = false;
            previewContainer.hidden = true;
        }
        resultSection.hidden = false;
        statusMessage.textContent = "";

    } catch (error) {
        statusMessage.textContent = error.message;
    } finally {
        stopLoading();
        converting = false;

        convertButton.disabled = false;
        removeButton.disabled = false;
        outputFormat.disabled = false;
        browseButton.disabled = false;

        convertButton.textContent = "Convert File";
    }
});


// Extra FileFlow tools: operate against the same hosted FastAPI origin.
const $ff = id => document.getElementById(id);
$ff('quality').addEventListener('input', () => {$ff('qualityValue').textContent = $ff('quality').value;});
for (const tab of document.querySelectorAll('.tool-tab')) {
  tab.addEventListener('click', () => {
    for (const other of document.querySelectorAll('.tool-tab')) other.classList.toggle('active', other===tab);
    for (const panel of document.querySelectorAll('.tool-panel')) panel.hidden = panel.id !== tab.dataset.panel;
    clearResult(); statusMessage.textContent = '';
  });
}
$ff('smartGoal').addEventListener('change', async () => {
  if (!$ff('smartGoal').value) { $ff('smartReason').textContent = ''; return; }
  const ext = selectedFile ? '.' + selectedFile.name.split('.').pop().toLowerCase() : '.jpg';
  const res = await fetch(`/recommend?goal=${encodeURIComponent($ff('smartGoal').value)}&extension=${encodeURIComponent(ext)}`);
  if (res.ok) {
    const data = await res.json();
    outputFormat.value = data.format;
    updateFormatOptions();
    $ff('smartReason').textContent = `${data.format}: ${data.reason}`;
    clearResult();
  }
});
$ff('pdfOperation').addEventListener('change', () => {
  const op=$ff('pdfOperation').value;
  $ff('pageSelection').hidden = op !== 'extract';
  $ff('rotationSelection').hidden = op !== 'rotate';
  $ff('pdfFiles').multiple = op === 'merge';
});
$ff('pdfOperation').dispatchEvent(new Event('change'));
async function advancedUpload(endpoint, files, extras, button) {
  if (!files.length) { statusMessage.textContent = 'Select files first.'; return; }
  if (files.length > 5 || files.some(f => f.size > 10*1024*1024) ||
      files.reduce((sum,f)=>sum+f.size,0)>20*1024*1024) {
    statusMessage.textContent = 'Maximum 5 files, 10 MB each, 20 MB combined.';return;
  }
  clearResult(); button.disabled=true; statusMessage.textContent='Processing… The free server may be waking up.';
  const stopLoading = startLoadingFeedback(statusMessage, "Connecting and uploading files…");
  const data=new FormData();
  files.forEach(f=>data.append('files',f));
  for (const [k,v] of Object.entries(extras)) if (v!=='' && v!==null) data.append(k,String(v));
  try {
    const response=await fetch(endpoint,{method:'POST',body:data});
    if (!response.ok) {
      const detail=await response.json().catch(()=>({detail:`Server error ${response.status}`}));
      throw new Error(detail.detail || 'Conversion failed.');
    }
    const blob=await response.blob();
    resultUrl=URL.createObjectURL(blob);
    const extension=response.headers.get('content-type')?.includes('zip')?'zip':'pdf';
    downloadButton.href=resultUrl;
    downloadButton.download=endpoint==='/convert-batch'?'fileflow_batch.zip':`fileflow_${extras.operation}.${extension}`;
    noPreviewMessage.hidden = false;
    previewContainer.hidden = true;
    resultSection.hidden = false;
    $ff('resultStats').textContent=`Result ${(blob.size/1024).toFixed(1)} KB`;
    statusMessage.textContent='';
  } catch(err) {statusMessage.textContent=err.message;} finally {stopLoading(); button.disabled=false;}
}
$ff('batchConvert').addEventListener('click',()=>advancedUpload(
  '/convert-batch',Array.from($ff('batchFiles').files),{output_format:$ff('batchFormat').value,quality:$ff('quality').value,target_kb:$ff('targetKb').value},$ff('batchConvert')));
$ff('pdfRun').addEventListener('click',()=>advancedUpload(
  '/pdf-tools',Array.from($ff('pdfFiles').files),{operation:$ff('pdfOperation').value,pages:$ff('pdfPages').value,rotation:$ff('pdfRotation').value},$ff('pdfRun')));
