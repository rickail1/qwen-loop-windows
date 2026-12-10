"use strict";
const fs = require("node:fs");
const path = require("node:path");
const root = path.resolve(__dirname,"../..");
const plugins = path.join(root,"Plugins");
const statePath = path.join(plugins,"tool-state.json");

function readJson(file) {
  return JSON.parse(fs.readFileSync(file,"utf8").replace(/^\uFEFF/,""));
}

function catalog() {
  const record = readJson(path.join(plugins,"tool-catalog.json"));
  if (record?.schemaVersion !== 1 || !Array.isArray(record.tools)) throw new Error("本地工具清单格式有误。");
  return record.tools;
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

function effectiveDisabled(tools,state) {
  const result = new Set(state);
  for (const _ of tools) {
    const before = result.size;
    for (const tool of tools) {
      if (tool.requires?.some(id=>result.has(id))) result.add(tool.id);
    }
    if (result.size === before) break;
  }
  return result;
}

function setToolEnabled(id,enabled) {
  const tools = catalog();
  const entry = tools.find(tool=>tool.id===id);
  if (!entry?.toggle || typeof enabled !== "boolean") throw new Error("这个工具没有可用的启用开关。");
  const state = readState();
  const disabled = effectiveDisabled(tools,state);
  if (enabled && entry.requires?.some(other=>disabled.has(other))) throw new Error("请先启用依赖的工具。");
  if (enabled) state.delete(id);
  else state.add(id);
  const temporary = statePath + "." + process.pid + ".tmp";
  fs.writeFileSync(temporary, JSON.stringify({schemaVersion:1,disabled:[...state]},null,2)+"\n");
  fs.renameSync(temporary,statePath);
}

function pdfMode() {
  const plan = readJson(path.join(root,"setup/install-options.json"));
  const state = readState();
  return !plan.ocr || state.has("paddleocr") ? "native" : state.has("pp-structure") ? "text" : "layout";
}

function directories(relative) {
  try { return fs.readdirSync(path.join(root,relative),{withFileTypes:true}).filter(e=>e.isDirectory()).map(e=>e.name); }
  catch { return []; }
}

function packageVersion(relative,name) {
  const prefix = name.toLowerCase()+"-";
  const installed = directories(relative).find(item=>item.toLowerCase().startsWith(prefix)&&item.endsWith(".dist-info"));
  return installed?.slice(prefix.length,-".dist-info".length);
}

function activeTools() {
  const folder = path.join(plugins,"activity");
  const tools = new Set();
  let entries;
  try { entries = fs.readdirSync(folder); }
  catch { return tools; }
  for (const item of entries) {
    if (!/^[0-9a-f]{32}\.json$/.test(item)) continue;
    try {
      const record = readJson(path.join(folder,item));
      if (!Number.isSafeInteger(record.pid) || record.pid <= 0 || !Number.isFinite(record.expires) ||
          record.expires <= Date.now()/1000 || !Array.isArray(record.tools)) continue;
      try { process.kill(record.pid,0); }
      catch (error) { if (error.code !== "EPERM") continue; }
      record.tools.forEach(id=>tools.add(id));
    } catch {}
  }
  return tools;
}

function detectedVersions() {
  const paddle = packageVersion("Plugins/PaddleOCR/runtime/Lib/site-packages","paddleocr");
  const ultralytics = packageVersion("Plugins/YOLOE/runtime/Lib/site-packages","ultralytics");
  const strata = directories("strata");
  const control = strata.find(n=>n==="control-0.2.29");
  const engine = strata.find(n=>n==="engine-0.1.77");
  let dave = "";
  let vision;
  try { dave = fs.readFileSync(path.join(root,"Plugins/DAVE/REVISION"),"utf8").trim().slice(0,8); } catch {}
  try { vision = readJson(path.join(root,"Plugins/QwenWeb/sc117.json")).args.includes("--vision"); } catch {}
  return {
    dave:dave && `CVPR 2024 · 零／三样例 · ${dave}`,
    paddleocr:paddle && `${paddle} · PP-OCRv6 Medium`,structure:paddle && `PaddleOCR ${paddle} · V3`,
    yoloe:ultralytics && `YOLOE-26s · Ultralytics ${ultralytics}`,
    strata:control && `控制层 ${control.slice(8)} · ${engine ? "引擎 "+engine.slice(7) : "引擎版本未识别"}`,
    vision:vision && "Strata · SC117 Vision",
  };
}

function runtimeFor(entry,context) {
  const runtimes = {
    job:()=>context.active.has(entry.id) ? ["busy","处理中"] : ["idle","空闲"],
    strata:()=>[context.model.phase,({running:"运行中",starting:"正在启动",stopping:"正在停止",stopped:"未启动",unavailable:"状态未知"})[context.model.phase]],
    vision:()=>{
      if (context.model.visionLoaded === true) return ["loaded","已加载"];
      if (context.model.phase === "unavailable" || (context.model.phase === "running" && context.model.visionLoaded == null)) return ["unknown","状态未知"];
      return ["unloaded","未加载"];
    },
  };
  return runtimes[entry.runtime]?.() || [];
}

function toolInventory(model = {}) {
  const tools = catalog();
  const disabled = effectiveDisabled(tools,readState());
  const versions = detectedVersions();
  const context = {model,active:activeTools()};
  return tools.map(entry=>{
    const {id,name,kind,description,url,settingsPath} = entry;
    const version = entry.version ?? versions[entry.versionSource];
    const blocked = entry.requires?.find(other=>disabled.has(other));
    const enabled = entry.toggle ? !blocked && !disabled.has(id)
      : entry.configuration ? Boolean(versions[entry.configuration]) : null;
    const [state,runtime] = version ? runtimeFor(entry,context) : [];
    const actions = (entry.actions || []).filter(action=>version && (!action.when || action.when === state))
      .map(({id,label})=>({id,label}));
    if (entry.toggle && version) {
      actions.push({id:"toggle",label:enabled ? "禁用" : "启用",disabled:Boolean(blocked)});
    }
    const directory = entry.directory ? path.resolve(root,entry.directory) : null;
    const inside = directory?.toLowerCase().startsWith((root+path.sep).toLowerCase());
    return {
      id,name,kind,version:version||"未检测到安装",description,
      directory:inside && fs.existsSync(directory) ? directory : null,
      url:typeof url === "string" && url.startsWith("https://") ? url : null,
      settingsPath,enabled,runtime,actions,
      blockedBy:tools.find(tool=>tool.id===blocked)?.name,
    };
  });
}

function actionAdapter(id,action,snapshot) {
  const tool = snapshot.items.find(item=>item.id===id);
  if (!tool?.actions.some(item=>item.id===action && !item.disabled)) {
    throw new Error("这个工具当前不支持该操作。");
  }
  if (action === "toggle") return {adapter:"toggle",enabled:!tool.enabled,name:tool.name};
  const item = catalog().find(entry=>entry.id===id)?.actions?.find(entry=>entry.id===action);
  return {adapter:item?.adapter,name:tool.name};
}

module.exports = {toolInventory,actionAdapter,setToolEnabled,pdfMode};