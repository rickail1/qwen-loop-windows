"use strict";
const fs = require("node:fs");
const path = require("node:path");
const root = path.resolve(__dirname,"../..");
const plugins = path.join(root,"Plugins");
const statePath = path.join(plugins,"tool-state.json");

function readJson(file) {
  return JSON.parse(fs.readFileSync(file,"utf8").replace(/^\uFEFF/,""));
}

function readState() {
  try {
    const state = readJson(statePath);
    if (state?.schemaVersion !== 1 || !Array.isArray(state.disabled)) throw new Error("本地工具配置格式有误。");
    return new Set(state.disabled.filter(id=>typeof id === "string"));
  } catch (error) {
    if (error.code === "ENOENT") return new Set();
    throw error;
  }
}

function pdfMode() {
  const plan = readJson(path.join(root,"setup/install-options.json"));
  const state = readState();
  return !plan.ocr || state.has("paddleocr") ? "native" : state.has("pp-structure") ? "text" : "layout";
}

module.exports = {pdfMode};
