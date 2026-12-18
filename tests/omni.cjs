"use strict";
const fs=require("node:fs");
const vm=require("node:vm");
const assert=require("node:assert/strict");
const path=require("node:path");
const base="Plugins/Omni";
const ui={window:{},setInterval(){},ReadableStream};
vm.runInNewContext(fs.readFileSync(path.join(base,"chat.js"),"utf8"),ui);
const jobs=[];
const saved="44444444-4444-4444-4444-444444444444.png";
ui.installOmniChat(async (url,options)=>{
  if(url==="/qwen/status")return {omni:true,advanced:true};
  if(url.startsWith("/omni/help/"))return {text:"node manual",defaults:"35 steps"};
  assert.equal(url,"/omni/run");
  jobs.push(JSON.parse(options.body));
  return {name:saved};
});
async function check(text,previous=false){
  const t={messages:[{role:"user",parts:[{type:"text",text}]}]};
  if(previous)t.messages.unshift({role:"assistant",parts:[{type:"text",text:"Jan/Data/Omni/"+saved}]});
  const stream=await ui.window.__omniChat(t,()=>{});
  if(stream)for await(const chunk of stream)assert.ok(chunk.type);
  return t;
}
(async()=>{
  await check("帮我写一段生成图片的提示词");
  await check("怎么画一张蓝色茶壶的照片？");
  await check("生成一张数据表");
  const help=await check("ComfyUI 的 KSampler 怎么用？");
  assert.ok(help.messages[0].parts[0].text.includes("node manual"));
  await check("Omni 的默认参数是什么？");
  assert.equal(jobs.length,0);
  await check("请帮我画一张蓝色茶壶的照片");
  await check("把上图茶壶换成红色",true);
  await check("/draw 日落横版");
  assert.equal(jobs.length,3);
  assert.equal(jobs[1].previous,saved);
  assert.equal(jobs[2].size,"wide");
  console.log("PASS chat, help, generate, edit, size");
})();
