"use strict";
const fs = require("node:fs");
const path = require("node:path");
const {spawn} = require("node:child_process");
const {randomUUID} = require("node:crypto");
const {setTimeout:wait} = require("node:timers/promises");

module.exports = function createOmni({root,modelStatus,requestModel}) {
  const python = path.join(__dirname,"env/Scripts/python.exe");
  const outputs = path.join(root,"Jan/Data/Omni");
  let active, closing = false;
  function enabled() {
    if (!fs.existsSync(path.join(__dirname,"ready")) || !fs.existsSync(python)) return false;
    try {
      const file = path.join(root,"Plugins/tool-state.json");
      return !fs.existsSync(file) || !JSON.parse(fs.readFileSync(file,"utf8").replace(/^\uFEFF/,"")).disabled.includes("omni");
    } catch { return false; }
  }
  const advanced=()=>enabled() && fs.readFileSync(path.join(__dirname,"ready"),"utf8").trim()==="web";
  async function run(job,web=false) {
    if(web && !advanced()) throw Error("请先安装高级绘图。");
    if (active || closing || !enabled()) throw Error("绘图未启用或已有任务。");
    if (!job || typeof job.prompt !== "string" || !job.prompt.trim() || job.prompt.length>1500 ||
        !["square","wide","tall"].includes(job.size) || (job.image && typeof job.image!=="string"))
      throw Error("请检查绘图参数。");
    if(job.previous){
      if(!/^[a-f0-9-]{36}\.png$/.test(job.previous)) throw Error("参考图无效");
      job.image=fs.readFileSync(path.join(outputs,job.previous),"base64");
    }
    const task = active = {web};
    let resume = false;
    try {
      const {phase} = await modelStatus();
      if(phase==="stopped" && await fetch("http://127.0.0.1:8091/health",{signal:AbortSignal.timeout(1500)}).then(()=>true).catch(()=>false))
        throw Error("请先停止独立运行的 Strata。");
      if (phase==="running") {
        const status=await fetch("http://127.0.0.1:8091/jan/workload",{
          headers:{Origin:"http://tauri.localhost"},signal:AbortSignal.timeout(2500)
        }).then(r=>r.json());
        if(status.running!==0||status.queued!==0||status.attachment_jobs?.length!==0)
          throw Error("绘图会暂停聊天模型，请等当前对话或附件任务完成后再绘图。");
        if (closing || task.cancel) throw Error("已取消。");
        requestModel("stop");
        resume = true;
        for(let i=0;i<120 && (await modelStatus()).phase==="stopping";i++) await wait(300);
      }
      if ((await modelStatus()).phase!=="stopped") throw Error("请等待 Qwen 停稳后重试。");
      if (closing || task.cancel) throw Error("已取消。");
      if(web) return await require("./advanced.cjs")(python,task);
      fs.mkdirSync(outputs,{recursive:true});
      const name = randomUUID()+".png";
      const file = path.join(outputs,name);
      await new Promise((resolve,reject)=>{
        const log = fs.openSync(path.join(__dirname,"draw.log"),"w");
        try {
          const child = task.child = spawn(python,["-X","utf8","draw.py",file],{
            cwd:__dirname,windowsHide:true,stdio:["pipe",log,log],timeout:900000
          });
          child.stdin.on("error",()=>{});
          child.once("error",reject);
          child.once("close",code=>code===0 ? resolve() :
            reject(Error(task.cancel?"已取消。":"绘图失败，请检查 Plugins/Omni/draw.log。")));
          child.stdin.end(JSON.stringify({prompt:job.prompt,size:job.size,image:job.image}));
        } finally {fs.closeSync(log);}
      });
      return {name,image:job.preview?fs.readFileSync(file,"base64"):undefined};
    } finally {
      if (resume && !closing) requestModel("start");
      active = undefined;
    }
  }
  function cancel() {
    if(active) { active.cancel=true; active.child?.kill(); }
  }
  return {run,enabled,advanced,cancel,web:()=>active?.web?(active.ready?"ready":"loading"):"",
    image:name=>fs.readFileSync(path.join(outputs,name),"base64"),busy:()=>!!active,close(){closing=true;cancel();}};
};
