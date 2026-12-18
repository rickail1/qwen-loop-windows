"use strict";
const fs=require("node:fs");
const path=require("node:path");
const {spawn}=require("node:child_process");
const net=require("node:net");
const url="http://127.0.0.1:18188";
module.exports=async function advanced(python,task){
  await new Promise((resolve,reject)=>{
    const check=net.createServer();
    check.once("error",reject);
    check.listen(18188,"127.0.0.1",()=>check.close(resolve));
  });
  if(task.cancel) return;
  const log=fs.openSync(path.join(__dirname,"advanced.log"),"w");
  try {
    const child=task.child=spawn(python,["-X","utf8","main.py","--listen","127.0.0.1","--port","18188",
      "--offline","--disable-all-custom-nodes","--disable-auto-launch"],{
      cwd:path.join(__dirname,"ComfyUI-0.39.0"),windowsHide:true,stdio:["ignore",log,log],
      env:{...process.env,HF_HUB_OFFLINE:"1",TRANSFORMERS_OFFLINE:"1"}
    });
    await new Promise((resolve,reject)=>{
      let ticks=0;
      const poll=setInterval(async()=>{
        if(++ticks>120){clearInterval(poll);child.kill();return;}
        try {
          const res=await fetch(url+"/system_stats",{signal:AbortSignal.timeout(900)});
          if(!res.ok || task.cancel || task.ready || child.exitCode!==null) return;
          task.ready=true;
          clearInterval(poll);
          spawn("explorer.exe",[url],{windowsHide:true,stdio:"ignore"}).on("error",()=>{});
        }catch{}
      },1000);
      child.once("error",reject);
      child.once("close",()=>{
        clearInterval(poll);
        if(task.cancel)resolve();
        else reject(Error("高级绘图已退出，请检查 Plugins/Omni/advanced.log。"));
      });
    });
  } finally {fs.closeSync(log);}
};
