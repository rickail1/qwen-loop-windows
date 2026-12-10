"use strict";

const {execFile} = require("node:child_process");
const fs = require("node:fs");
const net = require("node:net");
const path = require("node:path");

const jan = path.resolve(__dirname, "..");
const root = path.resolve(jan, "..");
const python = path.join(root,"strata/control-0.2.29/python/python.exe");
const log = path.join(__dirname,"session.log");
const healthUrl = "http://127.0.0.1:8091/health";
const windowsOptions = {windowsHide:true};
const profile = "jan-qwen-loop";
let owner;
let operation;
let phase = "stopped";
let failure = "";
let closing = false;

function report(message) {
  fs.appendFileSync(log,`[${new Date().toISOString()}] ${message.stack || message}\n`);
}

function run(file,args,timeout) {
  return new Promise((resolve,reject)=>{
    execFile(file,args,{...windowsOptions,timeout},(error,stdout,stderr)=>{
      if (error) {
        error.stdout = stdout;
        error.stderr = stderr;
        reject(error);
      }
      else resolve(stdout);
    });
  });
}

async function runtime(action, flags, timeout) {
  const launcher = path.join(root,"models","Start-Strata-Loop.cmd");
  const output = await run(process.env.ComSpec,["/d","/c","call",launcher,"runtime",action,"--profile",profile,...flags,"--output","json"],timeout)
    .catch(error=>{
      report(error.stdout || error.stderr || error.message);
      throw error;
    });
  return JSON.parse(output);
}

async function startStrata() {
  await new Promise((resolve,reject)=>{
    const check = net.createServer();
    check.once("error",reject);
    check.listen(8091,"127.0.0.1",()=>check.close(resolve));
  });
  const result = await runtime("start",["--die-with-pid",String(process.pid),"--shutdown-timeout","5","--wait","180"],195_000);
  if (!result.owner_id || !result.instance_id) {
    throw new Error("Strata did not return an owned instance.");
  }
  owner = result;
  const response = await fetch(healthUrl,{signal:AbortSignal.timeout(3000)});
  const health = await response.json();
  if (!response.ok || health.service !== "strata" || !health.loaded) {
    throw new Error("The managed Strata instance is not ready.");
  }
  report(`Strata ready (context ${health.max_context}).`);
}

async function stopStrata() {
  if (!owner) return;
  await runtime("stop",["--if-owner-id",owner.owner_id,"--if-instance-id",owner.instance_id,"--wait","20"],25_000);
  owner = undefined;
  report("Managed Strata instance stopped.");
}

async function releaseTool(adapter) {
  if (adapter === "strata.stop") {
    if (!owner || operation) throw new Error("Qwen 当前不能执行停止操作。");
    requestModel("stop");
    return "正在停止 Qwen。";
  }
  if (adapter !== "vision.release" || !owner || operation) throw new Error("当前无法手动释放这项工具。");
  const response = await fetch(new URL("/vision/unload",healthUrl),{
    method:"POST",headers:{"Content-Type":"application/json"},body:"{}",signal:AbortSignal.timeout(12_000),
  });
  if (response.status === 409) throw new Error("Qwen 正在处理请求，请等这轮结束后再释放。");
  if (!response.ok) throw new Error("视觉编码器未能释放。");
  return "视觉编码器已释放，下一次发图时会按需加载。";
}

function showJan(pid) {
  if (!Number.isSafeInteger(pid) || pid <= 0) return;
  void run(python,[path.join(__dirname,"show-jan.py"),String(pid),path.join(jan,"App/Jan-Desktop.exe")],5_000)
    .catch(error=>report(error.message));
}

async function modelStatus() {
  if (operation || !owner) return {phase,failure};
  const current = owner;
  const health = await fetch(healthUrl,{signal:AbortSignal.timeout(1000)})
    .then(response=>response.ok ? response.json() : null).catch(()=>null);
  if (operation || owner !== current) return {phase,failure};
  return {
    phase:health?.service === "strata" && health.loaded ? "running" : "unavailable",
    failure,
    visionLoaded:typeof health?.vision_loaded === "boolean" ? health.vision_loaded : null,
  };
}

function requestModel(action) {
  if (closing || operation || (action === "start" ? owner : !owner)) return;
  const start = action === "start";
  phase = start ? "starting" : "stopping";
  failure = "";
  operation = (start ? startStrata() : stopStrata())
    .then(()=>{ phase = start ? "running" : "stopped"; })
    .catch(error=>{
      report(error);
      phase = owner ? "unavailable" : "stopped";
      failure = error.code === "EADDRINUSE"
        ? "8091 端口已被占用，请先关闭单独启动的 Strata。"
        : start ? "Qwen 启动失败，可以重试。详情见 Jan/PdfBridge/session.log。"
          : "Qwen 停止失败，可以重试。详情见 Jan/PdfBridge/session.log。";
    })
    .finally(()=>{ operation = undefined; });
}

async function closeSession() {
  closing = true;
  if (phase === "stopping") await operation;
  // When startup is still pending, exiting this bridge releases Strata's
  // native --die-with-pid owner, including before the API is ready.
  await stopStrata();
}

module.exports = {modelStatus,requestModel,closeSession,showJan,report,releaseTool};
