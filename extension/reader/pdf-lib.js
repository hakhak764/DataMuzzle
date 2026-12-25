// SPDX-License-Identifier: MIT
// A module, because PDF.js is one. The worker, which does the reading, starts with the first PDF and can be stopped at any moment.
import * as lib from "../vendor/pdfjs/pdf.min.mjs";
lib.GlobalWorkerOptions.workerSrc = new URL("../vendor/pdfjs/pdf.worker.min.mjs", import.meta.url).href;
globalThis.DataMuzzle.pdfjs = lib;
