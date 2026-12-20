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
let startedAt = 0;
const runtimeLog = path.join(root,"strata","runtime",profile+".server.log");
let startOffset = 0;
function startupStatus(){
  let stage="正在启动 Qwen";
  let fd;
  try {
    fd=fs.openSync(runtimeLog,"r");
    const size=fs.fstatSync(fd).size;
    const pos=Math.max(size<startOffset?0:startOffset,size-8192);
    const buf=Buffer.alloc(size-pos);
    fs.readSync(fd,buf,0,buf.length,pos);
    const text=buf.toString();
    if(text.includes("almost ready")) stage="正在初始化本地服务";
    else if(text.includes("expert cache")) stage="正在加载显存缓存";
    else if(text.includes("experts into RAM")) stage="正在将模型载入内存";
    else if(text.includes("reading the model")) stage="正在读取模型权重";
  }catch{}finally{if(fd!==undefined)fs.closeSync(fd)}
  return stage;
}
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

async function closeCloak() {
  const launcher = path.join(root,"Plugins/QwenWeb/browser_session.py");
  if (!fs.existsSync(launcher)) return;
  try { await run(python,[launcher,"--stop"],12_000); }
  catch (error) { report(error.message); }
}

function showJan(pid) {
  if (!Number.isSafeInteger(pid) || pid <= 0) return;
  void run(python,[path.join(__dirname,"show-jan.py"),String(pid),path.join(jan,"App/Jan-Desktop.exe")],5_000)
    .catch(error=>report(error.message));
}

// The chat stream finishes before the local tool runs. Use the existing
// session status poll for the service's independent manga milestones.
async function mangaDetail(){
  try{
    const response=await fetch(new URL("/jan/progress",healthUrl),{
      headers:{Origin:"http://tauri.localhost"},cache:"no-store",signal:AbortSignal.timeout(900)});
    if(response.ok){
      const {manga,mangaStartedAt}=await response.json();
      if(typeof manga==="string")return {manga,mangaStartedAt};
    }
  }catch{}
  return {};
}

async function modelStatus() {
  if (phase==="starting") return {phase,failure,startup:startupStatus(),startedAt};
  if (operation || !owner) return {phase,failure};
  const current = owner;
  const [health,manga]=await Promise.all([
    fetch(healthUrl,{signal:AbortSignal.timeout(1000)})
      .then(response=>response.ok ? response.json() : null).catch(()=>null),
    mangaDetail()
  ]);
  if (operation || owner !== current) return {phase,failure};
  return {
    phase:health?.service === "strata" && health.loaded ? "running" : "unavailable",
    failure,...manga,
    visionLoaded:typeof health?.vision_loaded === "boolean" ? health.vision_loaded : null,
  };
}

function requestModel(action) {
  if (closing || operation || (action === "start" ? owner : !owner)) return;
  const start = action === "start";
  if(start){
    startedAt=Date.now();
    startOffset=fs.statSync(runtimeLog,{throwIfNoEntry:false})?.size||0;
  }
  phase = start ? "starting" : "stopping";
  failure = "";
  operation = (start ? startStrata() : stopStrata().then(closeCloak))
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
  await Promise.allSettled([stopStrata(),closeCloak()]);
}

module.exports = {modelStatus,requestModel,closeSession,showJan,report};
