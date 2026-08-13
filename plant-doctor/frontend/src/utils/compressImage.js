// Plain-JS canvas based image compression.
// Resizes the longest edge to ~1024px and re-encodes as JPEG,
// stepping quality down until the file is under the target size
// (or we hit a minimum acceptable quality).

const MAX_EDGE = 1024;
const TARGET_BYTES = 700 * 1024; // ~700KB, within the 500-800KB target range
const MIN_QUALITY = 0.4;

function loadImage(file) {
  return new Promise((resolve, reject) => {
    const img = new Image();
    img.onload = () => resolve(img);
    img.onerror = reject;
    img.src = URL.createObjectURL(file);
  });
}

function canvasToBlob(canvas, quality) {
  return new Promise((resolve) => {
    canvas.toBlob((blob) => resolve(blob), "image/jpeg", quality);
  });
}

export async function compressImage(file) {
  const img = await loadImage(file);

  let { width, height } = img;
  const longestEdge = Math.max(width, height);
  if (longestEdge > MAX_EDGE) {
    const scale = MAX_EDGE / longestEdge;
    width = Math.round(width * scale);
    height = Math.round(height * scale);
  }

  const canvas = document.createElement("canvas");
  canvas.width = width;
  canvas.height = height;
  const ctx = canvas.getContext("2d");
  ctx.drawImage(img, 0, 0, width, height);

  let quality = 0.7;
  let blob = await canvasToBlob(canvas, quality);

  while (blob && blob.size > TARGET_BYTES && quality > MIN_QUALITY) {
    quality -= 0.1;
    blob = await canvasToBlob(canvas, quality);
  }

  URL.revokeObjectURL(img.src);

  return blob;
}
